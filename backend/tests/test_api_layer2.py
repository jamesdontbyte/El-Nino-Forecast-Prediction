import math

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.layer1_forecast import train as layer1_train
from app.layer2 import shapes
from app.layer2 import train as layer2_train
from app.layer2.features import load_lookup
from app.layer2.impact import CROP_TYPES, last_quarter_rain, province_impact
from app.layer2.scenario import forecast_scenario
from main import app

client = TestClient(app)


def saved_models_exist() -> bool:
    return all(path.exists() for path in [
        layer1_train.SAVED_MODELS_DIR / layer1_train.MODEL_FILE,
        layer2_train.SAVED_MODELS_DIR / layer2_train.RAIN_MODEL_FILE,
        layer2_train.SAVED_MODELS_DIR / layer2_train.YIELD_MODEL_FILE,
    ])


def test_options_lists_provinces_and_crops():
    options = client.get("/api/options").json()
    assert len(options["provinces"]) == 80 and all(options["provinces"])
    assert options["crops"] == CROP_TYPES


def test_unknown_province_or_crop_is_422():
    assert client.get("/api/impact", params={"province": "Atlantis", "crop": "Palay"}).status_code == 422
    assert client.get("/api/impact", params={"province": "Nueva Ecija", "crop": "Wheat"}).status_code == 422


def test_missing_models_give_503(monkeypatch, tmp_path):
    # Both layers keep their own copy of the folder, so both are pointed at an empty folder.
    monkeypatch.setattr(layer1_train, "SAVED_MODELS_DIR", tmp_path)
    monkeypatch.setattr(layer2_train, "SAVED_MODELS_DIR", tmp_path)
    for response in [client.get("/api/impact", params={"province": "Nueva Ecija", "crop": "Palay"}),
                     client.get("/api/map")]:
        assert response.status_code == 503
        assert "app.layer2.train" in response.json()["detail"]


def test_last_quarter_rain_is_observed_if_present_else_predicted():
    observed = pd.DataFrame({"year": [2026], "quarter": [3], "rain_pct_of_normal": [90.0]})
    predicted = pd.DataFrame({"year": [2026, 2027], "quarter": [4, 1], "rain_pct": [60.0, 40.0]})
    assert last_quarter_rain(observed, predicted, 2026, 4) == 90.0  # Q3 2026 was observed
    assert last_quarter_rain(observed, predicted, 2027, 1) == 60.0  # Q4 2026 is only predicted
    with pytest.raises(ValueError):
        last_quarter_rain(observed, predicted, 2026, 3)


class FixedRainModel:
    def predict(self, rows):
        return [70.0] * len(rows)


class RecordingYieldModel:
    def __init__(self):
        self.inputs = []

    def predict(self, inputs):
        self.inputs.append(inputs.iloc[0].to_dict())
        return [0.0]


def test_hindcast_uses_predicted_not_observed_rain_after_the_cut():
    # A table cut at March 2015, as in a 2015 hindcast. 2015 Q2 rain was really 999%, which must not leak.
    enso = pd.DataFrame({"date": pd.date_range("2014-01-01", "2015-03-01", freq="MS"), "oni": 0.5})
    forecast_series = [{"month": f"2015-{month:02d}", "oni": 1.0, "lower": 0.5, "upper": 1.5} for month in range(4, 10)]
    rain = pd.DataFrame({"pcode": "P", "year": 2015, "quarter": [1, 2], "rain_pct_of_normal": [50.0, 999.0]})
    crops = pd.DataFrame([{"crop_type": "Palay", "province": "A", "year": year, "quarter": quarter,
                           "yield_t_per_ha": 4.0} for year in range(2005, 2015) for quarter in (2, 3)])
    lookup = pd.DataFrame({"crop_name": ["A"], "rain_pcode": ["P"]})
    yield_model = RecordingYieldModel()
    scenario = forecast_scenario(enso, forecast_series, rain, FixedRainModel()) | {
        "mode": "hindcast", "models": {"yield": {"model": yield_model}}}
    entries = province_impact("A", "Palay", scenario, crops, lookup)
    assert [entry["quarter"] for entry in entries] == ["2015 Q2", "2015 Q3"]
    assert [inputs["rain_pct_prev"] for inputs in yield_model.inputs] == [50.0, 70.0]  # Q1 observed, Q2 predicted


@pytest.mark.parametrize("year", [1959, 2101])
def test_map_year_outside_1960_to_2100_is_422(year):
    for path, params in [("/api/map", {}), ("/api/municipal_map", {"quarter": "2015 Q3", "view": "normal"})]:
        assert client.get(path, params=params | {"year": year}).status_code == 422, path


@pytest.fixture
def real_files():
    if not saved_models_exist():
        pytest.skip("saved models are missing: run both train commands")


def test_map_route_with_real_files(real_files):
    response = client.get("/api/map")
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    body = response.json()
    assert body["mode"] == "forecast" and body["mode_label"] == "Live forecast"
    quarters = body["quarters"]
    assert len(quarters) == 2
    for quarter in quarters:
        assert len(quarter["views"]) == 4
        assert all(len(view["shapes"]) == 88 for view in quarter["views"].values())


def test_impact_route_with_real_files(real_files):
    response = client.get("/api/impact", params={"province": "Nueva Ecija", "crop": "Palay"})
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    body = response.json()
    assert body["models_used"]["yield"] == "departure_line"
    assert len(body["quarters"]) == 2
    for q in body["quarters"]:
        assert q["enough_data"] and math.isfinite(q["rain_pct"])
        expected = q["normal_yield_t_per_ha"] * (1 + q["yield_change_pct"] / 100)
        assert q["predicted_yield_t_per_ha"] == pytest.approx(expected, abs=0.01)


def test_thin_cell_has_no_yield(real_files):
    response = client.get("/api/impact", params={"province": "Batanes", "crop": "Irrigated Palay"})
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    for q in response.json()["quarters"]:
        assert q["enough_data"] is False and q["yield_change_pct"] is None
        assert q["normal_yield_t_per_ha"] is None and q["predicted_yield_t_per_ha"] is None
        assert q["rain_pct"] is not None  # rainfall is still shown


def test_shapes_route_has_88_shapes_matching_the_map_codes():
    if not shapes.SHAPES_DIR.exists():
        pytest.skip("shape files are missing (data is gitignored)")
    response = client.get("/api/shapes", headers={"Accept-Encoding": "gzip"})
    assert response.status_code == 200
    assert response.headers["content-encoding"] == "gzip"
    features = response.json()["features"]
    codes = [feature["properties"]["map_psgc"] for feature in features]
    assert len(features) == 88 and all(len(code) == 10 for code in codes)
    # /api/map takes its codes from the lookup, so matching the lookup means matching the map.
    assert set(codes) == set(load_lookup()["map_psgc"])
    assert all(feature["properties"]["name"] for feature in features)


def test_shape_coordinates_are_rounded_to_3_decimals():
    assert shapes.round_coordinates([[[120.571822, 17.786033], [1, 2.00049]]]) == [[[120.572, 17.786], [1, 2.0]]]


def test_missing_shape_files_give_503(monkeypatch, tmp_path):
    monkeypatch.setattr(shapes, "SHAPES_DIR", tmp_path)
    response = client.get("/api/shapes")
    assert response.status_code == 503
    assert "data file is missing" in response.json()["detail"]


def test_impact_year_omitted_is_forecast_and_past_year_is_hindcast(real_files):
    params = {"province": "Antique", "crop": "Palay"}
    response = client.get("/api/impact", params=params)
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    assert response.json()["mode"] == "forecast"
    assert response.json()["training"] is None
    hindcast = client.get("/api/impact", params=params | {"year": 2015}).json()
    assert hindcast["mode"] == "hindcast"
    assert hindcast["training"] == {"trained_up_to": 2014, "rain_years": "1981 to 2014",
                                    "yield_years": "1997 to 2014", "yield_training_years": 18}
    assert [q["quarter"] for q in hindcast["quarters"]] == ["2015 Q2", "2015 Q3"]


def test_map_hindcast_year_gives_that_years_quarters(real_files):
    response = client.get("/api/map", params={"year": 2015})
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    assert response.json()["mode"] == "hindcast"
    assert [quarter["quarter"] for quarter in response.json()["quarters"]] == ["2015 Q2", "2015 Q3"]


IMPACT = {"province": "Nueva Ecija", "crop": "Palay"}


def get_or_skip(path: str, params: dict) -> dict:
    response = client.get(path, params=params)
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    assert response.status_code == 200, (path, params, response.text)
    return response.json()


@pytest.mark.parametrize("year", [None, 2026, 2027])
def test_impact_forecast_mode_has_a_rain_range(real_files, year):
    body = get_or_skip("/api/impact", IMPACT | ({} if year is None else {"year": year}))
    assert body["mode"] == "forecast" and body["mode_label"] == "Live forecast"
    assert len(body["quarters"]) == 2
    for q in body["quarters"]:
        assert q["rain_low"] <= q["rain_pct"] <= q["rain_high"]


@pytest.mark.parametrize("year", [2002, 2015, 2025])
def test_impact_hindcast_mode_uses_that_years_models(real_files, year):
    body = get_or_skip("/api/impact", IMPACT | {"year": year})
    assert body["mode"] == "hindcast" and str(year) in body["mode_label"]
    assert [q["quarter"] for q in body["quarters"]] == [f"{year} Q2", f"{year} Q3"]
    assert body["training"]["trained_up_to"] == year - 1
    assert all(q["rain_low"] <= q["rain_pct"] <= q["rain_high"] for q in body["quarters"])


@pytest.mark.parametrize("year", [1990, 2001, 2028, 2040])
def test_impact_average_mode_fills_every_quarter(real_files, year):
    body = get_or_skip("/api/impact", IMPACT | {"year": year})
    assert body["mode"] == "historical_average"
    assert body["mode_label"].startswith("Average of past El Niño years") and body["training"] is None
    assert [q["quarter"] for q in body["quarters"]] == [f"{year} Q{n}" for n in range(1, 5)]
    for q in body["quarters"]:
        assert q["rain_low"] is None and q["rain_high"] is None
        assert q["enough_data"] and q["yield_change_pct"] is not None  # the newest normal fills far years


@pytest.mark.parametrize("year", [1959, 2101])
def test_impact_year_outside_1960_to_2100_is_422(year):
    assert client.get("/api/impact", params=IMPACT | {"year": year}).status_code == 422


def test_missing_hindcast_year_file_gives_503(real_files, monkeypatch):
    monkeypatch.setattr(layer2_train, "HINDCAST_DIR", "no_such_folder")
    for path, params in [("/api/impact", {"province": "Antique", "crop": "Palay", "year": 2015}),
                         ("/api/map", {"year": 2015}),
                         ("/api/municipal_map", {"quarter": "2015 Q3", "view": "normal", "year": 2015}),
                         ("/api/simulate", {"province": "Antique", "crop": "Palay", "year": 2015})]:
        response = client.get(path, params=params)
        assert response.status_code == 503, path
        assert "app.layer2.train" in response.json()["detail"]


@pytest.mark.parametrize("year, mode, quarters", [
    (2026, "forecast", 2), (2027, "forecast", 2), (2002, "hindcast", 2), (2025, "hindcast", 2),
    (1990, "historical_average", 4), (2001, "historical_average", 4), (2028, "historical_average", 4),
    (2040, "historical_average", 4),
])
def test_map_every_mode_has_coloured_shapes(real_files, year, mode, quarters):
    body = get_or_skip("/api/map", {"year": year})
    assert body["mode"] == mode and len(body["quarters"]) == quarters
    for quarter in body["quarters"]:
        assert quarter["quarter"].startswith(str(year)) or mode == "forecast"
        shapes = quarter["views"]["prediction"]["shapes"]
        assert len(shapes) == 88 and sum(shape["colour"] == "grey" for shape in shapes) == 2
