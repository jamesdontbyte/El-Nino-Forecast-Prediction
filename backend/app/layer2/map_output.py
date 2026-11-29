"""Layer 2 map output: rainfall percent of normal and a dryness colour for every map shape.

For each quarter the Layer 1 forecast covers, four views (decisions in specs/layer2-impact.md):
- prediction: rainfall predicted by the saved rain model from the forecast ONI.
- normal: observed rainfall in the latest year whose same quarter was neutral.
- el_nino_2015_16 and el_nino_2023_24: observed rainfall for that quarter inside each event.

Colours use PAGASA's rainfall bands: red 40% of normal or less, yellow 80% or less,
otherwise green. Shapes with no rainfall (City of Isabela, Special Geographic Area) are grey.

Run from backend/:  python -m app.layer2.map_output   (prints colour counts per view)
Needs the saved models: python -m app.layer1_forecast.train and python -m app.layer2.train.
"""

import pandas as pd

from app.api.forecast import layer1_for_year
from app.data.load_rainfall import load_rainfall
from app.layer2 import train as layer2_train
from app.layer2.features import RAIN_TARGET, load_lookup
from app.layer2.scenario import (
    combined_oni,
    forecast_quarters,
    predicted_rain,
    quarter_phase,
)

RED_MAX = 40.0  # PAGASA "way below normal": 40% of normal or less
YELLOW_MAX = 80.0  # PAGASA "below normal": 41 to 80%

# Which year's quarter falls inside each past event (decided). 2023-24 has no Q2 inside it.
PAST_EVENTS = {
    "el_nino_2015_16": {1: 2016, 2: 2016, 3: 2015, 4: 2015},
    "el_nino_2023_24": {1: 2024, 3: 2023, 4: 2023},
}


def dryness_colour(rain_pct: float | None) -> str:
    """PAGASA band colour. Pass the rounded value, so the colour matches the shown number."""
    if rain_pct is None or pd.isna(rain_pct):
        return "grey"
    if rain_pct <= RED_MAX:
        return "red"
    if rain_pct <= YELLOW_MAX:
        return "yellow"
    return "green"


def _shapes(lookup: pd.DataFrame, rain_by_pcode: pd.DataFrame) -> list[dict]:
    """One entry per map shape. Merged shapes share their province's rainfall."""
    shapes = lookup[["map_psgc", "crop_name", "rain_pcode"]].merge(
        rain_by_pcode, left_on="rain_pcode", right_on="pcode", how="left", validate="many_to_one")
    result = []
    for row in shapes.itertuples():
        rain_pct = None if pd.isna(row.rain_pct) else round(float(row.rain_pct), 1)
        result.append({
            "map_psgc": row.map_psgc,
            "province": None if pd.isna(row.crop_name) else row.crop_name,
            "rain_pct": rain_pct,
            "colour": dryness_colour(rain_pct),
        })
    return result


def _observed_view(rain: pd.DataFrame, lookup: pd.DataFrame, year: int | None, quarter: int) -> dict:
    rows = rain[(rain["year"] == year) & (rain["quarter"] == quarter)]
    return {"year": year, "shapes": _shapes(lookup, rows[["pcode", RAIN_TARGET]].rename(
        columns={RAIN_TARGET: "rain_pct"}))}


def latest_neutral_year(rain: pd.DataFrame, phases: pd.DataFrame, quarter: int) -> int | None:
    """The latest year whose `quarter` was neutral and has rainfall data."""
    with_rain = rain[["year", "quarter"]].drop_duplicates()
    neutral = phases[(phases["phase"] == "Neutral") & (phases["quarter"] == quarter)]
    candidates = neutral.merge(with_rain, on=["year", "quarter"])
    return None if candidates.empty else int(candidates["year"].max())


def map_views(enso: pd.DataFrame, forecast_series: list[dict], rain: pd.DataFrame,
              lookup: pd.DataFrame, rain_model) -> list[dict]:
    """All views for every forecast quarter, as plain dicts ready for JSON."""
    quarters = forecast_quarters(enso, combined_oni(enso, forecast_series))
    predicted = predicted_rain(quarters, sorted(rain["pcode"].unique()), rain_model)
    phases = quarter_phase(enso)

    output = []
    for q in quarters.itertuples():
        this_quarter = predicted[(predicted["year"] == q.year) & (predicted["quarter"] == q.quarter)]
        views = {
            "prediction": {"year": int(q.year), "shapes": _shapes(lookup, this_quarter[["pcode", "rain_pct"]])},
            "normal": _observed_view(rain, lookup, latest_neutral_year(rain, phases, q.quarter), q.quarter),
        }
        for name, years in PAST_EVENTS.items():
            views[name] = _observed_view(rain, lookup, years.get(q.quarter), q.quarter)
        output.append({
            "quarter": f"{q.year} Q{q.quarter}",
            "oni": round(float(q.oni), 2),
            "oni_prev": round(float(q.oni_prev), 2),
            "views": views,
        })
    return output


def load_map_views(year: int | None = None) -> list[dict]:
    """Map views from the saved models and the processed data. A past `year` gives a hindcast."""
    enso, forecast_series, mode = layer1_for_year(year)
    rain_model = layer2_train.load_layer2_models(year if mode == "hindcast" else None)["rain"]["model"]
    return map_views(enso, forecast_series, load_rainfall(), load_lookup(), rain_model)


def main() -> None:
    for quarter in load_map_views():
        print(f"\n{quarter['quarter']}: ONI {quarter['oni']}, last quarter {quarter['oni_prev']}")
        for name, view in quarter["views"].items():
            counts = pd.Series([shape["colour"] for shape in view["shapes"]]).value_counts()
            text = ", ".join(f"{colour} {counts.get(colour, 0)}" for colour in ["green", "yellow", "red", "grey"])
            print(f"  {name:16s} year {view['year']}: {text}")


if __name__ == "__main__":
    main()
