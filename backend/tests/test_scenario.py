import pandas as pd
import pytest

from app.layer2.scenario import forecast_scenario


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
