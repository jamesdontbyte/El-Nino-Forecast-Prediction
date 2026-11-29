"""Why does the yield model lose to "no change (0%)"? Four report-only experiments.

Plan: specs/honest-hindcast.md, section 11. Every model here is fitted per hindcast year Y
(2002-2025) only on yield rows up to Y-1. Nothing is saved, and the app's models are not touched.

1. The saved per-year yield model fed observed rain instead of predicted rain.
2. National means by year, and the El Nino quarters: direction and rough size.
3. A rain shortfall input (non-zero only below 80% of normal) in place of the rain input.
4. Irrigated and rainfed palay fitted separately, each scored on its own rows.

Main rows: the rows of the baseline comparison in notebooks/layer2_hindcast_accuracy.md (Q2-Q3,
the app's hindcast ONI). Extra rows: every quarter of Y with observed rain and observed ONI.

Run from backend/:  python -m app.layer2.yield_diagnostic
Writes notebooks/yield_diagnostic.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.api.forecast import layer1_for_year
from app.layer1_forecast.models import load_enso_monthly
from app.layer2.features import YIELD_NUMERIC, YIELD_TARGET, load_tables
from app.layer2.hindcast_accuracy import app_yield_inputs, with_last_year
from app.layer2.map_output import YELLOW_MAX
from app.layer2.models import YIELD_REFERENCE, DepartureLine
from app.layer2.scenario import (
    combined_oni,
    forecast_quarters,
    predicted_rain,
    quarter_phase,
)
from app.layer2.train import HINDCAST_FIRST_YEAR, load_layer2_models

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "yield_diagnostic.md"
PALAY_CROPS = ["Irrigated Palay", "Rainfed Palay"]
CELL = ["crop_type", "province", "year", "quarter"]
TIE_POINTS = 0.3  # decided: under 0.3 points and 10 to 14 of 24 years won is a tie
TIE_SHARE = (10 / 24, 14 / 24)


class ShortfallLine:
    """Like DepartureLine, but rain only counts below 80% of normal (a shortfall), so extra rain adds nothing.

    Inputs: shortfall = max(0, 80 - rain %) for this and last quarter, and ONI for both. No intercept,
    so a quarter with no shortfall and ONI 0 predicts 0%.
    """

    @staticmethod
    def inputs(features: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({
            "shortfall": (YELLOW_MAX - features["rain_pct"].astype(float)).clip(lower=0),
            "shortfall_prev": (YELLOW_MAX - features["rain_pct_prev"].astype(float)).clip(lower=0),
            "oni": features["oni"].astype(float), "oni_prev": features["oni_prev"].astype(float),
        })

    def fit(self, features: pd.DataFrame, target: pd.Series) -> "ShortfallLine":
        self.model = LinearRegression(fit_intercept=False).fit(self.inputs(features), target)
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        return self.model.predict(self.inputs(features))


def fit_before(yield_table: pd.DataFrame, year: int, model_class, crop: str | None = None):
    """A model fitted only on rows before `year` (and only on `crop`'s rows when given)."""
    rows = yield_table[yield_table["year"] < year]
    if crop is not None:
        rows = rows[rows["crop_type"] == crop]
    return model_class().fit(rows, rows[YIELD_TARGET])


def _predict(model, rows: pd.DataFrame) -> np.ndarray:
    # Clipped as in training and in the app.
    return np.clip(model.predict(rows[YIELD_NUMERIC]), -100, 100)


def year_rows(year: int, tables: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(main rows, all-quarter rows) for one year, with every experiment's prediction as a column.

    Columns ending in _pred use the app's predicted rain, _obs use observed rain. split_* is
    empty outside Irrigated and Rainfed Palay.
    """
    yield_table = tables["yield"]
    enso, forecast_series, mode = layer1_for_year(year)
    if mode != "hindcast":
        raise ValueError(f"{year} is not a hindcast year (mode {mode}).")
    quarters = forecast_quarters(enso, combined_oni(enso, forecast_series))
    pcodes = sorted(tables["rain"]["pcode"].unique())
    current = load_layer2_models(year)
    predicted = predicted_rain(quarters, pcodes, current["rain"]["model"])

    # Main rows: the app's inputs, and only rows with a last-year value, as in the baseline comparison.
    main = app_yield_inputs(yield_table[yield_table["year"] == year], predicted)
    main = with_last_year(main, yield_table, ["crop_type", "province", "quarter"], YIELD_TARGET)
    observed = yield_table[CELL + ["rain_pct", "rain_pct_prev"]].rename(
        columns={"rain_pct": "obs_rain", "rain_pct_prev": "obs_rain_prev"})
    main = main.merge(observed, on=CELL, how="left", validate="one_to_one")
    # Observed rain, the same hindcast ONI.
    main_observed = main.assign(rain_pct=main["obs_rain"], rain_pct_prev=main["obs_rain_prev"])
    main = main.assign(dry=main["obs_rain"] <= YELLOW_MAX, pred_dry=main["rain_pct"] <= YELLOW_MAX)

    every = yield_table[yield_table["year"] == year].copy()  # observed rain and observed ONI
    every["dry"] = every["rain_pct"] <= YELLOW_MAX

    models = {"current": current["yield"]["model"], "shortfall": fit_before(yield_table, year, ShortfallLine)}
    for name, model in models.items():
        main[f"{name}_pred"] = _predict(model, main)
        main[f"{name}_obs"] = _predict(model, main_observed)
        every[f"{name}_obs"] = _predict(model, every)
    for frame, feeds in [(main, {"pred": main, "obs": main_observed}), (every, {"obs": every})]:
        for feed, inputs in feeds.items():
            frame[f"split_{feed}"] = np.nan
            for crop in PALAY_CROPS:
                is_crop = (inputs["crop_type"] == crop).to_numpy()
                if is_crop.any():
                    model = fit_before(yield_table, year, DepartureLine, crop)
                    frame.loc[is_crop, f"split_{feed}"] = _predict(model, inputs[is_crop])
    for frame in [main, every]:
        frame["zero"] = YIELD_REFERENCE
    keep = CELL + ["dry", YIELD_TARGET, "zero", "oni", "oni_prev"]  # main: the hindcast ONI
    main = main[keep + ["pred_dry"] + [f"{m}_{f}" for m in ["current", "shortfall", "split"] for f in ["pred", "obs"]]]
    every = every[keep + ["current_obs", "shortfall_obs", "split_obs"]]
    return main, every


def compare(frame: pd.DataFrame, model: str, base: str, group: str) -> dict:
    """Model column against base column on the same rows, for one group (all, dry or other).

    The yearly difference is base MAE minus model MAE, so a positive difference means the model was better.
    """
    rows = frame.dropna(subset=[model])
    if group != "all":
        rows = rows[rows["dry"] == (group == "dry")]
    yearly = rows.groupby("year").apply(lambda year: pd.Series({
        "rows": len(year),
        "model": (year[model] - year[YIELD_TARGET]).abs().mean(),
        "base": (year[base] - year[YIELD_TARGET]).abs().mean(),
    }), include_groups=False)
    difference = yearly["base"] - yearly["model"]
    years, won, mean = len(yearly), int((difference > 0).sum()), float(difference.mean())
    if abs(mean) < TIE_POINTS and TIE_SHARE[0] <= won / years <= TIE_SHARE[1]:
        result = "tie"
    else:
        result = "win" if mean > 0 else "loss"
    return {"rows": int(yearly["rows"].sum()), "years": years, "won": won,
            "model_mae": float(yearly["model"].mean()), "base_mae": float(yearly["base"].mean()),
            "mean": mean, "median": float(difference.median()),
            "percent": 100 * mean / float(yearly["base"].mean()), "result": result}


# (experiment, rows, crop filter, model column, base column, label of the model, label of the base)
COMPARISONS = [
    (1, "main", None, "current_obs", "zero", "current, observed rain", "0%"),
    (1, "main", None, "current_pred", "zero", "current, predicted rain (the app)", "0%"),
    (1, "main", None, "current_obs", "current_pred", "current, observed rain", "current, predicted rain"),
    (1, "all quarters", None, "current_obs", "zero", "current, observed inputs", "0%"),
    (3, "main", None, "shortfall_pred", "zero", "shortfall, predicted rain", "0%"),
    (3, "main", None, "shortfall_pred", "current_pred", "shortfall, predicted rain", "current, predicted rain"),
    (3, "main", None, "shortfall_obs", "zero", "shortfall, observed rain", "0%"),
    (3, "main", None, "shortfall_obs", "current_obs", "shortfall, observed rain", "current, observed rain"),
    (3, "all quarters", None, "shortfall_obs", "zero", "shortfall, observed inputs", "0%"),
    (3, "all quarters", None, "shortfall_obs", "current_obs", "shortfall, observed inputs", "current, observed inputs"),
] + [
    (4, rows, crop, f"split_{feed}", base, f"{crop} only, {feed_label}", base_label)
    for crop in PALAY_CROPS
    for rows, feed, feed_label in [("main", "pred", "predicted rain"), ("main", "obs", "observed rain"),
                                   ("all quarters", "obs", "observed inputs")]
    for base, base_label in [("zero", "0%"), (f"current_{feed}", "current pooled model")]
]


def comparison_table(frames: dict, experiment: int) -> tuple[str, list[dict]]:
    lines = [("| Rows | Model | Against | Group | Rows | Years | Model MAE | Other MAE | Years won "
             "| Mean diff | Median diff | Mean diff % | Result |"),
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    results = []
    for number, rows, crop, model, base, model_label, base_label in COMPARISONS:
        if number != experiment:
            continue
        frame = frames[rows] if crop is None else frames[rows][frames[rows]["crop_type"] == crop]
        for group in ["all", "dry", "other"]:
            c = compare(frame, model, base, group)
            results.append({"rows_set": rows, "model": model_label, "base": base_label, "group": group, **c})
            lines.append(f"| {rows} | {model_label} | {base_label} | {group} | {c['rows']} | {c['years']} "
                         f"| {c['model_mae']:.2f} | {c['base_mae']:.2f} | {c['won']} of {c['years']} "
                         f"| {c['mean']:+.2f} | {c['median']:+.2f} | {c['percent']:+.1f}% | **{c['result']}** |")
    return "\n".join(lines), results


def _verdicts(results: list[dict]) -> str:
    """One line per comparison against 0%, for all and dry rows: the short verdict."""
    lines = []
    for r in results:
        if r["base"] == "0%" and r["group"] in ("all", "dry"):
            lines.append(f"- {r['model']} ({r['rows_set']} rows, {r['group']}): **{r['result']}** against 0%, "
                         f"{r['mean']:+.2f} points ({r['percent']:+.1f}%), better in {r['won']} of {r['years']} years.")
    return "\n".join(lines)


def national_by_year(main: pd.DataFrame) -> pd.DataFrame:
    """National mean (all province and crop rows) of actual and predicted yield change per year."""
    return main.groupby("year")[[YIELD_TARGET, "current_pred", "current_obs"]].mean()


def direction_and_size(actual: float, predicted: float) -> tuple[str, str]:
    """The fixed rules of experiment 2."""
    if abs(actual) < 1:
        return "too small to judge", "too small to judge"
    direction = "right" if np.sign(predicted) == np.sign(actual) else "wrong"
    size = "right" if direction == "right" and 0.5 <= predicted / actual <= 2 else "wrong"
    return direction, size


def el_nino_quarters(frame: pd.DataFrame, phases: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """National means for the El Nino quarters among the rows, with the direction and size verdicts."""
    el_nino = phases[phases["phase"] == "El Nino"][["year", "quarter"]]
    means = frame.merge(el_nino, on=["year", "quarter"]).groupby(["year", "quarter"])[[YIELD_TARGET] + columns].mean()
    for column in columns:
        verdicts = [direction_and_size(a, p) for a, p in zip(means[YIELD_TARGET], means[column], strict=True)]
        means[f"{column}_direction"] = [d for d, _ in verdicts]
        means[f"{column}_size"] = [s for _, s in verdicts]
    return means


def _el_nino_table(means: pd.DataFrame, columns: dict) -> str:
    header = "| Quarter | Actual | 0% | " + " | ".join(f"{label} | direction | size" for label in columns.values()) + " |"
    lines = [header, "|" + "---|" * (3 + 3 * len(columns))]
    for (year, quarter), r in means.iterrows():
        cells = " | ".join(f"{r[c]:+.2f} | {r[f'{c}_direction']} | {r[f'{c}_size']}" for c in columns)
        lines.append(f"| {year} Q{quarter} | {r[YIELD_TARGET]:+.2f} | +0.00 | {cells} |")
    return "\n".join(lines)


def _direction_summary(means: pd.DataFrame, column: str, label: str) -> str:
    judged = means[means[f"{column}_direction"] != "too small to judge"]
    right = int((judged[f"{column}_direction"] == "right").sum())
    size = int((judged[f"{column}_size"] == "right").sum())
    return (f"- {label}: direction right in {right} of {len(judged)} El Niño quarters that could be judged; "
            f"rough size right in {size} of {len(judged)}.")


def write_report(main: pd.DataFrame, every: pd.DataFrame, phases: pd.DataFrame, path: Path = REPORT_PATH) -> None:
    frames = {"main": main, "all quarters": every}
    tables = {number: comparison_table(frames, number) for number in [1, 3, 4]}
    national = national_by_year(main)
    main_el_nino = el_nino_quarters(main, phases, ["current_pred", "current_obs"])
    every_el_nino = el_nino_quarters(every, phases, ["current_obs", "shortfall_obs"])
    any_win = [r for _, results in tables.values() for r in results
               if r["base"] == "0%" and r["result"] == "win"]
    headline = ("No experiment beats 0% in any group." if not any_win else
                "Wins against 0%: " + "; ".join(f"{r['model']} ({r['rows_set']} rows, {r['group']})" for r in any_win) + ".")
    national_lines = "\n".join(
        f"| {year} | {r[YIELD_TARGET]:+.2f} | {r['current_pred']:+.2f} | {r['current_obs']:+.2f} |"
        for year, r in national.iterrows())
    text = f"""# Yield model diagnostic

Made by `python -m app.layer2.yield_diagnostic` (backend/). Do not edit by hand. Plan:
`specs/honest-hindcast.md` section 11. Report only: no model or app response was changed.

Every model is fitted per hindcast year Y ({main['year'].min()} to {main['year'].max()}) only on yield rows up to Y-1,
with fixed settings (a line without intercept, as the current model). Errors are in yield change %.

- **Main rows** ({len(main)}): the rows of the baseline comparison in `notebooks/layer2_hindcast_accuracy.md`
  (Q2 and Q3, the app's hindcast ONI from March).
- **All quarters** ({len(every)}): every yield row of Y (Q1 to Q4) with observed rain and observed ONI.
  This is not a hindcast (no forecast covers Q4 and Q1 from March); it tests the rain-to-yield link where
  El Niño damage mostly shows.
- **Groups:** dry rows had observed rain of {YELLOW_MAX:.0f}% of normal or less; other rows are the rest.

**How results are judged (decided rule).** For each year, the difference is the other model's MAE minus this
model's MAE, so a positive difference means this model was better. Years won counts the years with a positive
difference. The mean and median are over years, so each year counts once. A result is a **tie** when the mean
difference is under {TIE_POINTS} points and the years won are between 10 and 14 of 24 (for a group with fewer years,
the same share: {TIE_SHARE[0]:.0%} to {TIE_SHARE[1]:.0%} of its years). Otherwise it is a **win** if the mean
difference is positive and a **loss** if it is negative.

## Headline

{headline}

## 1. Observed rain instead of predicted rain

{_verdicts(tables[1][1])}

{tables[1][0]}

## 2. National means by year, and the El Niño quarters

Mean over all province and crop rows (main rows). Actual against the current model with predicted rain
(the app) and with observed rain.

| Year | Actual | Predicted (predicted rain) | Predicted (observed rain) |
|---|---|---|---|
{national_lines}

**El Niño quarters among the main rows** (`quarter_phase`: 2 of 3 months inside an event). Fixed rules: the
direction is right when the predicted and actual means have the same sign, judged only when the actual is at
least 1 point away from 0; the size is roughly right when the prediction is between half and double the actual.
1998 is not shown: the hindcast years start in 2002.

{_el_nino_table(main_el_nino, {"current_pred": "Predicted (predicted rain)", "current_obs": "Predicted (observed rain)"})}

{_direction_summary(main_el_nino, "current_pred", "Current model, predicted rain")}
{_direction_summary(main_el_nino, "current_obs", "Current model, observed rain")}

**El Niño quarters, all quarters** (observed inputs, including Q4 and Q1):

{_el_nino_table(every_el_nino, {"current_obs": "Current model", "shortfall_obs": "Shortfall model"})}

{_direction_summary(every_el_nino, "current_obs", "Current model")}
{_direction_summary(every_el_nino, "shortfall_obs", "Shortfall model")}

## 3. Rain shortfall input (non-zero only below {YELLOW_MAX:.0f}% of normal)

{_verdicts(tables[3][1])}

{tables[3][0]}

## 4. Irrigated and rainfed palay fitted separately

Each crop's own line is scored only on that crop's rows, against the current pooled model and 0% on the same rows.

{_verdicts(tables[4][1])}

{tables[4][0]}

Limits: dry rows are few in some years, so dry means are noisy. Yield for the year before may be published by PSA
only after March, so fitting on rows up to Y-1 is slightly generous. Nothing here was used to choose a model; if an
experiment is adopted later, it must be chosen on the validation years (2009 to 2016), not on these results.
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    tables = load_tables()
    last_year = int(tables["rain"]["year"].max()) - 1
    results = [year_rows(year, tables) for year in range(HINDCAST_FIRST_YEAR, last_year + 1)]
    main_rows = pd.concat([m for m, _ in results], ignore_index=True)
    every = pd.concat([e for _, e in results], ignore_index=True)
    write_report(main_rows, every, quarter_phase(load_enso_monthly()))
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
