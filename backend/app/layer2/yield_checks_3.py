"""Third yield diagnostic, report only: severe drought, big producers, longer lags, crop overlap.

Plan: specs/honest-hindcast.md, section 13. Same honest window (fitted or ranked for year Y on
years up to Y-1 only) and rows as sections 11 and 12, with a new result rule for this report only:
a mean difference under 0.3 points is always a tie.

Run from backend/:  python -m app.layer2.yield_checks_3
Writes notebooks/yield_checks_3.md. Nothing is saved, and no model or app response changes.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.layer2.features import (
    RAIN_TARGET,
    YIELD_TARGET,
    add_previous_quarter,
    load_tables,
)
from app.layer2.map_output import RED_MAX, YELLOW_MAX
from app.layer2.models import RAIN_REFERENCE
from app.layer2.train import HINDCAST_FIRST_YEAR
from app.layer2.yield_checks import past_dry_means
from app.layer2.yield_diagnostic import CELL, compare, year_rows

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "yield_checks_3.md"
TIE_POINTS = 0.3  # decided for this report: a mean difference under 0.3 points is always a tie
MIN_SEVERE_ROWS = 30  # decided: a year needs 30 severe rows to be judged
TOTAL_CROPS = {"Palay": ["Irrigated Palay", "Rainfed Palay"], "Corn": ["White Corn", "Yellow Corn"]}
LAGS = ["rain_pct", "rain_pct_prev", "rain_pct_prev2", "rain_pct_prev3"]


def result(mean: float) -> str:
    """The result rule of this report."""
    if abs(mean) < TIE_POINTS:
        return "tie"
    return "win" if mean > 0 else "loss"


def score(frame: pd.DataFrame, model: str, base: str = "zero", weight: str | None = None,
          years: list[int] | None = None) -> dict:
    """Model against base on the frame's rows, per year (each year counts once), optionally area-weighted.

    The yearly difference is base MAE minus model MAE, so positive means the model was better.
    """
    rows = frame.dropna(subset=[model])
    if years is not None:
        rows = rows[rows["year"].isin(years)]
    w = rows[weight] if weight else pd.Series(1.0, index=rows.index)
    yearly = pd.DataFrame({
        "rows": rows.groupby("year").size(),
        "model": ((rows[model] - rows[YIELD_TARGET]).abs() * w).groupby(rows["year"]).sum() / w.groupby(rows["year"]).sum(),
        "base": ((rows[base] - rows[YIELD_TARGET]).abs() * w).groupby(rows["year"]).sum() / w.groupby(rows["year"]).sum(),
    })
    difference = yearly["base"] - yearly["model"]
    mean = float(difference.mean())
    return {"rows": int(yearly["rows"].sum()), "years": len(yearly), "won": int((difference > 0).sum()),
            "model_mae": float(yearly["model"].mean()), "base_mae": float(yearly["base"].mean()), "mean": mean,
            "median": float(difference.median()), "percent": 100 * mean / float(yearly["base"].mean()),
            "result": result(mean)}


def yearly_differences(frame: pd.DataFrame, model: str, years: list[int]) -> pd.Series:
    """0%'s MAE minus the model's MAE for each year (positive = model better)."""
    rows = frame[frame["year"].isin(years)]
    error = (rows[model] - rows[YIELD_TARGET]).abs().groupby(rows["year"]).mean()
    return rows[YIELD_TARGET].abs().groupby(rows["year"]).mean() - error


def rain_lags(rain: pd.DataFrame) -> pd.DataFrame:
    """Observed rain % per province and quarter, with the same province's rain 1, 2 and 3 quarters earlier."""
    table = rain[["pcode", "year", "quarter", RAIN_TARGET]].rename(columns={RAIN_TARGET: "rain_pct"})
    for lag in range(1, 4):
        source = "rain_pct" if lag == 1 else ("rain_pct_prev" if lag == 2 else "rain_pct_prev2")
        shifted = add_previous_quarter(table[["pcode", "year", "quarter", source]], source, keys=["pcode"])
        table[LAGS[lag]] = shifted[f"{source}_prev"].to_numpy()
    return table


class LagLine:
    """The departure line (no intercept, rain minus 100) with rain for this quarter and 3 earlier ones."""

    @staticmethod
    def inputs(rows: pd.DataFrame) -> pd.DataFrame:
        return pd.concat([rows[LAGS].astype(float) - RAIN_REFERENCE, rows[["oni", "oni_prev"]].astype(float)], axis=1)

    def fit(self, rows: pd.DataFrame, target: pd.Series) -> "LagLine":
        self.model = LinearRegression(fit_intercept=False).fit(self.inputs(rows), target)
        return self

    def predict(self, rows: pd.DataFrame) -> np.ndarray:
        return np.clip(self.model.predict(self.inputs(rows)), -100, 100)  # clipped as in the app


def big_producers(yield_table: pd.DataFrame, year: int) -> set[tuple[str, str]]:
    """(crop, province) in the top third (rounded up) of each crop by mean yearly planted area before `year`."""
    past = yield_table[yield_table["year"] < year]
    yearly = past.groupby(["crop_type", "province", "year"])["area_ha"].sum()
    mean_area = yearly.groupby(["crop_type", "province"]).mean()
    top = set()
    for _, areas in mean_area.groupby(level="crop_type"):
        top |= set(areas.sort_values(ascending=False).index[:math.ceil(len(areas) / 3)])
    return top


def overlap_counts(frame: pd.DataFrame) -> dict:
    """How many total-crop rows have at least one of their parts in the same province, year and quarter."""
    place = ["province", "year", "quarter"]
    counts = {}
    for total, parts in TOTAL_CROPS.items():
        totals = frame.loc[frame["crop_type"] == total, place]
        with_parts = frame.loc[frame["crop_type"].isin(parts), place].drop_duplicates()
        counts[total] = (len(totals), len(totals.merge(with_parts, on=place)))
    return counts


def add_inputs(main: pd.DataFrame, every: pd.DataFrame, yield_table: pd.DataFrame, lags: pd.DataFrame):
    """Observed rain, its lags, planted area, the big-producer flag, the severe flag, and the two new models."""
    extra = yield_table[CELL + ["pcode", "area_ha"]].merge(lags, on=["pcode", "year", "quarter"], how="left",
                                                           validate="many_to_one")
    history = yield_table.merge(lags[["pcode", "year", "quarter", "rain_pct_prev2", "rain_pct_prev3"]],
                                on=["pcode", "year", "quarter"], how="left", validate="many_to_one")
    frames = []
    for frame in [main, every]:
        f = frame.merge(extra, on=CELL, how="left", validate="one_to_one")
        f["severe"] = f["rain_pct"] <= RED_MAX
        parts = []
        for year, rows in f.groupby("year"):
            rows = rows.copy()
            top = big_producers(yield_table, year)
            rows["big"] = [(c, p) in top for c, p in zip(rows["crop_type"], rows["province"], strict=True)]
            past = history[history["year"] < year].dropna(subset=LAGS)
            rows["lags_obs"] = LagLine().fit(past, past[YIELD_TARGET]).predict(rows)
            by_crop, _ = past_dry_means(yield_table, year, threshold=RED_MAX)
            rows["severe_avg"] = np.where(rows["severe"], rows["crop_type"].map(by_crop).fillna(0.0), 0.0)
            parts.append(rows)
        frames.append(pd.concat(parts, ignore_index=True))
    return frames


def _line(label: str, rows_set: str, group: str, c: dict) -> str:
    return (f"| {label} | {rows_set} | {group} | {c['rows']} | {c['years']} | {c['model_mae']:.2f} | {c['base_mae']:.2f} "
            f"| {c['won']} of {c['years']} | {c['mean']:+.2f} | {c['median']:+.2f} | {c['percent']:+.1f}% "
            f"| **{c['result']}** |")


TABLE_HEAD = ("| Model | Rows | Group | Rows | Years | Model MAE | 0% MAE | Years won | Mean diff | Median diff "
              "| Mean diff % | Result |\n|---|---|---|---|---|---|---|---|---|---|---|---|")


def _table(cases: list[tuple]) -> tuple[str, list[dict]]:
    lines, results = [TABLE_HEAD], []
    for label, rows_set, group, frame, model, kwargs in cases:
        c = score(frame, model, **kwargs)
        lines.append(_line(label, rows_set, group, c))
        results.append({"label": label, "rows_set": rows_set, "group": group, **c})
    return "\n".join(lines), results


def _verdicts(results: list[dict]) -> str:
    return "\n".join(
        f"- {r['label']} ({r['rows_set']} rows, {r['group']}): **{r['result']}** against 0%, {r['mean']:+.2f} points "
        f"({r['percent']:+.1f}%), better in {r['won']} of {r['years']} years." for r in results)


def _groups(frame: pd.DataFrame) -> dict:
    return {"all": frame, "dry": frame[frame["dry"]], "other": frame[~frame["dry"]]}


def write_report(main: pd.DataFrame, every: pd.DataFrame, path: Path = REPORT_PATH) -> None:
    # 1. Severe drought.
    counts = pd.DataFrame({"main": main[main["severe"]].groupby("year").size(),
                           "every": every[every["severe"]].groupby("year").size()}).reindex(
        sorted(every["year"].unique())).fillna(0).astype(int)
    judged = [int(y) for y in counts.index[counts["every"] >= MIN_SEVERE_ROWS]]
    count_lines = "\n".join(f"| {y} | {r.main} | {r.every} | {'judged' if y in judged else 'too few to judge'} |"
                            for y, r in counts.iterrows())
    severe = every[every["severe"]]
    table_1, results_1 = _table([
        ("current, observed inputs", "all quarters", "severe", severe, "current_obs", {"years": judged}),
        ("shortfall, observed inputs", "all quarters", "severe", severe, "shortfall_obs", {"years": judged}),
        ("past severe quarters average", "all quarters", "severe", severe, "severe_avg", {"years": judged}),
    ])
    severe_models = {"current_obs": "current, observed inputs", "shortfall_obs": "shortfall, observed inputs",
                     "severe_avg": "past severe quarters average"}
    by_year = pd.DataFrame({label: yearly_differences(severe, model, judged) for model, label in severe_models.items()})
    by_year_lines = "\n".join(f"| {y} | {int((severe['year'] == y).sum())} | " + " | ".join(f"{v:+.2f}" for v in r)
                              + " |" for y, r in by_year.iterrows())
    best_out = {label: by_year[label].drop(by_year[label].idxmax()).mean() for label in by_year}
    without_best = "\n".join(
        f"- {label}: mean without its best year ({int(by_year[label].idxmax())}, {by_year[label].max():+.2f}) is "
        f"{best_out[label]:+.2f} points, a **{result(best_out[label])}**." for label in by_year)
    # 2. Big producers and the area-weighted MAE.
    cases_2 = []
    for rows_set, frame, feeds in [("main", main, [("current_pred", "predicted rain"), ("current_obs", "observed rain")]),
                                   ("all quarters", every, [("current_obs", "observed inputs")])]:
        for model, feed in feeds:
            for group, rows in _groups(frame[frame["big"]]).items():
                cases_2.append((f"current, {feed}, big producers", rows_set, group, rows, model, {}))
    table_2, results_2 = _table(cases_2)
    weighted = []
    for crop in sorted(main["crop_type"].unique()):
        for rows_set, frame, model, feed in [("main", main, "current_pred", "predicted rain"),
                                             ("main", main, "current_obs", "observed rain"),
                                             ("all quarters", every, "current_obs", "observed inputs")]:
            weighted.append((f"{crop}, {feed}, area-weighted", rows_set, "all",
                             frame[frame["crop_type"] == crop], model, {"weight": "area_ha"}))
    table_w, results_w = _table(weighted)
    # 3. Longer lags.
    cases_3 = [("lags 0-3, observed rain", rows_set, group, rows, "lags_obs", {})
               for rows_set, frame in [("main", main), ("all quarters", every)]
               for group, rows in list(_groups(frame).items())[:2]]
    table_3, results_3 = _table(cases_3)
    # 4. Crop overlap.
    overlap = overlap_counts(main)
    totals = list(TOTAL_CROPS)
    subsets = {"all crops (as in the earlier reports)": main, "totals removed": main[~main["crop_type"].isin(totals)],
               "totals only": main[main["crop_type"].isin(totals)]}
    overlap_lines = ["| Rows | Group | Rows | Years won | Mean diff | Old rule | New rule |", "|---|---|---|---|---|---|---|"]
    verdicts = {}
    for name, frame in subsets.items():
        for group in ["all", "dry"]:
            old = compare(frame, "current_pred", "zero", group)
            new = result(old["mean"])
            verdicts[(name, group)] = (old["result"], new)
            overlap_lines.append(f"| {name} | {group} | {old['rows']} | {old['won']} of {old['years']} "
                                 f"| {old['mean']:+.2f} | {old['result']} | {new} |")
    changed = [f"{name}, {group}" for (name, group), v in verdicts.items()
               if v != verdicts[("all crops (as in the earlier reports)", group)]]
    overlap_text = ("No verdict changes when the totals are removed or kept alone." if not changed else
                    "Verdicts that differ from the all-crops rows: " + "; ".join(changed) + ".")
    all_results = results_1 + results_2 + results_w + results_3
    wins = [r for r in all_results if r["result"] == "win"]
    conclusion = ("**No.** In no group or setting of this report does the yield model beat 0% by the new rule."
                  if not wins else "Wins against 0%: " + "; ".join(f"{r['label']} ({r['rows_set']}, {r['group']})"
                                                               for r in wins) + ".")
    for r in wins:
        if r["group"] == "severe":
            label = r["label"]
            conclusion += (f" The severe-drought win is {r['mean']:+.4f} points, just at the line, in {r['won']} of "
                           f"{r['years']} years, and comes from one year: without "
                           f"{int(by_year[label].idxmax())} it is {best_out[label]:+.2f}, a {result(best_out[label])}.")
    text = f"""# Third yield diagnostic

Made by `python -m app.layer2.yield_checks_3` (backend/). Do not edit by hand. Plan: `specs/honest-hindcast.md`
section 13. Report only: no model, saved file or app response was changed.

Same honest window and rows as `notebooks/yield_diagnostic.md`: anything fitted or ranked for year Y used only
years up to Y-1. Main rows are Q2-Q3 with the app's hindcast ONI ({len(main)} rows); all quarters use observed inputs
({len(every)} rows); dry rows had observed rain of {YELLOW_MAX:.0f}% of normal or less. Errors are in yield change %.

**Result rule for this report only (decided 2026-11-28):** for each year, the difference is 0%'s MAE minus the
model's MAE (positive = the model was better), and the mean and median are over years (each year counts once). A
mean difference under {TIE_POINTS} points is always a **tie**, whatever the share of years won. Only a mean difference
of {TIE_POINTS} points or more is a **win** (model better) or a **loss**. The earlier reports keep their own rule.

## Answer

{conclusion}

## 1. Severe drought only (observed rain {RED_MAX:.0f}% of normal or less)

Scored on the all-quarters rows: the main rows have too few severe rows. Years with fewer than {MIN_SEVERE_ROWS} severe
rows are too few to judge and left out of the verdict ({len(judged)} years judged: {', '.join(map(str, judged))}).
The shortfall line is the one of section 11 (threshold {YELLOW_MAX:.0f}). The past severe quarters average is the mean
actual change of the same crop's past quarters at {RED_MAX:.0f}% or less (years up to Y-1), 0% if there are none.

| Year | Severe main rows | Severe all-quarter rows | Judged |
|---|---|---|---|
{count_lines}

{_verdicts(results_1)}

{table_1}

**Difference per judged year** (0%'s MAE minus the model's MAE, positive = model better). Each year counts once in
the mean, so one year can decide the result:

| Year | Rows | {" | ".join(by_year.columns)} |
|---|---|{"---|" * len(by_year.columns)}
{by_year_lines}

{without_best}

## 2. Big producers

For each crop and year Y, the provinces in the top third (rounded up) by mean yearly planted area over the years
before Y.

{_verdicts([r for r in results_2 if r['group'] != 'other'])}

{table_2}

**Area-weighted MAE, all provinces, per crop.** Planted area (`area_ha`) is in every row. Each row is weighted by
its own planted area. Given per crop, because Palay is the total of Irrigated and Rainfed Palay and Corn of White and
Yellow Corn, so a pooled weight would count the same land twice.

{table_w}

## 3. Longer lags (observed rain only)

One fixed line without intercept on observed rain for this quarter and 1, 2 and 3 quarters earlier (each minus
100), plus ONI for this and last quarter, fitted per year on rows up to Y-1. Main rows keep the hindcast ONI.

{_verdicts(results_3)}

{table_3}

## 4. Crop overlap in the earlier reports

The main rows (the rows of `layer2_hindcast_accuracy`, `yield_diagnostic` and `yield_checks`) include both total
crops and their parts:
""" + "\n".join(f"- {total} rows: {n}, of which {both} have at least one of its parts ({', '.join(TOTAL_CROPS[total])}) "
                f"for the same province, year and quarter." for total, (n, both) in overlap.items()) + f"""

The main 0% comparison for the current model (predicted rain), again without the totals and with only the totals.
The old rule is the one of sections 11 and 12; the new rule is the one of this report. The earlier reports are
not changed.

{chr(10).join(overlap_lines)}

{overlap_text}

Limits: severe drought is rare ({len(judged)} judged years), so check 1 is noisy. Nothing here was used to choose a
model; any change must be chosen on the validation years (2009 to 2016), not on these results.
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    tables = load_tables()
    last_year = int(tables["rain"]["year"].max()) - 1
    results = [year_rows(year, tables) for year in range(HINDCAST_FIRST_YEAR, last_year + 1)]
    main_rows = pd.concat([m for m, _ in results], ignore_index=True)
    every = pd.concat([e for _, e in results], ignore_index=True)
    main_rows, every = add_inputs(main_rows, every, tables["yield"], rain_lags(tables["rain"]))
    write_report(main_rows, every)
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
