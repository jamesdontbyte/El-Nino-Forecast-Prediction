# Tasks: municipal colours in the prediction view

Plan: `specs/municipal-forecast-map.md`. One commit per task. Run the checks in CLAUDE.md after each task.

Option A (recommended):

- [x] 1. Specs: record the new decision (prediction view drawn per municipality with the province value) in `specs/layer2-impact.md` sections 10 and 11 (including the tooltip sentence), `specs/frontend.md` section 7 and `specs/requirements.md`.
- [x] 2. Back end: `/api/municipal_map` accepts `view=prediction`; each municipality takes its province shape's `rain_pct` and colour from `load_map_views`. Docstrings. Tests: unknown view 422 replaces the prediction 422 test; the existing match test loops over the observed views only; hand-made unit test; real-file test that every municipality matches its province shape for no year, 2015 and 2040, with exactly 9 grey.
- [x] 3. Front end: types (`MunicipalViewName` removed); `getMunicipalShapes` downloads once per page load; `DrynessMap.tsx` draws every view as municipal, deletes the province fill layer, shows province outlines while shapes load, new view label and note; `MunicipalLayer.tsx` tooltip says "Province prediction" in the prediction view. Type check, lint, build.
- [x] 4. Browser check at desktop and phone width: prediction view for no year, 2015 (hindcast) and 1990 (historical average); municipalities match their province colour; tooltips; the 9 grey shapes; a year change does not download the shapes again. Record the result in `specs/frontend.md`.

Option B only (if chosen, after task 2):

- [ ] 5. Ratio table per municipality and calendar quarter from past CHIRPS (only years before the hindcast year in a hindcast), applied to `rain_pct`, `rain_low`, `rain_high` before rounding; NaN range becomes null; Kalayaan grey; tests; the label says "estimate from the province forecast".
