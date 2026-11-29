import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.layer2 import municipal_map
from app.layer2.features import load_lookup
from main import app
from tests.test_api_layer2 import saved_models_exist

client = TestClient(app)
KALAYAAN = "1705321000"  # 0 km², far out at sea: the only municipality with no rain value
OBSERVED_VIEWS = ["normal", "el_nino_2015_16", "el_nino_2023_24"]
NO_PROVINCE_RAIN = {"0990100000", "1999900000"}  # City of Isabela and the Special Geographic Area


def test_municipal_rows_use_pagasa_bands_and_null_for_no_value():
    rain = pd.DataFrame({
        "adm3_psgc": ["0000000001", "0000000002", "0000000003", "0000000004", "1705300000"],
        "map_psgc": ["0102800000", "0102800000", "0102800000", "1303900000", "1705300000"],
        "year": [2025, 2025, 2025, 2025, None],  # the last one is like Kalayaan: no rain at all
        "quarter": [4, 4, 4, 4, None],
        "rain_pct_of_normal": [40.04, 80.0, 80.06, 300.0, None],
    })
    lookup = pd.DataFrame({"map_psgc": ["102800000", "1303900000", "1705300000"],
                           "crop_name": ["Ilocos Norte", None, "Palawan"]})
    rows = {row["adm3_psgc"]: row for row in municipal_map.municipal_rows(rain, lookup, 2025, 4)}
    assert len(rows) == 5
    assert (rows["0000000001"]["rain_pct"], rows["0000000001"]["colour"]) == (40.0, "red")  # rounded first
    assert rows["0000000002"]["colour"] == "yellow"
    assert (rows["0000000003"]["rain_pct"], rows["0000000003"]["colour"]) == (80.1, "green")
    assert rows["0000000001"]["province"] == "Ilocos Norte"
    assert rows["0000000004"]["province"] is None  # NCR has no crop province
    assert rows["1705300000"]["rain_pct"] is None and rows["1705300000"]["colour"] == "grey"


def test_prediction_rows_take_the_province_shape_value():
    rain = pd.DataFrame({
        "adm3_psgc": ["0000000001", "0000000002", "0000000003"],
        "map_psgc": ["0102800000", "0102800000", "1999900000"],
        "year": [2025, 2025, 2025], "quarter": [4, 4, 4], "rain_pct_of_normal": [10.0, 200.0, 50.0],
    })
    lookup = pd.DataFrame({"map_psgc": ["102800000", "1999900000"], "crop_name": ["Ilocos Norte", None]})
    shapes = [{"map_psgc": "102800000", "rain_pct": 75.3, "colour": "yellow"},
              {"map_psgc": "1999900000", "rain_pct": None, "colour": "grey"}]  # no CHIRPS province
    rows = {row["adm3_psgc"]: row for row in municipal_map.prediction_rows(rain, lookup, shapes)}
    assert [(row["rain_pct"], row["colour"]) for row in rows.values()] == [
        (75.3, "yellow"), (75.3, "yellow"), (None, "grey")]  # their own observed rain is ignored
    assert rows["0000000001"]["province"] == "Ilocos Norte"


def test_unknown_view_is_422():
    response = client.get("/api/municipal_map", params={"quarter": "2026 Q4", "view": "rainfall"})
    assert response.status_code == 422 and "prediction" in response.json()["detail"]


def test_missing_municipal_shapes_give_503(monkeypatch, tmp_path):
    monkeypatch.setattr(municipal_map, "MUNICIPAL_DIR", tmp_path)
    assert client.get("/api/municipal_shapes").status_code == 503


@pytest.fixture
def real_files():
    if not saved_models_exist() or not municipal_map.MUNICIPAL_RAIN_PATH.exists():
        pytest.skip("saved models or municipal rain are missing: run both train commands "
                    "and python -m app.layer2.municipal_rain")


def test_unknown_quarter_is_422_and_missing_rain_file_is_503(real_files, monkeypatch, tmp_path):
    assert client.get("/api/municipal_map", params={"quarter": "1999 Q1", "view": "normal"}).status_code == 422
    monkeypatch.setattr(municipal_map, "MUNICIPAL_RAIN_PATH", tmp_path / "municipal_rain_quarterly.csv")
    response = client.get("/api/municipal_map", params={"quarter": "2026 Q4", "view": "normal"})
    assert response.status_code == 503 and "app.layer2.municipal_rain" in response.json()["detail"]


def test_municipal_shapes_and_map_match(real_files):
    features = client.get("/api/municipal_shapes").json()["features"]
    codes = [feature["properties"]["adm3_psgc"] for feature in features]
    assert len(features) == 1642 and len(set(codes)) == 1642 and all(len(code) == 10 for code in codes)
    provinces = {feature["properties"]["map_psgc"] for feature in features}
    assert provinces == set(load_lookup()["map_psgc"].str.zfill(10))  # every province shape has municipalities

    province_map = {entry["quarter"]: entry for entry in client.get("/api/map").json()["quarters"]}
    for quarter, entry in province_map.items():
        for view in OBSERVED_VIEWS:
            body = client.get("/api/municipal_map", params={"quarter": quarter, "view": view}).json()
            assert body["year"] == entry["views"][view]["year"]  # same year as the province map
            rows = {row["adm3_psgc"]: row for row in body["municipalities"]}
            assert set(rows) == set(codes)
            no_value = [code for code, row in rows.items() if row["rain_pct"] is None]
            assert no_value == [KALAYAAN] and rows[KALAYAAN]["colour"] == "grey"


def test_hindcast_year_reaches_the_municipal_map(real_files):
    params = {"quarter": "2015 Q3", "view": "el_nino_2015_16"}
    assert client.get("/api/municipal_map", params=params).status_code == 422  # not a live forecast quarter
    body = client.get("/api/municipal_map", params=params | {"year": 2015}).json()
    assert body["year"] == 2015 and len(body["municipalities"]) == 1642
    assert body["mode"] == "hindcast" and "2015" in body["mode_label"]


@pytest.mark.parametrize("year, quarter, mode", [
    (None, "2026 Q4", "forecast"), (2002, "2002 Q3", "hindcast"),
    (2040, "2040 Q1", "historical_average"), (1990, "1990 Q4", "historical_average"),
])
def test_municipal_map_works_in_every_mode(real_files, year, quarter, mode):
    params = {"quarter": quarter, "view": "normal"} | ({} if year is None else {"year": year})
    response = client.get("/api/municipal_map", params=params)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == mode and body["mode_label"] and len(body["municipalities"]) == 1642
    assert body["year"] is not None  # the normal view always has a neutral year


@pytest.mark.parametrize("year", [None, 2015, 2040])  # forecast, hindcast, historical average
def test_prediction_view_matches_the_province_map(real_files, year):
    year_param = {} if year is None else {"year": year}
    province_map = client.get("/api/map", params=year_param).json()
    entry = province_map["quarters"][0]
    by_shape = {shape["map_psgc"].zfill(10): shape for shape in entry["views"]["prediction"]["shapes"]}
    body = client.get("/api/municipal_map",
                      params={"quarter": entry["quarter"], "view": "prediction"} | year_param).json()
    rows = body["municipalities"]
    assert len({row["adm3_psgc"] for row in rows}) == 1642 and body["mode"] == province_map["mode"]
    for row in rows:
        shape = by_shape[row["map_psgc"]]
        assert (row["rain_pct"], row["colour"]) == (shape["rain_pct"], shape["colour"])
    grey = [row for row in rows if row["colour"] == "grey"]
    assert len(grey) == 9 and {row["map_psgc"] for row in grey} == NO_PROVINCE_RAIN
