"""The shared climate scenario for Layers 2 and 3 (specs/connected-inputs.md).

climate_scenario(year) is built once per request. The impact, the maps and the simulation read
their quarters, ONI and rain only from it. It is a plain dict:
- year, province, crop: the inputs (province and crop are only carried along)
- mode ("forecast", "hindcast" or "historical_average") and mode_label (plain text for the page)
- enso: the ONI table as known "now" (cut at the March anchor for a hindcast)
- quarters: year, quarter, oni, oni_prev
- rain: year, quarter, pcode, rain_pct, rain_low, rain_high for every province
- observed_rain: the rain known "now", for last quarter's rain
- models: the Layer 2 bundle (rain, yield, training)

historical_average (years before 2002 and after the forecast) uses no forecast at all: the mean
observed rain and ONI of past El Nino quarters, for Q1 to Q4 of the target year.

The quarter helpers below turn the Layer 1 forecast into quarters and predicted rain. They moved
from map_output.py unchanged, so the scenario can use them without an import cycle.
"""

import pandas as pd

from app.api.forecast import (
    FIRST_CROP_IMPACT_YEAR,
    forecast_mode,
    layer1_for_year,
    mode_label,
)
from app.data.load_rainfall import load_rainfall
from app.layer1_forecast.labels import find_events
from app.layer1_forecast.models import load_enso_monthly
from app.layer2 import train as layer2_train
from app.layer2.features import (
    RAIN_TARGET,
    add_previous_quarter,
    oni_with_previous,
    quarterly_oni,
)

EVENT_MONTHS_NEEDED = 2  # decided: a quarter is El Nino (or La Nina) if 2 of its 3 months are in an event


def _event_months(monthly: pd.DataFrame, events: pd.DataFrame) -> pd.Series:
    """True for months inside an event. An ongoing event runs to the last month of data."""
    last_month = monthly["date"].max()
    inside = pd.Series(False, index=monthly.index)
    for _, event in events.iterrows():
        end = last_month if pd.isna(event["end_month"]) else event["end_month"]
        inside |= monthly["date"].between(event["start_month"], end)
    return inside


def quarter_phase(enso: pd.DataFrame) -> pd.DataFrame:
    """El Nino, La Nina, Neutral or Mixed for each quarter with all 3 months observed.

    Uses observed ONI only: forecast months would stretch the ongoing event.
    La Nina events are found by running the El Nino rule on -ONI.
    """
    monthly = enso[["date", "oni"]].dropna().reset_index(drop=True)
    monthly = monthly.assign(
        year=monthly["date"].dt.year, quarter=monthly["date"].dt.quarter,
        el_nino=_event_months(monthly, find_events(monthly)),
        la_nina=_event_months(monthly, find_events(monthly.assign(oni=-monthly["oni"]))),
    )
    quarters = monthly.groupby(["year", "quarter"], as_index=False).agg(
        months=("oni", "size"), el_nino=("el_nino", "sum"), la_nina=("la_nina", "sum"))
    quarters = quarters[quarters["months"] == 3].copy()

    quarters["phase"] = "Mixed"  # touches an event with only one month
    quarters.loc[(quarters["el_nino"] == 0) & (quarters["la_nina"] == 0), "phase"] = "Neutral"
    quarters.loc[quarters["la_nina"] >= EVENT_MONTHS_NEEDED, "phase"] = "La Nina"
    quarters.loc[quarters["el_nino"] >= EVENT_MONTHS_NEEDED, "phase"] = "El Nino"  # checked first, so it wins
    return quarters[["year", "quarter", "phase"]].reset_index(drop=True)


def combined_oni(enso: pd.DataFrame, forecast_series: list[dict]) -> pd.DataFrame:
    """Quarterly ONI (with last quarter's) from observed months, then forecast months after them.

    Each month uses the observed ONI if it exists, otherwise the forecast. A quarter needs
    all 3 months.
    """
    observed = enso[["date", "oni"]].dropna()
    forecast = pd.DataFrame({
        "date": pd.to_datetime([row["month"] + "-01" for row in forecast_series]),
        "oni": [row["oni"] for row in forecast_series],
    })
    forecast = forecast[forecast["date"] > observed["date"].max()]  # observed months win
    monthly = pd.concat([observed, forecast], ignore_index=True)
    return add_previous_quarter(quarterly_oni(monthly), "oni", keys=[])


def forecast_quarters(enso: pd.DataFrame, oni: pd.DataFrame) -> pd.DataFrame:
    """The quarters after the last observed month: the ones only the forecast covers."""
    last = enso[["date", "oni"]].dropna()["date"].max()
    later = (oni["year"] > last.year) | ((oni["year"] == last.year) & (oni["quarter"] > last.quarter))
    quarters = oni[later].reset_index(drop=True)
    if quarters.empty or quarters[["oni", "oni_prev"]].isna().any().any():
        # XGBoost would quietly accept a missing ONI and predict nonsense.
        raise ValueError(f"Forecast quarters need ONI for this and last quarter:\n{quarters}")
    return quarters


def predicted_rain(quarters: pd.DataFrame, pcodes: list[str], rain_model) -> pd.DataFrame:
    """Predicted rainfall % for every province and forecast quarter."""
    rows = quarters[["year", "quarter", "oni", "oni_prev"]].merge(pd.DataFrame({"pcode": pcodes}), how="cross")
    # The model was trained with an int quarter and str pcode; other types are silently ignored.
    rows = rows.astype({"quarter": int, "pcode": str, "oni": float, "oni_prev": float})
    return rows.assign(rain_pct=rain_model.predict(rows))


def known_rain(enso: pd.DataFrame, rain: pd.DataFrame) -> pd.DataFrame:
    """Observed rain up to the last quarter in `enso`, so a hindcast never sees later rain."""
    last = enso[["date", "oni"]].dropna()["date"].max()  # the same "now" as forecast_quarters
    known = (rain["year"] < last.year) | ((rain["year"] == last.year) & (rain["quarter"] <= last.quarter))
    return rain[known]


def band_rain(enso: pd.DataFrame, forecast_series: list[dict], pcodes: list[str], rain_model) -> pd.DataFrame:
    """Predicted rain at the central ONI, plus rain_low and rain_high over the three runs.

    The runs are at the central ONI and the two band ends. The range is the smallest and largest
    of all three: XGBoost does not always give more rain for a lower ONI, so the central value
    can fall outside the two band-end values alone.
    """
    def rain_for(key: str) -> pd.Series:
        series = [month | {"oni": month[key]} for month in forecast_series]
        return predicted_rain(forecast_quarters(enso, combined_oni(enso, series)), pcodes, rain_model)["rain_pct"]

    central = predicted_rain(forecast_quarters(enso, combined_oni(enso, forecast_series)), pcodes, rain_model)
    runs = pd.concat([central["rain_pct"], rain_for("lower"), rain_for("upper")], axis=1)
    return central.assign(rain_low=runs.min(axis=1), rain_high=runs.max(axis=1))


def forecast_scenario(enso: pd.DataFrame, forecast_series: list[dict], rain: pd.DataFrame, rain_model) -> dict:
    """The quarters, rain and observed rain of a forecast or hindcast scenario."""
    quarters = forecast_quarters(enso, combined_oni(enso, forecast_series))
    predicted = band_rain(enso, forecast_series, sorted(rain["pcode"].unique()), rain_model)
    return {
        "enso": enso,
        "quarters": quarters[["year", "quarter", "oni", "oni_prev"]],
        "rain": predicted[["year", "quarter", "pcode", "rain_pct", "rain_low", "rain_high"]],
        "observed_rain": known_rain(enso, rain)[["year", "quarter", "pcode", RAIN_TARGET]],
    }


def average_scenario(year: int, enso: pd.DataFrame, rain: pd.DataFrame) -> dict:
    """Q1 to Q4 of `year` from the mean of past El Nino quarters (specs/connected-inputs.md, section 4).

    Per calendar quarter: the mean observed rain per province, the mean ONI, and the mean ONI of
    the quarter before each sample. Only quarters with rainfall data count. The Q4 average is
    also given as last year's Q4, so Q1 has a last quarter. No range: a spread of past years is
    not a confidence range.
    """
    phases = quarter_phase(enso)
    samples = phases.loc[phases["phase"] == "El Nino", ["year", "quarter"]]
    samples = samples.merge(rain[["year", "quarter"]].drop_duplicates(), on=["year", "quarter"])
    oni = oni_with_previous(enso).merge(samples, on=["year", "quarter"])
    quarters = oni.groupby("quarter", as_index=False)[["oni", "oni_prev"]].mean().assign(year=year)
    by_cell = rain.merge(samples, on=["year", "quarter"]).groupby(["pcode", "quarter"], as_index=False)
    average = by_cell[RAIN_TARGET].mean()
    first, last = int(samples["year"].min()), int(samples["year"].max())
    no_range = float("nan")
    return {
        "enso": enso,
        "quarters": quarters[["year", "quarter", "oni", "oni_prev"]],
        "rain": average.rename(columns={RAIN_TARGET: "rain_pct"}).assign(
            year=year, rain_low=no_range, rain_high=no_range,
        )[["year", "quarter", "pcode", "rain_pct", "rain_low", "rain_high"]],
        "observed_rain": average[average["quarter"] == 4].assign(year=year - 1)[
            ["year", "quarter", "pcode", RAIN_TARGET]],
        "mode_label": mode_label("historical_average", year, f"past El Niño years ({first}-{last})"),
    }


def scenario_mode(year: int | None, newest_month: pd.Timestamp) -> str:
    """forecast_mode, except that years before 2002 have no honest crop hindcast, so they use the average."""
    if year is None:
        return "forecast"
    if year < FIRST_CROP_IMPACT_YEAR:
        return "historical_average"
    return forecast_mode(year, newest_month)


def climate_scenario(year: int | None = None, province: str | None = None, crop: str | None = None) -> dict:
    """The scenario for an optional target year, from the saved models and data files.

    Missing files raise FileNotFoundError, which the routes turn into a 503.
    """
    enso = load_enso_monthly()
    mode = scenario_mode(year, enso["date"].max())
    inputs = {"year": year, "province": province, "crop": crop, "mode": mode}
    if mode == "historical_average":
        # The average needs no forecast, so the Layer 1 model and the hindcast files are never read.
        models = layer2_train.load_layer2_models(None)
        return inputs | {"models": models} | average_scenario(year, enso, load_rainfall())
    enso, forecast_series, mode = layer1_for_year(year)
    models = layer2_train.load_layer2_models(year if mode == "hindcast" else None)
    built = forecast_scenario(enso, forecast_series, load_rainfall(), models["rain"]["model"])
    return inputs | {"mode_label": mode_label(mode, year), "models": models} | built
