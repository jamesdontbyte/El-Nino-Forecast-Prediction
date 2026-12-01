import gzip

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.layer2 import cropland, municipal_map
from app.layer2.cropland import (
    count_cells,
    farmland_by_municipality,
    georeference,
    is_farmland,
    rectangles,
    row_runs,
)
from main import app

client = TestClient(app)


def square(low_x, low_y, size):
    return [[low_x, low_y], [low_x + size, low_y], [low_x + size, low_y + size], [low_x, low_y + size],
            [low_x, low_y]]


def test_cell_share_threshold_and_sea_and_water_are_not_land():
    # Two 2 x 2 cells side by side. Left: 1 cropland, 1 forest (10), 2 sea -> 1 of 2 land pixels.
    # Right: 1 cropland, 3 water -> 1 of 1 land pixel. A third check: all forest -> not farmland.
    classes = np.array([[40, 10, 40, 80],
                        [0, 0, 80, 80]])
    cropland, land = count_cells(classes, 2)
    assert cropland.tolist() == [[1, 1]] and land.tolist() == [[2, 1]]
    assert is_farmland(cropland, land).tolist() == [[True, True]]
    # 1 of 5 land pixels is 20%, under the 25% threshold; 0 land is never farmland.
    assert is_farmland(np.array([1, 0]), np.array([5, 0])).tolist() == [False, False]


def test_georeference_gives_the_80_m_pixel_size():
    lon_left, lat_top, pixel = georeference((0, 0, 0, 123.0, 15.0, 0), 4500)
    assert (lon_left, lat_top) == (123.0, 15.0) and pixel == 3 / 4500


def test_neighbouring_cells_in_a_row_become_one_rectangle():
    mask = np.array([[True, True, False, True],
                     [False, True, True, True]])
    assert row_runs(mask) == [(0, 0, 2), (0, 3, 4), (1, 1, 4)]
    first = rectangles(0, 0, mask, north=1.0, west=120.0)[0]
    assert first == [[[120.0, 0.99], [120.02, 0.99], [120.02, 1.0], [120.0, 1.0], [120.0, 0.99]]]


def test_each_cell_goes_to_the_municipality_holding_its_centre():
    # A 2 x 4 grid of 0.01 cells from (0, 0) to (0.04, 0.02). A holds the left two columns, B the next
    # one; the right column is in neither and is dropped. B also overlaps A, but A comes first.
    farmland = np.ones((2, 4), dtype=bool)
    municipalities = [
        {"adm3_psgc": "A", "geometry": {"type": "Polygon", "coordinates": [square(0, 0, 0.02)]}},
        {"adm3_psgc": "B", "geometry": {"type": "MultiPolygon",
                                        "coordinates": [[square(0, 0, 0.02)], [square(0.02, 0, 0.01)],
                                                        [square(0.02, 0.01, 0.01)]]}},
    ]
    result = farmland_by_municipality(municipalities, farmland, north=0.02, west=0.0)
    _, col0, mask = result["A"]
    assert mask.sum() == 4 and col0 == 0
    _, col0, mask = result["B"]
    assert mask.sum() == 2  # only the third column; A's cells are not counted twice
    assert all(col0 + col == 2 for col in np.nonzero(mask)[1])


def test_missing_mask_gives_503_naming_the_command(monkeypatch, tmp_path):
    monkeypatch.setattr(cropland, "OUTPUT_PATH", tmp_path / "cropland_mask.geojson")
    response = client.get("/api/cropland")
    assert response.status_code == 503 and "app.layer2.cropland" in response.json()["detail"]


def test_real_mask_has_real_codes_and_fits_the_budget():
    if not cropland.OUTPUT_PATH.exists():
        pytest.skip("cropland mask is missing: run python -m app.layer2.cropland")
    response = client.get("/api/cropland")
    assert response.status_code == 200 and response.headers["content-encoding"] == "gzip"
    codes = [feature["properties"]["adm3_psgc"] for feature in response.json()["features"]]
    municipal = {feature["properties"]["adm3_psgc"]
                 for feature in municipal_map.load_municipal_shapes()["features"]}
    assert len(codes) == len(set(codes)) and set(codes) <= municipal
    assert len(gzip.compress(response.content)) <= 150 * 1024  # budget, specs/cropland-mask.md section 4
