import math

import pandas as pd
import pytest

from app.layer2.impact import cell_normals
from app.layer2.scenario import average_scenario, forecast_scenario, scenario_mode


class OniRainModel:
    """Rain % = 100 - 100 x ONI, so a higher ONI gives less rain, like a real El Nino."""

    def predict(self, rows):
        return (100 - 100 * rows["oni"]).to_numpy()


def monthly(start: str, values: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"date": pd.date_range(start, periods=len(values), freq="MS"), "oni": values})


def test_forecast_scenario_rain_range_is_sorted_holds_the_central_value_and_rain_is_cut_at_now():
    enso = monthly("2026-07-01", [0.5, 0.5, 0.5])  # "now" is September 2026 (Q3)
    series = [{"month": f"{y}-{m:02d}", "oni": 1.0, "lower": 0.8, "upper": 1.2}
              for y, m in [(2026, 10), (2026, 11), (2026, 12), (2027, 1), (2027, 2), (2027, 3)]]
    rain = pd.DataFrame({"pcode": "P", "year": 2026, "quarter": [3, 4], "rain_pct_of_normal": [90.0, 999.0]})
    built = forecast_scenario(enso, series, rain, OniRainModel())

    assert built["quarters"][["year", "quarter"]].values.tolist() == [[2026, 4], [2027, 1]]
    first = built["rain"].iloc[0]
    assert first["rain_pct"] == pytest.approx(0.0)
    # The upper ONI gives the lower rain, so the ends are swapped into order.
    assert first["rain_low"] == pytest.approx(-20.0) and first["rain_high"] == pytest.approx(20.0)
    assert (built["rain"]["rain_low"] <= built["rain"]["rain_pct"]).all()
    assert (built["rain"]["rain_pct"] <= built["rain"]["rain_high"]).all()
    assert built["observed_rain"]["quarter"].tolist() == [3]  # 2026 Q4 is after "now"


class BumpyRainModel:
    """Not monotonic: ONI 1.0 gives 50%, every other ONI gives 80%."""

    def predict(self, rows):
        return [50.0 if abs(oni - 1.0) < 1e-9 else 80.0 for oni in rows["oni"]]


def test_rain_range_holds_the_central_value_when_the_model_is_not_monotonic():
    enso = monthly("2026-07-01", [1.0, 1.0, 1.0])
    series = [{"month": f"{y}-{m:02d}", "oni": 1.0, "lower": 0.8, "upper": 1.2}
              for y, m in [(2026, 10), (2026, 11), (2026, 12), (2027, 1), (2027, 2), (2027, 3)]]
    rain = pd.DataFrame({"pcode": "P", "year": 2026, "quarter": [3], "rain_pct_of_normal": [90.0]})
    first = forecast_scenario(enso, series, rain, BumpyRainModel())["rain"].iloc[0]
    assert (first["rain_low"], first["rain_pct"], first["rain_high"]) == (50.0, 50.0, 80.0)


def el_nino_enso() -> pd.DataFrame:
    # El Nino quarters: 2001 Q1-Q2, then 2002 Q3 to 2003 Q2 (one event from July 2002). Others neutral.
    values = [0.0] * 12 + [1.0] * 6 + [0.0] * 6 + [0.0] * 6 + [1.0] * 6 + [1.0] * 6 + [0.0] * 6 + [0.0] * 12
    return monthly("2000-01-01", values)


def el_nino_rain() -> pd.DataFrame:
    rows = [{"pcode": "P", "year": y, "quarter": q, "rain_pct_of_normal": 100.0}
            for y in range(2000, 2005) for q in range(1, 5)]
    rain = pd.DataFrame(rows).set_index(["year", "quarter"])
    for key, value in {(2001, 1): 40.0, (2003, 1): 60.0, (2001, 2): 80.0, (2002, 3): 30.0, (2002, 4): 70.0}.items():
        rain.loc[key, "rain_pct_of_normal"] = value
    return rain.reset_index()


def test_average_uses_el_nino_quarters_only_and_chains_q1_to_the_q4_average():
    built = average_scenario(2040, el_nino_enso(), el_nino_rain())
    rain = built["rain"].set_index("quarter")["rain_pct"]
    assert rain.to_dict() == {1: 50.0, 2: 90.0, 3: 30.0, 4: 70.0}  # neutral quarters (100%) are left out
    assert (built["rain"]["year"] == 2040).all()
    assert built["rain"]["rain_low"].isna().all() and built["rain"]["rain_high"].isna().all()
    assert built["observed_rain"][["year", "quarter", "rain_pct_of_normal"]].values.tolist() == [[2039, 4, 70.0]]
    assert built["mode_label"] == "Average of past El Niño years (2001-2003), not a forecast"


def test_average_oni_prev_chains_from_the_quarter_before_each_sample():
    quarters = average_scenario(2040, el_nino_enso(), el_nino_rain())["quarters"].set_index("quarter")
    assert quarters.loc[1, "oni"] == pytest.approx(1.0)
    assert quarters.loc[1, "oni_prev"] == pytest.approx(0.5)  # 2000 Q4 was 0, 2002 Q4 was 1
    assert quarters.loc[3, "oni_prev"] == pytest.approx(0.0)  # 2002 Q2 was neutral


@pytest.mark.parametrize("year, mode", [
    (None, "forecast"), (1960, "historical_average"), (2001, "historical_average"), (2002, "hindcast"),
    (2025, "hindcast"), (2026, "forecast"), (2027, "forecast"), (2028, "historical_average"),
    (2100, "historical_average"),
])
def test_scenario_mode_at_the_limits(year, mode):
    assert scenario_mode(year, pd.Timestamp("2026-09-01")) == mode  # B+6 is March 2027


def test_newest_normal_is_used_for_a_far_year():
    crops = pd.DataFrame([{"crop_type": "Palay", "province": "A", "year": year, "quarter": 1, "yield_t_per_ha": 4.0}
                          for year in range(2005, 2015)])
    quarters = pd.DataFrame({"year": [2040, 2040], "quarter": [1, 2]})
    assert math.isnan(cell_normals(crops, "A", "Palay", quarters)[(2040, 1)])  # no 10 years before 2040
    newest = cell_normals(crops, "A", "Palay", quarters, newest=True)
    assert newest[(2040, 1)] == pytest.approx(4.0)  # the 2005-2014 trend, one year on
    assert newest[(2040, 2)] is None  # no Q2 data at all: not enough data
