"""Layer 2 impact for one province and crop: rainfall and yield change per forecast quarter.

For each quarter of the climate scenario (app/layer2/scenario.py, specs/connected-inputs.md):
- rain_pct: rainfall % of normal from the scenario (and its dryness colour), with rain_low and
  rain_high (null in the historical average).
- yield_change_pct: predicted by the saved yield model from this and last quarter's rain % and ONI.
- normal_yield_t_per_ha: the straight line through the 10 previous years, extended one year.
- predicted_yield_t_per_ha: normal x (1 + change / 100).
When one of the 10 previous years has no yield, enough_data is false and the yield fields are null.

Needs the saved models: python -m app.layer1_forecast.train and python -m app.layer2.train.
"""

import pandas as pd

from app.data.load_crops import load_crops
from app.layer2.features import (
    RAIN_TARGET,
    crop_pcodes,
    load_lookup,
    normal_yield,
    oni_with_previous,
)
from app.layer2.map_output import PAST_EVENTS, dryness_colour
from app.layer2.scenario import climate_scenario

CROP_TYPES = ["Irrigated Palay", "Rainfed Palay", "Palay", "White Corn", "Yellow Corn", "Corn"]


def province_names(lookup: pd.DataFrame) -> list[str]:
    """Crop provinces from the lookup. Merged provinces appear once; NCR, Isabela and SGA have no name."""
    return sorted(crop_pcodes(lookup)["crop_name"].unique())


def previous_quarter(year: int, quarter: int) -> tuple[int, int]:
    return (year - 1, 4) if quarter == 1 else (year, quarter - 1)


def last_quarter_rain(observed: pd.DataFrame, predicted: pd.DataFrame, year: int, quarter: int) -> float:
    """Last quarter's rain %: observed if that quarter has rainfall data, otherwise predicted.

    `observed` has year, quarter, rain_pct_of_normal for one province; `predicted` has year,
    quarter, rain_pct for the forecast quarters of the same province.
    """
    prev_year, prev_quarter = previous_quarter(year, quarter)
    for table, column in [(observed, RAIN_TARGET), (predicted, "rain_pct")]:
        row = table[(table["year"] == prev_year) & (table["quarter"] == prev_quarter)]
        if not row.empty:
            return float(row[column].iloc[0])
    raise ValueError(f"No rainfall, observed or predicted, for {prev_year} Q{prev_quarter}.")


def cell_normals(crops: pd.DataFrame, province: str, crop: str, quarters: pd.DataFrame,
                 newest: bool = False) -> dict:
    """Normal yield (t/ha) per forecast (year, quarter) for one province and crop. Missing means not enough data.

    With `newest` (the historical average), each quarter gets the newest normal of its calendar
    quarter instead, because a far year (2040, or 1990) has no 10 years of crop data before it.
    """
    cell = crops[(crops["province"] == province) & (crops["crop_type"] == crop)]
    wanted = quarters[["year", "quarter"]]
    if newest:
        wanted = wanted.assign(year=int(crops["year"].max()) + 1)  # the trend line one year past the data
    have = set(zip(cell["year"], cell["quarter"]))
    # Forecast quarters not in the crop table yet (for example 2027 Q1) get an empty-yield row.
    extra = [{"crop_type": crop, "province": province, "year": y, "quarter": q, "yield_t_per_ha": float("nan")}
             for y, q in zip(wanted["year"], wanted["quarter"]) if (y, q) not in have]
    cell = pd.concat([cell, pd.DataFrame(extra)], ignore_index=True)  # unique index for normal_yield
    cell = cell.assign(normal=normal_yield(cell))
    if not newest:
        return {(int(r.year), int(r.quarter)): r.normal for r in cell.itertuples()}
    latest = cell.dropna(subset=["normal"]).sort_values("year").groupby("quarter")["normal"].last()
    return {(int(y), int(q)): latest.get(int(q)) for y, q in zip(quarters["year"], quarters["quarter"])}


def rounded(value) -> float | None:
    return None if value is None or pd.isna(value) else round(float(value), 1)


def impact_entries(quarter_rows: pd.DataFrame, observed: pd.DataFrame, normals: dict, yield_model) -> list[dict]:
    """One entry per row of `quarter_rows` (year, quarter, oni, oni_prev, rain_pct), in its order.

    rain_low and rain_high are copied when `quarter_rows` has them (a replay has none).

    `observed` is the province's observed rainfall, used for last quarter's rain when it exists.
    """
    result = []
    for q in quarter_rows.itertuples():
        rain_pct = float(q.rain_pct)
        entry = {
            "quarter": f"{q.year} Q{q.quarter}",
            "oni": round(float(q.oni), 2),
            "oni_prev": round(float(q.oni_prev), 2),
            "rain_pct": None if pd.isna(rain_pct) else round(rain_pct, 1),
            "rain_low": rounded(getattr(q, "rain_low", None)),
            "rain_high": rounded(getattr(q, "rain_high", None)),
            "colour": dryness_colour(round(rain_pct, 1)),
            "enough_data": False,
            "yield_change_pct": None,
            "normal_yield_t_per_ha": None,
            "predicted_yield_t_per_ha": None,
        }
        normal = normals.get((int(q.year), int(q.quarter)))
        if normal is None or pd.isna(normal) or normal <= 0 or pd.isna(rain_pct):
            result.append(entry)
            continue
        rain_prev = last_quarter_rain(observed, quarter_rows, int(q.year), int(q.quarter))
        # XGBoost accepts a missing rain % silently, so a quarter without rain is never predicted.
        if not pd.isna(rain_prev):
            inputs = pd.DataFrame([{
                "rain_pct": rain_pct,  # unrounded: rounding is only for display
                "rain_pct_prev": rain_prev,
                "oni": float(q.oni), "oni_prev": float(q.oni_prev),
            }])
            change = float(pd.Series(yield_model.predict(inputs)).clip(-100, 100).iloc[0])  # as in training
            entry.update({
                "enough_data": True,
                "yield_change_pct": round(change, 1),
                "normal_yield_t_per_ha": round(float(normal), 2),
                "predicted_yield_t_per_ha": round(float(normal) * (1 + change / 100), 2),
            })
        result.append(entry)
    return result


def province_impact(province: str, crop: str, scenario: dict, crops: pd.DataFrame, lookup: pd.DataFrame) -> list[dict]:
    """One entry per scenario quarter for the chosen province and crop.

    The rain, the observed rain for last quarter and the yield model all come from the scenario,
    so a hindcast never sees rain that fell after its anchor.
    """
    pcode = crop_pcodes(lookup).set_index("crop_name").loc[province, "rain_pcode"]
    rain = scenario["rain"][scenario["rain"]["pcode"] == pcode].drop(columns="pcode")
    rows = scenario["quarters"].merge(rain, on=["year", "quarter"], how="left")
    observed = scenario["observed_rain"][scenario["observed_rain"]["pcode"] == pcode]
    newest = scenario["mode"] == "historical_average"  # a far year uses the newest normal
    normals = cell_normals(crops, province, crop, scenario["quarters"], newest=newest)
    return impact_entries(rows, observed, normals, scenario["models"]["yield"]["model"])


def replay_impact(province: str, crop: str, event: str, enso: pd.DataFrame, rain: pd.DataFrame,
                  crops: pd.DataFrame, lookup: pd.DataFrame, yield_model) -> list[dict]:
    """One entry per quarter of a past event (PAST_EVENTS), from observed rain and ONI, in time order."""
    pcode = crop_pcodes(lookup).set_index("crop_name").loc[province, "rain_pcode"]
    quarters = pd.DataFrame(sorted((year, quarter) for quarter, year in PAST_EVENTS[event].items()),
                            columns=["year", "quarter"])
    quarters = quarters.merge(oni_with_previous(enso), on=["year", "quarter"], how="left")
    if quarters[["oni", "oni_prev"]].isna().any().any():
        raise ValueError(f"Replay quarters need observed ONI for this and last quarter:\n{quarters}")
    observed = rain[rain["pcode"] == pcode]
    rows = quarters.merge(observed[["year", "quarter", RAIN_TARGET]], on=["year", "quarter"], how="left")
    rows = rows.rename(columns={RAIN_TARGET: "rain_pct"})
    return impact_entries(rows, observed, cell_normals(crops, province, crop, quarters), yield_model)


def load_impact(province: str, crop: str, year: int | None = None) -> dict:
    """Impact for one province and crop from the climate scenario for the optional target year."""
    scenario = climate_scenario(year, province, crop)
    saved = scenario["models"]
    return {
        "province": province,
        "crop": crop,
        "mode": scenario["mode"],
        "mode_label": scenario["mode_label"],
        "models_used": {"rain": saved["rain"]["model_name"], "yield": saved["yield"]["model_name"]},
        "training": saved["training"],
        "quarters": province_impact(province, crop, scenario, load_crops(), load_lookup()),
    }
