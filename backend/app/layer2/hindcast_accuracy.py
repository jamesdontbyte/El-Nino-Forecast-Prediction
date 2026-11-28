"""Layer 2 hindcast errors before and after the honest hindcast (specs/honest-hindcast.md, section 8).

For every hindcast year, the app's chain is run twice with the same Layer 1 hindcast ONI:
"old" uses the all-years models (what past years used before), "new" uses the year's own
models, trained only on rows up to the year before. Only the Layer 2 models differ.

- Rain: predicted rain % against observed, over all provinces and the year's forecast quarters.
- Yield: predicted yield change against actual, over province and crop cells with data, fed the
  predicted rain (observed rain for last quarter when it was already known), as the app does.

Reads the saved models only: it never trains or changes a model.

Run from backend/:  python -m app.layer2.hindcast_accuracy
Writes notebooks/layer2_hindcast_accuracy.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from app.api.forecast import layer1_for_year
from app.layer2.features import RAIN_TARGET, YIELD_NUMERIC, YIELD_TARGET, load_tables
from app.layer2.map_output import combined_oni, forecast_quarters, predicted_rain
from app.layer2.train import HINDCAST_FIRST_YEAR, load_layer2_models

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "layer2_hindcast_accuracy.md"
SHOWN_FIRST = [2010, 2015, 2019, 2023]  # the years the user asked to see first


def app_yield_inputs(yield_rows: pd.DataFrame, predicted: pd.DataFrame) -> pd.DataFrame:
    """Yield rows of the forecast quarters with the inputs the app would have used.

    `predicted` has pcode, year, quarter, oni, oni_prev, rain_pct for the forecast quarters.
    This quarter's rain and ONI come from `predicted`. Last quarter's rain is predicted when
    last quarter is a forecast quarter too; otherwise it was already observed, so the row keeps it.
    """
    keys = ["pcode", "year", "quarter"]
    rows = yield_rows.drop(columns=["rain_pct", "oni", "oni_prev"]).merge(
        predicted[keys + ["rain_pct", "oni", "oni_prev"]], on=keys, how="inner", validate="many_to_one")
    previous = predicted[keys + ["rain_pct"]].rename(columns={"rain_pct": "predicted_prev"})
    previous["quarter"] += 1  # a Q4 forecast would roll into the next year; the hindcast covers Q2 and Q3 only
    rows = rows.merge(previous, on=keys, how="left", validate="many_to_one")
    rows["rain_pct_prev"] = rows["predicted_prev"].astype(float).fillna(rows["rain_pct_prev"])  # XGBoost gives float32
    return rows.drop(columns="predicted_prev")


def _errors(actual: pd.Series, predicted) -> dict:
    difference = np.asarray(predicted) - actual.to_numpy()
    return {"mae": float(np.abs(difference).mean()), "rmse": float(np.sqrt((difference ** 2).mean()))}


def year_errors(year: int, tables: dict) -> list[dict]:
    """Rain and yield errors for one hindcast year, old models and new."""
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
    return rows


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


def write_report(errors: pd.DataFrame, path: Path = REPORT_PATH) -> None:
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
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    tables = load_tables()
    last_year = int(tables["rain"]["year"].max()) - 1
    errors = pd.DataFrame([row for year in range(HINDCAST_FIRST_YEAR, last_year + 1)
                           for row in year_errors(year, tables)])
    write_report(errors)
    print(by_year(errors).round(2).to_string())
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
