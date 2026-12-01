# Tasks: cropland mask

Plan: `specs/cropland-mask.md`. One commit per task. Run the checks in CLAUDE.md after each task. Approved 2026-12-01 with the proposed defaults.

- [x] 1. Specs: record the decisions (source, D1 to D6) in `specs/layer2-impact.md` sections 10 and 11, `specs/requirements.md` (dataset table row for WorldCover, map upgrade line), and the new command in `CLAUDE.md` Checks.
- [x] 2. Back end preprocessing: `backend/app/layer2/cropland.py` (download missing tiles, read the 80 m copy with Pillow, cell share, threshold, cell to municipality by centre, join rows into rectangles, write `data/processed/cropland_mask.geojson`, print summary). Unit tests on hand-made arrays. Run it and record the real counts and size in the plan; pick the cell size (D2) if over budget.
- [x] 3. Back end route: `GET /api/cropland` (serves the saved file as it is, 503 naming the command when missing). Tests: 503, every code is a real municipality, size under budget.
- [x] 4. Front end: `getCropland()` (once per page load), `CroplandLayer.tsx` (non-interactive, no stroke, mounted after the municipal shapes; outline re-added on top), `filled` prop on `MunicipalLayer` (faint fill once the mask is drawn, full fill while loading or on failure), credit on the cropland layer, note. Type check, lint, build.
- [x] 5. Browser check at desktop and phone width: all four views, a hindcast and a historical-average year, tooltips still work, the mask does not download again on a year change, a province with much farmland (Nueva Ecija) and one with little (NCR). Record the result in `specs/frontend.md`.
