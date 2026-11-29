"""The shared climate scenario for Layers 2 and 3 (specs/connected-inputs.md).

The quarter helpers here turn the Layer 1 forecast into quarters and predicted rain. They moved
from map_output.py unchanged, so the scenario can use them without an import cycle.
"""

import pandas as pd

from app.layer1_forecast.labels import find_events
from app.layer2.features import add_previous_quarter, quarterly_oni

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
