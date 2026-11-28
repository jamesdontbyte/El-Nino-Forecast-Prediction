"""Second yield diagnostic, report only: where does the yield error come from?

Plan: specs/honest-hindcast.md, section 12. Same rows, groups, honest window (fitted on years up
to Y-1 only) and win/tie/loss rule as section 11 (app/layer2/yield_diagnostic.py).

1. Within-year skill: the national mean per crop, year and quarter is removed from the actual and
   the predicted values, so only "which provinces are hit harder" is left. Not a forecast.
2. Past dry quarters average: a dry quarter gets the mean actual change of past dry quarters.
3. Normal-yield check: national mean departure per year, against the 10-year and a 5-year line.

Run from backend/:  python -m app.layer2.yield_checks
Writes notebooks/yield_checks.md. Nothing is saved, and no model or app response changes.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from app.data.load_crops import load_crops
from app.layer2.features import YIELD_TARGET, load_tables, yield_change
from app.layer2.map_output import YELLOW_MAX
from app.layer2.train import HINDCAST_FIRST_YEAR
from app.layer2.yield_diagnostic import CELL, TIE_POINTS, TIE_SHARE, compare, year_rows

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "yield_checks.md"
GROUPS = ["all", "dry", "other"]
MIN_PROVINCE_DRY = 5  # decided: a province and crop needs 5 past dry quarters for its own mean
EARLY_YEARS = range(2002, 2008)
BIAS_POINTS = 2.0  # decided: early mean at least 2 points above the 2008-2025 mean
FEW_DRY_SHARE = 0.25  # "very few": predicted rain flags under a quarter of the observed dry rows


def relative(frame: pd.DataFrame, columns: list[str], by: list[str]) -> pd.DataFrame:
    """`columns` minus their mean within each `by` cell (the national mean), so each cell's mean is 0."""
    out = frame.copy()
    for column in columns:
        out[column] = frame[column] - frame.groupby(by)[column].transform("mean")
    return out


def correlation(frame: pd.DataFrame, model: str, group: str) -> dict:
    """Pearson correlation of the model with the actual over the group's rows, and per year."""
    rows = frame if group == "all" else frame[frame["dry"] == (group == "dry")]
    pooled = float(rows[model].corr(rows[YIELD_TARGET]))
    yearly = rows.groupby("year").apply(lambda y: y[model].corr(y[YIELD_TARGET]), include_groups=False).dropna()
    return {"corr": pooled, "positive": int((yearly > 0).sum()), "years": len(yearly)}


def past_dry_means(yield_table: pd.DataFrame, year: int,
                   threshold: float = YELLOW_MAX) -> tuple[pd.Series, pd.Series]:
    """Mean actual change of past dry quarters (years before `year`): per crop, and per province and
    crop where it has at least MIN_PROVINCE_DRY of them."""
    dry = yield_table[(yield_table["year"] < year) & (yield_table["rain_pct"] <= threshold)]
    by_crop = dry.groupby("crop_type")[YIELD_TARGET].mean()
    by_province = dry.groupby(["crop_type", "province"])[YIELD_TARGET].agg(["mean", "size"])
    return by_crop, by_province.loc[by_province["size"] >= MIN_PROVINCE_DRY, "mean"]


def dry_average(rows: pd.DataFrame, is_dry: pd.Series, by_crop: pd.Series,
                by_province: pd.Series | None = None) -> np.ndarray:
    """The past dry mean for rows flagged dry, 0% for the others. With `by_province`, a province's own
    mean is used where it exists, else the crop mean."""
    value = rows["crop_type"].map(by_crop)
    if by_province is not None:
        own = pd.Series([by_province.get((c, p), np.nan) for c, p in zip(rows["crop_type"], rows["province"], strict=True)],
                        index=rows.index)
        value = own.fillna(value)
    return np.where(is_dry, value.fillna(0.0), 0.0)


def normal_yield_window(crops: pd.DataFrame, years: int) -> pd.Series:
    """A copy of features.normal_yield with `years` instead of 10, for the check only."""
    x = np.arange(years)

    def line_forward(window: np.ndarray) -> float:
        slope, intercept = np.polyfit(x, window, 1)
        return slope * years + intercept

    normals = []
    for _, group in crops.groupby(["crop_type", "province", "quarter"]):
        by_year = group.set_index("year")["yield_t_per_ha"]
        all_years = by_year.reindex(range(by_year.index.min(), by_year.index.max() + 1))
        line = all_years.rolling(years).apply(line_forward, raw=True).shift(1)
        normals.append(pd.Series(line.reindex(by_year.index).to_numpy(), index=group.index))
    return pd.concat(normals).reindex(crops.index)


def add_check_2(frame: pd.DataFrame, yield_table: pd.DataFrame, with_predicted: bool) -> pd.DataFrame:
    """Columns dry_crop_* and dry_prov_*: the past dry average, flagged by observed (and predicted) rain."""
    parts = []
    for year, rows in frame.groupby("year"):
        by_crop, by_province = past_dry_means(yield_table, year)
        rows = rows.copy()
        feeds = {"obs": rows["dry"]} | ({"pred": rows["pred_dry"]} if with_predicted else {})
        for feed, flag in feeds.items():
            rows[f"dry_crop_{feed}"] = dry_average(rows, flag, by_crop)
            rows[f"dry_prov_{feed}"] = dry_average(rows, flag, by_crop, by_province)
        parts.append(rows)
    return pd.concat(parts, ignore_index=True)


def _row(label: str, rows_set: str, c: dict, extra: str = "") -> str:
    return (f"| {label} | {rows_set} | {c['group']} | {c['rows']} | {c['model_mae']:.2f} | {c['base_mae']:.2f} "
            f"| {c['won']} of {c['years']} | {c['mean']:+.2f} | {c['median']:+.2f} | {c['percent']:+.1f}% "
            f"| **{c['result']}** |{extra}")


HEADER = ("| Model | Rows | Group | Rows | Model MAE | 0% MAE | Years won | Mean diff | Median diff "
          "| Mean diff % | Result |")


def check_1(main: pd.DataFrame, every: pd.DataFrame) -> tuple[str, list[dict]]:
    lines = [HEADER + " Correlation | Years with correlation above 0 |", "|---|" * 1 + "---|" * 12]
    results = []
    cases = [("current, predicted rain (the app)", "main", main, "current_pred", ["crop_type", "year", "quarter"]),
             ("current, observed rain", "main", main, "current_obs", ["crop_type", "year", "quarter"]),
             ("current, observed inputs", "all quarters", every, "current_obs", ["crop_type", "year", "quarter"]),
             ("current, predicted rain, mean over all crops", "main", main, "current_pred", ["year", "quarter"])]
    for label, rows_set, frame, model, by in cases:
        rel = relative(frame, [YIELD_TARGET, model], by)
        for group in GROUPS:
            c = {"group": group, **compare(rel, model, "zero", group)}
            k = correlation(rel, model, group)
            results.append({"label": label, "rows_set": rows_set, **c, **k})
            lines.append(_row(label, rows_set, c, f" {k['corr']:+.2f} | {k['positive']} of {k['years']} |"))
    return "\n".join(lines), results


def check_2(main: pd.DataFrame, every: pd.DataFrame) -> tuple[str, list[dict]]:
    lines = [HEADER, "|---|" + "---|" * 10]
    results = []
    cases = [(f"{level}, flagged by {flag} rain", rows_set, frame, f"dry_{key}_{feed}")
             for rows_set, frame, feeds in [("main", main, [("pred", "predicted"), ("obs", "observed")]),
                                            ("all quarters", every, [("obs", "observed")])]
             for feed, flag in feeds
             for key, level in [("crop", "crop mean"), ("prov", "province mean")]]
    for label, rows_set, frame, model in cases:
        for group in ["all", "dry"]:
            c = {"group": group, **compare(frame, model, "zero", group)}
            results.append({"label": label, "rows_set": rows_set, **c})
            lines.append(_row(label, rows_set, c))
    return "\n".join(lines), results


def dry_counts(main: pd.DataFrame) -> tuple[str, int, int]:
    counts = main.groupby("year").agg(rows=("dry", "size"), observed=("dry", "sum"), predicted=("pred_dry", "sum"),
                                      both=("dry", lambda d: int((d & main.loc[d.index, "pred_dry"]).sum())))
    lines = ["| Year | Rows | Dry by observed rain | Dry by predicted rain | Both |", "|---|---|---|---|---|"]
    lines += [f"| {y} | {r.rows} | {r.observed} | {r.predicted} | {r.both} |" for y, r in counts.iterrows()]
    lines.append(f"| Total | {counts['rows'].sum()} | {counts['observed'].sum()} | {counts['predicted'].sum()} "
                 f"| {counts['both'].sum()} |")
    return "\n".join(lines), int(counts["observed"].sum()), int(counts["predicted"].sum())


def normal_check(yield_table: pd.DataFrame, crops: pd.DataFrame, main: pd.DataFrame) -> pd.DataFrame:
    """Per year: national mean departure and 0% MAE against the 10-year and the 5-year line, same rows."""
    crops = crops.assign(normal5=normal_yield_window(crops, 5))
    crops["change5"] = yield_change(crops["yield_t_per_ha"], crops["normal5"])
    years = yield_table["year"].between(HINDCAST_FIRST_YEAR, main["year"].max())  # the hindcast years only
    rows = yield_table[years].merge(
        crops[CELL + ["change5"]], on=CELL, how="left", validate="one_to_one").dropna(subset=["change5"])
    rows = rows.assign(main=rows.set_index(CELL).index.isin(main.set_index(CELL).index))
    by_year = rows.groupby("year").agg(
        rows=(YIELD_TARGET, "size"), ten=(YIELD_TARGET, "mean"), five=("change5", "mean"),
        ten_mae=(YIELD_TARGET, lambda v: v.abs().mean()), five_mae=("change5", lambda v: v.abs().mean()))
    main_rows = rows[rows["main"]].groupby("year").agg(main_ten=(YIELD_TARGET, "mean"), main_five=("change5", "mean"))
    return by_year.join(main_rows)


def bias(series: pd.Series) -> dict:
    early, later = series[series.index.isin(EARLY_YEARS)], series[~series.index.isin(EARLY_YEARS)]
    positive, gap = int((early > 0).sum()), float(early.mean() - later.mean())
    return {"positive": positive, "early": float(early.mean()), "later": float(later.mean()), "gap": gap,
            "biased": positive >= 5 and gap >= BIAS_POINTS}


def _bias_line(label: str, b: dict) -> str:
    return (f"- {label}: {b['positive']} of 6 early years above 0; early mean {b['early']:+.2f}, 2008-2025 mean "
            f"{b['later']:+.2f}, gap {b['gap']:+.2f} points. **{'Biased positive' if b['biased'] else 'Not biased positive'}** "
            f"by the rule.")


def _verdicts(results: list[dict], groups: tuple = ("all", "dry")) -> str:
    return "\n".join(
        f"- {r['label']} ({r['rows_set']} rows, {r['group']}): **{r['result']}** against 0%, {r['mean']:+.2f} points "
        f"({r['percent']:+.1f}%), better in {r['won']} of {r['years']} years."
        for r in results if r["group"] in groups)


def write_report(main: pd.DataFrame, every: pd.DataFrame, normals: pd.DataFrame, path: Path = REPORT_PATH) -> None:
    table_1, results_1 = check_1(main, every)
    table_2, results_2 = check_2(main, every)
    counts, observed_dry, predicted_dry = dry_counts(main)
    few = predicted_dry < FEW_DRY_SHARE * observed_dry
    flag_years = sorted(main.loc[main["pred_dry"], "year"].unique())
    few_text = (f"Predicted rain flags **very few** rows dry: {predicted_dry} against {observed_dry} by observed rain "
                f"(under {FEW_DRY_SHARE:.0%}). So the predicted-rain version says little, and the **observed-rain "
                "version is the main result** of this check." if few else
                f"Predicted rain flags {predicted_dry} rows dry against {observed_dry} by observed rain, enough to "
                "judge both versions by count.")
    few_text += (f" But predicted rain flags rows only in {len(flag_years)} of {main['year'].nunique()} years "
                 f"({', '.join(map(str, flag_years))}), and nearly all rows in those years: in every other year the "
                 "predicted-rain version equals 0% exactly, so it cannot win those years.")
    b = {k: bias(normals[k]) for k in ["ten", "five", "main_ten", "main_five"]}
    normal_lines = "\n".join(
        f"| {y} | {int(r.rows)} | {r.ten:+.2f} | {r.five:+.2f} | {r.main_ten:+.2f} | {r.main_five:+.2f} "
        f"| {r.ten_mae:.2f} | {r.five_mae:.2f} |" for y, r in normals.iterrows())
    text = f"""# Second yield diagnostic

Made by `python -m app.layer2.yield_checks` (backend/). Do not edit by hand. Plan: `specs/honest-hindcast.md`
section 12. Report only: no model, `features.normal_yield` or app response was changed.

Same rows, groups, honest window and rule as `notebooks/yield_diagnostic.md`: main rows are Q2-Q3 with the
app's hindcast ONI ({len(main)} rows); all quarters use observed inputs ({len(every)} rows); dry rows had observed
rain of {YELLOW_MAX:.0f}% of normal or less. Anything fitted for year Y used only years up to Y-1. For each year,
the difference is 0%'s MAE minus the model's MAE (positive = the model was better). A **tie** is a mean
difference under {TIE_POINTS} points with {TIE_SHARE[0]:.0%} to {TIE_SHARE[1]:.0%} of the years won (10 to 14 of 24);
otherwise a **win** or a **loss** by the sign of the mean difference.

## 1. Within-year skill

**This is a diagnostic of which provinces are hit harder, not a forecast:** the national mean is not known in
advance. For each crop, year and quarter, the national mean over that crop's provinces is subtracted from the
actual and, separately, from the predicted values. 0% then means "every province moves like its crop's national
mean". The last model row uses the mean over all crops instead, to show whether that choice matters. The
correlation is Pearson's, over the group's rows; the last column counts the years where it was above 0.

{_verdicts(results_1)}

{table_1}

## 2. Past dry quarters average

A dry quarter gets the mean actual yield change of past dry quarters (observed rain {YELLOW_MAX:.0f}% or less, any
quarter, years up to Y-1) of the same crop ("crop mean"), or of the same province and crop when it has at least
{MIN_PROVINCE_DRY} of them ("province mean", else the crop mean). Other quarters get 0%. A quarter is flagged dry by the
app's predicted rain or by observed rain. With observed rain the other rows predict 0%, so they equal the baseline
by construction; only all and dry rows are shown.

**Rows flagged dry per year (main rows):**

{counts}

{few_text}

{_verdicts(results_2)}

{table_2}

## 3. Normal-yield check

National mean yield departure per year (all provinces and crops, equal weight per row), against the current
normal (a line through the 10 years before) and, as a check only, a line through the 5 years before. Same rows:
every yield row 2002-2025 with both normals, and the main rows among them. The 0% MAE is the mean absolute
departure: how far a year's rows are from their normal. No model was refitted on the 5-year target.

| Year | Rows | All rows, 10-year | All rows, 5-year | Main rows, 10-year | Main rows, 5-year | 0% MAE, 10-year | 0% MAE, 5-year |
|---|---|---|---|---|---|---|---|
{normal_lines}
| Mean |  | {normals['ten'].mean():+.2f} | {normals['five'].mean():+.2f} | {normals['main_ten'].mean():+.2f} | {normals['main_five'].mean():+.2f} | {normals['ten_mae'].mean():.2f} | {normals['five_mae'].mean():.2f} |

Rule (decided): the early years are **biased positive** when at least 5 of the 6 years 2002-2007 are above 0 and
their mean is at least {BIAS_POINTS:.0f} points above the 2008-2025 mean.

{_bias_line("All rows, 10-year normal", b["ten"])}
{_bias_line("All rows, 5-year normal", b["five"])}
{_bias_line("Main rows, 10-year normal", b["main_ten"])}
{_bias_line("Main rows, 5-year normal", b["main_five"])}

Limits: dry rows are few in some years, so dry results are noisy. Nothing here was used to choose a model; any
change must be chosen on the validation years (2009 to 2016), not on these results.
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    tables = load_tables()
    last_year = int(tables["rain"]["year"].max()) - 1
    results = [year_rows(year, tables) for year in range(HINDCAST_FIRST_YEAR, last_year + 1)]
    main_rows = add_check_2(pd.concat([m for m, _ in results], ignore_index=True), tables["yield"], True)
    every = add_check_2(pd.concat([e for _, e in results], ignore_index=True), tables["yield"], False)
    write_report(main_rows, every, normal_check(tables["yield"], load_crops(), main_rows))
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
