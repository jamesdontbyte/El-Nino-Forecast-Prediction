"""Layer 2 hindcast errors before and after the honest hindcast (specs/honest-hindcast.md, section 8).

For every hindcast year, the app's chain is run twice with the same Layer 1 hindcast ONI:
"old" uses the all-years models (what past years used before), "new" uses the year's own
models, trained only on rows up to the year before. Only the Layer 2 models differ.

- Rain: predicted rain % against observed, over all provinces and the year's forecast quarters.
- Yield: predicted yield change against actual, over province and crop cells with data, fed the
  predicted rain (observed rain for last quarter when it was already known), as the app does.

The new models are also compared with simple baselines (specs/honest-hindcast.md, section 10):
rain is normal (100%) or the same as last year's same quarter; yield change is 0% or the same as
last year's for the same province, crop and quarter. They are split into all rows, dry rows
(observed rain 80% of normal or less) and the other rows.

Reads the saved models only: it never trains or changes a model.

Run from backend/:  python -m app.layer2.hindcast_accuracy
Writes notebooks/layer2_hindcast_accuracy.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from app.api.forecast import layer1_for_year
from app.layer2.features import RAIN_TARGET, YIELD_NUMERIC, YIELD_TARGET, load_tables
from app.layer2.map_output import YELLOW_MAX
from app.layer2.models import RAIN_REFERENCE, YIELD_REFERENCE
from app.layer2.scenario import combined_oni, forecast_quarters, predicted_rain
from app.layer2.train import HINDCAST_FIRST_YEAR, load_layer2_models

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "layer2_hindcast_accuracy.md"
SHOWN_FIRST = [2010, 2015, 2019, 2023]  # the years the user asked to see first
# Each part's two baselines: "reference" is a fixed guess, "last_year" the same cell a year before.
BASELINES = {"rain": ("Normal (100%)", "Last year"), "yield": ("No change (0%)", "Last year")}
GROUPS = ["all", "dry", "other"]


def app_yield_inputs(yield_rows: pd.DataFrame, predicted: pd.DataFrame) -> pd.DataFrame:
    """Yield rows of the forecast quarters with the inputs the app would have used.

    `predicted` has pcode, year, quarter, oni, oni_prev, rain_pct for the forecast quarters.
    This quarter's rain and ONI come from `predicted`. Last quarter's rain is predicted when
    last quarter is a forecast quarter too; otherwise it was already observed, so the row keeps it.
    """
    keys = ["pcode", "year", "quarter"]
    rows = yield_rows.rename(columns={"rain_pct": "observed_rain_pct"}).drop(columns=["oni", "oni_prev"]).merge(
        predicted[keys + ["rain_pct", "oni", "oni_prev"]], on=keys, how="inner", validate="many_to_one")
    previous = predicted[keys + ["rain_pct"]].rename(columns={"rain_pct": "predicted_prev"})
    previous["quarter"] += 1  # a Q4 forecast would roll into the next year; the hindcast covers Q2 and Q3 only
    rows = rows.merge(previous, on=keys, how="left", validate="many_to_one")
    rows["rain_pct_prev"] = rows["predicted_prev"].astype(float).fillna(rows["rain_pct_prev"])  # XGBoost gives float32
    return rows.drop(columns="predicted_prev")


def with_last_year(rows: pd.DataFrame, history: pd.DataFrame, keys: list[str], value: str) -> pd.DataFrame:
    """Rows with `last_year`: the same cell's `value` in the year before. Rows without one are dropped."""
    last = history[keys + ["year", value]].assign(year=history["year"] + 1).rename(columns={value: "last_year"})
    return rows.merge(last, on=keys + ["year"], how="inner", validate="many_to_one")


def _errors(actual: pd.Series, predicted) -> dict:
    difference = np.asarray(predicted) - actual.to_numpy()
    return {"mae": float(np.abs(difference).mean()), "rmse": float(np.sqrt((difference ** 2).mean()))}


def year_errors(year: int, tables: dict) -> tuple[list[dict], pd.DataFrame]:
    """Rain and yield errors for one hindcast year, old models and new.

    Also returns the new models' rows next to both baselines: year, part, dry, actual, model,
    reference and last_year, scored on the same rows.
    """
    enso, forecast_series, mode = layer1_for_year(year)
    if mode != "hindcast":
        raise ValueError(f"{year} is not a hindcast year (mode {mode}).")
    quarters = forecast_quarters(enso, combined_oni(enso, forecast_series))
    observed_rain = tables["rain"].merge(quarters[["year", "quarter"]], on=["year", "quarter"])
    yield_rows = tables["yield"]
    rows = []
    for version, hindcast_year in [("old", None), ("new", year)]:
        saved = load_layer2_models(hindcast_year)
        predicted = predicted_rain(quarters, sorted(observed_rain["pcode"].unique()), saved["rain"]["model"])
        rain = observed_rain.merge(predicted[["pcode", "year", "quarter", "rain_pct"]],
                                   on=["pcode", "year", "quarter"], validate="one_to_one")
        crop = app_yield_inputs(yield_rows[yield_rows["year"] == year], predicted)
        yield_predicted = pd.Series(saved["yield"]["model"].predict(crop[YIELD_NUMERIC])).clip(-100, 100)
        rows.append({
            "year": year, "version": version,
            "rain_rows": len(rain), **{f"rain_{k}": v for k, v in _errors(rain[RAIN_TARGET], rain["rain_pct"]).items()},
            "yield_rows": len(crop), **{f"yield_{k}": v for k, v in _errors(crop[YIELD_TARGET], yield_predicted).items()},
        })
    # After the loop, rain, crop and yield_predicted belong to the "new" models (the last version).
    rain = with_last_year(rain, tables["rain"], ["pcode", "quarter"], RAIN_TARGET)
    crop = with_last_year(crop.assign(model=yield_predicted.to_numpy()), tables["yield"],
                          ["crop_type", "province", "quarter"], YIELD_TARGET)
    compared = pd.concat([
        pd.DataFrame({"part": "rain", "observed": rain[RAIN_TARGET], "actual": rain[RAIN_TARGET],
                      "model": rain["rain_pct"], "reference": RAIN_REFERENCE, "last_year": rain["last_year"]}),
        pd.DataFrame({"part": "yield", "observed": crop["observed_rain_pct"], "actual": crop[YIELD_TARGET],
                      "model": crop["model"], "reference": YIELD_REFERENCE, "last_year": crop["last_year"]}),
    ], ignore_index=True)
    compared = compared.assign(year=year, dry=compared["observed"] <= YELLOW_MAX).drop(columns="observed")
    return rows, compared


def baseline_scores(compared: pd.DataFrame) -> pd.DataFrame:
    """MAE and RMSE of the model and both baselines per part, group and year, with the row count."""
    scores = []
    for group in GROUPS:
        rows = compared if group == "all" else compared[compared["dry"] == (group == "dry")]
        for (part, year), cell in rows.groupby(["part", "year"]):
            entry = {"part": part, "group": group, "year": year, "rows": len(cell)}
            for name in ["model", "reference", "last_year"]:
                entry |= {f"{name}_{k}": v for k, v in _errors(cell["actual"], cell[name]).items()}
            scores.append(entry)
    return pd.DataFrame(scores)


def verdict(scores: pd.DataFrame, part: str, group: str, baseline: str) -> dict:
    """Does the model beat one baseline in one group? Years count once (mean over years, not rows)."""
    cell = scores[(scores["part"] == part) & (scores["group"] == group)]
    model, base = cell["model_mae"].mean(), cell[f"{baseline}_mae"].mean()
    return {"rows": int(cell["rows"].sum()), "years": len(cell),
            "won": int((cell["model_mae"] < cell[f"{baseline}_mae"]).sum()),
            "model": model, "base": base, "beats": bool(model < base),
            "difference": base - model, "percent": 100 * (base - model) / base}


def _verdict_text(scores: pd.DataFrame, part: str, group: str) -> str:
    lines = []
    for baseline, label in zip(["reference", "last_year"], BASELINES[part], strict=True):
        v = verdict(scores, part, group, baseline)
        how = (f"lower by {v['difference']:.2f} points ({v['percent']:.1f}%)" if v["beats"]
               else f"higher by {-v['difference']:.2f} points ({-v['percent']:.1f}%)")
        lines.append(f"- {label}: the {part} model **{'beats' if v['beats'] else 'does not beat'}** it. "
                     f"Lower MAE in {v['won']} of {v['years']} years; mean MAE {v['model']:.2f} against "
                     f"{v['base']:.2f}, {how}.")
    return "\n".join(lines)


def _dry_line(scores: pd.DataFrame, part: str) -> str:
    beaten = [label for baseline, label in zip(["reference", "last_year"], BASELINES[part], strict=True)
              if verdict(scores, part, "dry", baseline)["beats"]]
    if len(beaten) == 2:
        return f"In dry quarters the {part} model beats both baselines."
    if not beaten:
        return f"In dry quarters the {part} model beats neither baseline."
    return f"In dry quarters the {part} model beats only the {beaten[0]} baseline."


def _group_table(scores: pd.DataFrame, part: str) -> str:
    first, second = BASELINES[part]
    lines = [(f"| Group | Rows | Years | Model MAE | {first} MAE | {second} MAE "
              f"| Years model beats {first} | Years model beats {second} |"),
             "|---|---|---|---|---|---|---|---|"]
    for group in GROUPS:
        a, b = verdict(scores, part, group, "reference"), verdict(scores, part, group, "last_year")
        lines.append(f"| {group} | {a['rows']} | {a['years']} | {a['model']:.2f} | {a['base']:.2f} | {b['base']:.2f} "
                     f"| {a['won']} of {a['years']} | {b['won']} of {b['years']} |")
    return "\n".join(lines)


def _baseline_year_table(scores: pd.DataFrame, part: str) -> str:
    first, second = BASELINES[part]
    lines = [(f"| Year | Rows | MAE model | MAE {first} | MAE {second} | RMSE model | RMSE {first} "
              f"| RMSE {second} | Dry rows | Dry MAE model | Dry MAE {first} | Dry MAE {second} |"),
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    part_scores = scores[scores["part"] == part]
    dry = part_scores[part_scores["group"] == "dry"].set_index("year")
    for r in part_scores[part_scores["group"] == "all"].itertuples():
        dry_text = (f"{int(dry.loc[r.year, 'rows'])} | {dry.loc[r.year, 'model_mae']:.2f} "
                    f"| {dry.loc[r.year, 'reference_mae']:.2f} | {dry.loc[r.year, 'last_year_mae']:.2f}"
                    if r.year in dry.index else "0 | - | - | -")
        lines.append(f"| {r.year} | {r.rows} | {r.model_mae:.2f} | {r.reference_mae:.2f} | {r.last_year_mae:.2f} "
                     f"| {r.model_rmse:.2f} | {r.reference_rmse:.2f} | {r.last_year_rmse:.2f} | {dry_text} |")
    return "\n".join(lines)


def baseline_section(scores: pd.DataFrame) -> str:
    parts = []
    for part, unit in [("yield", "yield change %"), ("rain", "rain % of normal")]:
        groups = "\n\n".join(f"**{group.capitalize()} rows**\n\n{_verdict_text(scores, part, group)}" for group in GROUPS)
        parts.append(f"""### {part.capitalize()} (errors in {unit})

**Dry rows verdict:** {_dry_line(scores, part)}

{_group_table(scores, part)}

{groups}

{_baseline_year_table(scores, part)}""")
    return "\n\n".join(parts)


def by_year(errors: pd.DataFrame) -> pd.DataFrame:
    """One row per year with old and new side by side."""
    wide = errors.pivot(index="year", columns="version")
    wide.columns = [f"{version}_{name}" for name, version in wide.columns]
    return wide


def _year_table(wide: pd.DataFrame) -> str:
    lines = [("| Year | Rain MAE old | Rain MAE new | Rain RMSE old | Rain RMSE new "
              "| Yield MAE old | Yield MAE new | Yield RMSE old | Yield RMSE new | Yield rows |"),
             "|---|---|---|---|---|---|---|---|---|---|"]
    for year, r in wide.iterrows():
        lines.append(f"| {year} | {r.old_rain_mae:.2f} | {r.new_rain_mae:.2f} | {r.old_rain_rmse:.2f} "
                     f"| {r.new_rain_rmse:.2f} | {r.old_yield_mae:.2f} | {r.new_yield_mae:.2f} "
                     f"| {r.old_yield_rmse:.2f} | {r.new_yield_rmse:.2f} | {int(r.new_yield_rows)} |")
    return "\n".join(lines)


def write_report(errors: pd.DataFrame, scores: pd.DataFrame, path: Path = REPORT_PATH) -> None:
    wide = by_year(errors)
    years = wide.index
    worse = {part: int((wide[f"new_{part}_mae"] > wide[f"old_{part}_mae"]).sum()) for part in ["rain", "yield"]}
    # Every year counts once, so the mean is over years, not rows.
    means = wide[[f"{v}_{p}_mae" for p in ["rain", "yield"] for v in ["old", "new"]]].mean()
    text = f"""# Layer 2 hindcast accuracy: before and after

Made by `python -m app.layer2.hindcast_accuracy` (backend/). Do not edit by hand.

Each hindcast year {years.min()} to {years.max()} runs the app's chain (Layer 1 hindcast ONI from March,
then predicted rain, then predicted yield change) twice. **Old**: the Layer 2 models trained on all
years, including the year itself (what past years used before). **New**: that year's own models,
trained only on rows up to the year before (specs/honest-hindcast.md). Both use the same ONI.

Rain errors are in rain % of normal, over all provinces and the year's forecast quarters (Q2 and Q3).
Yield errors are in yield change %, over province and crop cells with data, fed the predicted rain.

## Summary

- Mean over years of the rain MAE: old {means["old_rain_mae"]:.2f}, new {means["new_rain_mae"]:.2f}.
  New is higher in {worse["rain"]} of {len(years)} years.
- Mean over years of the yield MAE: old {means["old_yield_mae"]:.2f}, new {means["new_yield_mae"]:.2f}.
  New is higher in {worse["yield"]} of {len(years)} years.

## Selected years

{_year_table(wide.loc[[y for y in SHOWN_FIRST if y in wide.index]])}

## Every year

{_year_table(wide)}

Limits: Layer 3 is not scored separately (its "without" change is this yield change plus fixed
crop gaps). The model types were chosen on 2009 to 2016, the CHIRPS normals are 1989 to 2018, and
PSA may publish the yield for the year before only after March, so even "new" is slightly generous.
Early years (2002 to 2004) have only 5 to 7 yield training years.

## Against simple baselines

Only the **new** models (the honest hindcast) are compared. Baselines: rain is **normal (100%)**, or
the same as **last year** (the observed rain % of the same province and quarter in the year before);
yield change is **0%**, or the same as **last year** (the actual change of the same province, crop
and quarter in the year before). The model and both baselines are scored on exactly the same rows:
the rows above that also have a last-year value. **Dry** rows had observed rain of {YELLOW_MAX:.0f}% of
normal or less (the yellow and red bands); **other** rows are the rest. "Beats" means a lower mean MAE,
where the mean is over years (each year counts once); a year with no rows in a group is left out.

The "last year" yield baseline uses the actual yield of the year before, which PSA may publish only
after March (the same limit as for the models), so that baseline is slightly generous too.

{baseline_section(scores)}
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    tables = load_tables()
    last_year = int(tables["rain"]["year"].max()) - 1
    results = [year_errors(year, tables) for year in range(HINDCAST_FIRST_YEAR, last_year + 1)]
    errors = pd.DataFrame([row for rows, _ in results for row in rows])
    scores = baseline_scores(pd.concat([compared for _, compared in results], ignore_index=True))
    write_report(errors, scores)
    print(by_year(errors).round(2).to_string())
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
