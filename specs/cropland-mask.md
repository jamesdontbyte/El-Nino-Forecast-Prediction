# Cropland mask on the dryness map (planned 2026-12-01, not built)

Status: built and browser-checked 2026-12-01 (approved with the proposed defaults for D1 to D6 and the user's note wording; `specs/tasks-cropland-mask.md`). Reviewed by two sub-agents (back end, front end) on 2026-12-01; their fixes are folded in. This is step 3 of the map upgrade (`specs/layer2-impact.md`, section 11) and closes section 10, item 4 (cropland source).

## 1. Goal

On the municipal dryness map, colour only farmland. Each municipality's colour (rain % of normal, or its province's prediction) is drawn only on its cropland. The rest of the municipality keeps its outline and tooltip but no colour fill.

- Visual only. No number changes: `municipal_rain_quarterly.csv`, `/api/map`, `/api/municipal_map`, `/api/impact` and Layer 3 stay exactly as they are. Rain is still averaged over the whole municipality.
- Preprocessed once in Python. The browser gets small vector shapes from the back end, never a raster.
- A note under the map says the mask is approximate (wording in section 3).

## 2. Data source (decided by the user): ESA WorldCover 2021 v200

Checked from our environment on 2026-12-01:

- **Download works.** Public AWS bucket, no login: `https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_<tile>_Map.tif`. HEAD and full GET both returned 200. The tile list is `.../v200/2021/esa_worldcover_grid.geojson` (544 KB).
- **Tiles:** 3 x 3 degree tiles, named by their lower-left corner. 20 tiles touch a Philippine municipality (checked against the 1,642 municipal shapes): N03E117, N03E120, N03E123, N06E114, N06E117, N06E120, N06E123, N06E126, N09E114, N09E117, N09E120, N09E123, N09E126, N12E117, N12E120, N12E123, N15E117, N15E120, N18E120, N21E120. **About 313 MB in total** (largest: N06E123 57 MB, N15E120 56 MB; smallest about 2.4 MB).
- **Format:** Cloud Optimized GeoTIFF, 36,000 x 36,000 pixels (10 m), deflate compression, WGS 84. The position comes from the file's GeoTIFF tags (top-left corner and pixel size), so it is read from the file, not assumed.
- **No new library needed.** Pillow (already installed with matplotlib) opens the tiles. Each file also holds 6 smaller copies (overviews) at 20, 40, 80, 160, 320 and 640 m.
- **The 80 m copy is accurate enough.** Tested on tile N12E123 (Bicol and Samar). Cropland share of land per 0.05° block, against the full 10 m map: mean difference 0.27 points, 95th percentile 1.0, worst 2.75 points. Whole tile: 6.45% against 6.52%. Reading time 0.1 s against 5.5 s (and 20 MB of memory instead of 1.3 GB). So the script reads the 80 m copy.
- **Classes:** 40 = cropland (used). 0 = no data (sea), 80 = permanent water; both are left out of "land".
- **Licence:** CC BY 4.0. The map must credit it: "ESA WorldCover 2021 (contains modified Copernicus Sentinel data)".

Known limits of the source (to state on the page and in the presentation):

- WorldCover "cropland" means annual crops. Tree crops such as coconut and banana are mapped as tree cover, and some flooded rice fields may be mapped as wetland. Our crops (palay and corn) are annual crops, so they are the right class, but some rice areas may be missed.
- It is a 2021 snapshot. Farmland that changed since then is not shown.

## 3. Design

### Preprocessing (one-off script, like `municipal_rain`)

New module `backend/app/layer2/cropland.py`, run with `python -m app.layer2.cropland` from `backend/`:

1. Download any missing tile from the list in section 2 into `data/raw/worldcover/` (stdlib `urllib`, about 313 MB once; skipped if the file is already there). Each download is written to a `.part` file and renamed only when complete, so a broken download is never mistaken for a finished tile. See open decision D1.
2. For each tile, read the 80 m copy with Pillow and count cropland pixels and land pixels in square cells (cell size: decision D2, proposed 0.01°, about 1.1 km).
   - The georeference tags are read from the full-size frame (frame 0). Their pixel size is the 10 m one, so the 80 m pixel size is worked out as 3° / the overview width. The overview is picked by its width (4,500), not by its position in the file.
   - Cells are anchored to the tile corner. 0.01° is exactly 15 pixels at 80 m (0.02° is 30), so a tile is a whole number of cells and no cell crosses a tile edge. The script asserts this. Counting is a numpy reshape-and-sum.
3. A cell is farmland if cropland is at least a set share of its land (threshold: decision D3, proposed 25%).
4. Each farmland cell goes to the municipality that holds its centre, using `pixels_inside` from `grid_rain.py` (the same rule as CHIRPS squares in `municipal_rain`; it already handles holes and MultiPolygons). For speed, only the cell centres inside each municipality's bounding box are tested (all of them, because `pixels_inside` takes a grid, not a list of points; non-farmland cells are then dropped, so the output is the same). A cell goes to the first municipality that contains it, so a centre exactly on a border is never counted twice. Cells whose centre is in no municipality are dropped.
5. Neighbouring farmland cells in the same row and the same municipality are joined into one rectangle. Each municipality becomes one GeoJSON feature: a MultiPolygon of its rectangles, property `adm3_psgc` only. Coordinates have 2 decimals (enough for a 0.01° grid).
6. Write `data/processed/cropland_mask.geojson` (gitignored and not committed, decided by the user 2026-12-01, so anyone running the app runs this script first; the raw tiles are gitignored too, under `data/`) and print a summary: farmland cells, rectangles, municipalities with no farmland, file size raw and gzipped.

Cells are squares, so farmland edges look blocky at close zoom and can spill up to half a cell (about 0.5 km) past a coast or municipal border. That is the "approximate" in the map note. Smoothing or clipping would need a new library (shapely), so it is left out.

### Back end route

- `GET /api/cropland`: returns the saved file as it is (`FileResponse`), so FastAPI does not convert thousands of rectangles to JSON on every request, and a re-run of the script shows without a server restart. The existing gzip middleware compresses it. The file path is read at call time, so a test can point it elsewhere.
- Missing file: 503 naming `python -m app.layer2.cropland`, with its own branch like the one in `get_municipal_map` (the shared `missing_file` text is too generic).
- It does not depend on quarter, view or year, so it downloads once per page load.
- Built 2026-12-01 (`backend/app/api/layer2.py`). Measured: 134,587 bytes gzipped over the wire, about 0.4 s. Tests in `backend/tests/test_cropland.py`: 503 naming the command, and with the real file: gzip on, every code is one of the 1,642 municipal codes (no duplicates), within the 150 KB budget.

### Front end

- `api.ts`: `getCropland()`, promise kept in a module variable (same as `getMunicipalShapes`), so a year change does not download it again.
- New `CroplandLayer.tsx` next to `MunicipalLayer.tsx`: draws the mask, each feature filled with its municipality's colour from the `/api/municipal_map` rows already fetched (looked up by `adm3_psgc`). Restyled in place with `setStyle` when the rows change, like `MunicipalLayer`. `interactive={false}`, so mouse hover reaches the municipal tooltip underneath (on the canvas renderer Leaflet skips non-interactive layers). `stroke: false`, so the rectangles do not draw a grid of borders.
- **Draw order:** with `preferCanvas` all layers share one canvas and are drawn in the order they are added. So `CroplandLayer` is mounted only after the municipal shapes have loaded, and the cropland state is added to the province outline's `key`, so the outline is re-added last and stays on top. No custom pane (a separate canvas on top would catch the mouse events).
- `MunicipalLayer.tsx`: a `filled` prop, applied with `setStyle`. Full fill (as today) while the mask loads or if it fails; faint fill (decision D4) once the mask is drawn. The fill uses `fillOpacity`, not `fill: false`, so the tooltip keeps working on the whole municipality. Outlines and tooltips stay.
- `DrynessMap.tsx`: add the layer and the note (wording by the user, 2026-12-01): "Coloured areas show annual cropland (ESA WorldCover 2021). Grey does not always mean no farming: coconut, banana and some flooded rice fields are mapped as other land and appear grey." The WorldCover credit is passed as `attribution` on the cropland layer, so it shows only when the mask is drawn.
- Legend, zoom, views and tooltips: unchanged.

## 4. Payload

Budget: at most 150 KB gzipped for `/api/cropland` (the municipal shapes are 619 KB, the municipal map 11 KB).

Measured 2026-12-01 (0.01° cells, 25% threshold): 35,714 farmland cells inside a municipality (40,032 in the tiles; the rest have their centre outside every municipality and are dropped), joined into 11,893 rectangles in 1,232 features; 410 municipalities have no farmland. File size 1,023 KB raw, 131 KB gzipped, so within budget and D2 stays at 0.01°. Run time 396 s the first time (almost all of it the 313 MB download), 4 s once the tiles are on disk. Sanity check: Nueva Ecija's municipalities together are 44.8% cropland by land area.

## 5. Edge cases

- **Municipalities with no farmland** (most of NCR, small islands, cities): no coloured area, only the outline and tooltip. The tooltip still gives the rain %.
- **Grey municipalities** (Kalayaan; the 9 with no prediction): their farmland is grey, as their fill is today.
- **Cells on a border:** belong to one municipality only (by centre), so no cell is drawn twice.
- **Missing tiles or a failed download:** the script stops with the tile name and URL. It never writes a partial mask.
- **Missing mask file at run time:** the route gives 503; the front end keeps the full municipal fill (as today) and shows a short message, so the map still works. The cached request is dropped on failure, like `getMunicipalShapes`, so the next call tries again.
- **Country view:** at the opening zoom (5) one screen pixel is about 4.9 km, so a 1.1 km cell is a fraction of a pixel. With no fill outside farmland the country view would look almost empty. This is why the faint fill (D4) is proposed.

## 6. Tests

- Unit tests on a tiny hand-made array: share and threshold per cell, sea and water left out of land, the row-joining into rectangles, cell-to-municipality by centre (two square municipalities).
- Tile georeference: a pure function that takes the tag values and the overview width (no GeoTIFF test file). With N12E123's values (corner 123.0, 15.0; width 4,500) it gives an 80 m pixel size of 3 / 4,500 degrees.
- Route: 503 with the command name when the file is missing.
- Real file (skipped when missing, like the other real-data tests): every `adm3_psgc` in the mask is one of the 1,642 municipal codes; the gzipped size is under the budget.
- Existing tests stay unchanged and must pass (this is the proof that no number changed).

## 7. Files to change

- New: `backend/app/layer2/cropland.py`, `backend/tests/test_cropland.py`, `frontend/src/components/CroplandLayer.tsx`
- `backend/app/api/layer2.py` (route and docstring)
- `frontend/src/api.ts`, `frontend/src/types.ts` (if a type is needed), `frontend/src/components/MunicipalLayer.tsx`, `frontend/src/components/DrynessMap.tsx`
- Specs: `specs/layer2-impact.md` (section 10 item 4, section 11 step 3), `specs/requirements.md` (dataset table, map upgrade line, decisions), `specs/frontend.md` (map section), `CLAUDE.md` (the new preprocessing command in Checks)

## 8. Decisions (all decided 2026-12-01: the user chose the proposed option for each)

- **D1. Download:** (a, proposed) the script downloads missing tiles itself, or (b) the user downloads the 20 files by hand.
- **D2. Cell size:** 0.01° (about 1.1 km, proposed) or 0.02° (about 2.2 km, smaller payload, blockier). Final choice after the script measures the size.
- **D3. Farmland threshold:** a cell is farmland if at least 25% (proposed) of its land is cropland. Higher shows less farmland.
- **D4. Non-farmland fill:** a faint fill of the municipality's colour, about 20% opacity (proposed, see "Country view" in section 5), or none (outline only, farmland stands out more but the country view and cities look empty).
- **D5. On/off switch:** none (proposed; the mask is always on, with the full municipal fill only while it loads or if it fails) or a "Farmland only" switch on the map.
- **D6. Name of the step:** the mask counts all annual cropland, not only palay or corn. The note could say "farmland" (proposed) or "cropland".
