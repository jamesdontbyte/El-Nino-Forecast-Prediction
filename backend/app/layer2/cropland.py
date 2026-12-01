"""Farmland mask for the municipal dryness map from ESA WorldCover 2021 (specs/cropland-mask.md).

Run from backend/:  python -m app.layer2.cropland   (downloads about 313 MB of tiles the first time)
Output: data/processed/cropland_mask.geojson, one Feature per municipality with farmland:
a MultiPolygon of 0.01 degree rectangles, property adm3_psgc only.

A cell is farmland if cropland (class 40) is at least THRESHOLD of its land pixels. Sea (0) and
permanent water (80) are not land. Each farmland cell goes to the municipality holding its centre.
Visual only: no rain or yield number uses this mask.
"""

import gzip
import json
import os
import time
import urllib.request

import numpy as np
from PIL import Image

from app.layer2.grid_rain import pixels_inside
from app.layer2.municipal_rain import OUTPUT_PATH as MUNICIPAL_RAIN_PATH
from app.layer2.municipal_rain import load_municipalities

CELL_DEGREES = 0.01  # about 1.1 km (decision D2)
THRESHOLD = 0.25  # share of a cell's land that must be cropland (decision D3)

TILES = ["N03E117", "N03E120", "N03E123", "N06E114", "N06E117", "N06E120", "N06E123", "N06E126",
         "N09E114", "N09E117", "N09E120", "N09E123", "N09E126", "N12E117", "N12E120", "N12E123",
         "N15E117", "N15E120", "N18E120", "N21E120"]
TILE_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
TILE_DEGREES = 3
OVERVIEW_WIDTH = 4500  # the 80 m copy inside each file (specs/cropland-mask.md, section 2)
CROPLAND, NO_DATA, WATER = 40, 0, 80
TILE_DIR = MUNICIPAL_RAIN_PATH.parents[1] / "raw" / "worldcover"
OUTPUT_PATH = MUNICIPAL_RAIN_PATH.parent / "cropland_mask.geojson"
NUEVA_ECIJA = "0304900000"  # a major rice province, used as a sanity check

# The country grid of cells, from the tile list (tiles are named by their lower-left corner).
WEST = min(int(tile[4:]) for tile in TILES)
NORTH = max(int(tile[1:3]) for tile in TILES) + TILE_DEGREES
N_ROWS = round((NORTH - min(int(tile[1:3]) for tile in TILES)) / CELL_DEGREES)
N_COLS = round((max(int(tile[4:]) for tile in TILES) + TILE_DEGREES - WEST) / CELL_DEGREES)


def download_missing_tiles() -> None:
    TILE_DIR.mkdir(parents=True, exist_ok=True)
    for tile in TILES:
        path = TILE_DIR / f"{tile}.tif"
        if path.exists():
            continue
        url = TILE_URL.format(tile)
        part = path.with_name(path.name + ".part")
        print(f"Downloading {tile} ...")
        try:
            urllib.request.urlretrieve(url, part)
        except OSError as error:
            raise SystemExit(f"Download failed for tile {tile} ({url}): {error}") from error
        # Renamed only when complete, so a broken download is never taken for a finished tile.
        part.replace(path)


def georeference(tiepoint, overview_width: int) -> tuple[float, float, float]:
    """Left longitude, top latitude and pixel size (degrees) of an overview, from GeoTIFF tag 33922."""
    return tiepoint[3], tiepoint[4], TILE_DEGREES / overview_width


def read_tile(path) -> tuple[np.ndarray, float, float, float]:
    Image.MAX_IMAGE_PIXELS = None  # the full frame is 36,000 x 36,000; we never decode it
    with Image.open(path) as image:
        tiepoint, scale = image.tag_v2[33922], image.tag_v2[33550]
        assert abs(scale[0] * image.width - TILE_DEGREES) < 1e-9, f"{path.name} is not a 3 degree tile"
        for frame in range(image.n_frames):
            image.seek(frame)
            if image.width == OVERVIEW_WIDTH:
                return (np.asarray(image), *georeference(tiepoint, image.width))
    raise ValueError(f"No {OVERVIEW_WIDTH}-pixel overview in {path}")


def count_cells(classes: np.ndarray, cell_pixels: int) -> tuple[np.ndarray, np.ndarray]:
    """Cropland pixels and land pixels in each square block of cell_pixels x cell_pixels."""
    rows, cols = classes.shape[0] // cell_pixels, classes.shape[1] // cell_pixels
    assert rows * cell_pixels == classes.shape[0] and cols * cell_pixels == classes.shape[1]
    blocks = classes.reshape(rows, cell_pixels, cols, cell_pixels)
    land = ((blocks != NO_DATA) & (blocks != WATER)).sum(axis=(1, 3))
    cropland = (blocks == CROPLAND).sum(axis=(1, 3))
    return cropland, land


def is_farmland(cropland: np.ndarray, land: np.ndarray) -> np.ndarray:
    return (land > 0) & (cropland >= THRESHOLD * land)


def country_counts() -> tuple[np.ndarray, np.ndarray]:
    """Cropland and land pixel counts per cell over the whole country grid (row 0 is the north)."""
    cropland = np.zeros((N_ROWS, N_COLS), dtype=np.int32)
    land = np.zeros((N_ROWS, N_COLS), dtype=np.int32)
    for tile in TILES:
        classes, lon_left, lat_top, pixel_degrees = read_tile(TILE_DIR / f"{tile}.tif")
        cell_pixels = CELL_DEGREES / pixel_degrees
        assert abs(cell_pixels - round(cell_pixels)) < 1e-9 and OVERVIEW_WIDTH % round(cell_pixels) == 0
        tile_cropland, tile_land = count_cells(classes, round(cell_pixels))
        row, col = round((NORTH - lat_top) / CELL_DEGREES), round((lon_left - WEST) / CELL_DEGREES)
        cropland[row:row + tile_land.shape[0], col:col + tile_land.shape[1]] = tile_cropland
        land[row:row + tile_land.shape[0], col:col + tile_land.shape[1]] = tile_land
    return cropland, land


def cells_inside(geometry: dict, grid_shape, north=NORTH, west=WEST) -> tuple[int, int, np.ndarray]:
    """First row, first column and inside-mask of the cells in the shape's bounding box."""
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    points = np.concatenate([np.asarray(ring, dtype=float) for polygon in polygons for ring in polygon])
    (lon_min, lat_min), (lon_max, lat_max) = points.min(axis=0), points.max(axis=0)
    row0 = max(0, int((north - lat_max) / CELL_DEGREES))
    row1 = min(grid_shape[0], int((north - lat_min) / CELL_DEGREES) + 1)
    col0 = max(0, int((lon_min - west) / CELL_DEGREES))
    col1 = min(grid_shape[1], int((lon_max - west) / CELL_DEGREES) + 1)
    lats = north - (np.arange(row0, row1) + 0.5) * CELL_DEGREES
    lons = west + (np.arange(col0, col1) + 0.5) * CELL_DEGREES
    return row0, col0, pixels_inside(geometry, lats, lons)


def farmland_by_municipality(municipalities, farmland: np.ndarray, north=NORTH, west=WEST) -> dict:
    """adm3_psgc -> boolean grid window (row0, col0, mask) of the farmland cells whose centre it holds."""
    taken = np.zeros(farmland.shape, dtype=bool)
    result = {}
    for municipality in municipalities:
        row0, col0, inside = cells_inside(municipality["geometry"], farmland.shape, north, west)
        window = np.s_[row0:row0 + inside.shape[0], col0:col0 + inside.shape[1]]
        # The first municipality to hold a centre keeps it, so a border cell is never drawn twice.
        mine = inside & farmland[window] & ~taken[window]
        if mine.any():
            taken[window] |= mine
            result[municipality["adm3_psgc"]] = (row0, col0, mine)
    return result


def row_runs(mask: np.ndarray) -> list[tuple[int, int, int]]:
    """(row, first column, column after the last) for each unbroken run of True in a row."""
    runs = []
    for row, values in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.concatenate(([0], values.astype(np.int8), [0]))))
        runs += [(row, int(start), int(end)) for start, end in zip(edges[::2], edges[1::2])]
    return runs


def rectangles(row0: int, col0: int, mask: np.ndarray, north=NORTH, west=WEST) -> list:
    """MultiPolygon coordinates: one closed 5-point ring per run of cells (anticlockwise)."""
    polygons = []
    for row, start, end in row_runs(mask):
        top = round(north - (row0 + row) * CELL_DEGREES, 2)
        bottom = round(top - CELL_DEGREES, 2)
        left = round(west + (col0 + start) * CELL_DEGREES, 2)
        right = round(west + (col0 + end) * CELL_DEGREES, 2)
        polygons.append([[[left, bottom], [right, bottom], [right, top], [left, top], [left, bottom]]])
    return polygons


def main() -> None:
    started = time.perf_counter()
    download_missing_tiles()
    cropland, land = country_counts()
    farmland = is_farmland(cropland, land)
    municipalities = load_municipalities()
    by_municipality = farmland_by_municipality(municipalities, farmland)
    features = [{"type": "Feature", "properties": {"adm3_psgc": code},
                 "geometry": {"type": "MultiPolygon", "coordinates": rectangles(*window)}}
                for code, window in by_municipality.items()]
    text = json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"))
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = OUTPUT_PATH.with_name(OUTPUT_PATH.name + ".tmp")
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, OUTPUT_PATH)

    in_province = np.zeros(farmland.shape, dtype=bool)
    for municipality in municipalities:
        if municipality["map_psgc"] == NUEVA_ECIJA:
            row0, col0, inside = cells_inside(municipality["geometry"], farmland.shape)
            in_province[row0:row0 + inside.shape[0], col0:col0 + inside.shape[1]] |= inside
    share = cropland[in_province].sum() / max(land[in_province].sum(), 1) * 100

    n_rectangles = sum(len(feature["geometry"]["coordinates"]) for feature in features)
    print(f"Saved {OUTPUT_PATH}")
    print(f"Farmland cells: {sum(int(w[2].sum()) for w in by_municipality.values())} "
          f"(of {int(farmland.sum())} in the tiles; the rest are outside every municipality)")
    print(f"Rectangles: {n_rectangles}, features: {len(features)}, "
          f"municipalities with no farmland: {len(municipalities) - len(features)}")
    print(f"Size: {len(text.encode()) / 1024:.0f} KB raw, {len(gzip.compress(text.encode())) / 1024:.0f} KB gzipped")
    print(f"Nueva Ecija cropland share of land: {share:.1f}%"
          + ("  <- suspiciously low for a major rice province" if share < 30 else ""))
    print(f"Run time: {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()
