"""How accurate the saved hindcast models are, next to a last-known-ONI baseline.

For every hindcast year, the year's own models forecast leads 1 to 6 from March (the same
code path as GET /api/forecast?year=YYYY). The baseline predicts ONI(March) for all six months.
Reads the saved model only: it never trains or changes a model.

Run from backend/:  python -m app.layer1_forecast.hindcast_accuracy
Writes notebooks/hindcast_accuracy.md.
"""

from pathlib import Path

import pandas as pd

from app.api.forecast import forecast_from_bundle
from app.layer1_forecast import models, train

REPORT_PATH = Path(__file__).resolve().parents[3] / "notebooks" / "hindcast_accuracy.md"


def hindcast_errors(bundle: dict, table: pd.DataFrame, era5: pd.DataFrame | None) -> pd.DataFrame:
    """One row per (year, lead): predicted, baseline, and observed ONI. Unobserved months are dropped."""
    observed = table.set_index("date")["oni"]
    rows = []
    for year in sorted(bundle["hindcast_models"]):
        anchor = train.hindcast_anchor(year)
        cut = table[table["date"] <= anchor]
        result = forecast_from_bundle(bundle, cut, era5, hindcast_year=year)
        for lead, month in enumerate(result["forecast_series"], start=1):
            target = pd.Timestamp(month["month"])
            if target not in observed.index:
                continue
            rows.append({
                "year": year,
                "lead": lead,
                "era5_used": result["era5_used"],
                "predicted": month["oni"],  # rounded to 2 decimals by the API output; error at most 0.005
                "baseline": observed[anchor],
                "actual": observed[target],
            })
    errors = pd.DataFrame(rows)
    errors["model_error"] = (errors["predicted"] - errors["actual"]).abs()
    errors["baseline_error"] = (errors["baseline"] - errors["actual"]).abs()
    return errors


def summarise(errors: pd.DataFrame) -> dict:
    """MAE per year, per lead, and overall, for the model and the baseline."""
    columns = {"model_error": "model_mae", "baseline_error": "baseline_mae"}
    mean_errors = errors[list(columns)]
    by_year = mean_errors.groupby(errors["year"]).mean().rename(columns=columns)
    by_lead = mean_errors.groupby(errors["lead"]).mean().rename(columns=columns)
    return {
        "by_year": by_year,
        "by_lead": by_lead,
        "overall": mean_errors.mean().rename(columns),
        "worst_years": by_year.nlargest(5, "model_mae"),
    }


def _table(frame: pd.DataFrame, index_name: str) -> str:
    lines = [f"| {index_name} | Model MAE | Baseline MAE |", "|---|---|---|"]
    lines += [f"| {index} | {row.model_mae:.3f} | {row.baseline_mae:.3f} |" for index, row in frame.iterrows()]
    return "\n".join(lines)


def write_report(summary: dict, errors: pd.DataFrame, path: Path = REPORT_PATH) -> None:
    overall = summary["overall"]
    years = errors["year"]
    era5_years = errors.loc[errors["era5_used"], "year"].nunique()
    text = f"""# Hindcast accuracy

Made by `python -m app.layer1_forecast.hindcast_accuracy` (backend/). Do not edit by hand.

Each hindcast year {years.min()} to {years.max()} uses its own saved models, fitted on data up to
March of that year, and forecasts April to September. Baseline: the last known ONI (March) for all
six months. MAE is in ONI degrees C, over {len(errors)} forecast months. ERA5 was used in {era5_years}
of {years.nunique()} years; the rest used the ONI-only fallback.

## Overall

| | Model MAE | Baseline MAE |
|---|---|---|
| All years and leads | {overall["model_mae"]:.3f} | {overall["baseline_mae"]:.3f} |

## By lead (months ahead)

{_table(summary["by_lead"], "Lead")}

## Five worst years (by model MAE)

{_table(summary["worst_years"], "Year")}

## By year

{_table(summary["by_year"], "Year")}

Limits: the model type was chosen on 2009 to 2016, past ONI and ERA5 are cleaner now than at the
time, so these hindcasts look better than real forecasts were (specs/layer1-forecast.md, section 12).
"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    table = models.load_enso_monthly()
    bundle = train.load_model(train.SAVED_MODELS_DIR)
    errors = hindcast_errors(bundle, table, models.load_era5_monthly())
    summary = summarise(errors)
    write_report(summary, errors)
    print(summary["overall"].round(3).to_string())
    print(f"Saved {REPORT_PATH}")


if __name__ == "__main__":
    main()
