# Municipal colours in the forecast view (planned 2026-11-29, not built)

Status: option A built 2026-11-29 (option B skipped). Browser check passed, recorded in `specs/frontend.md` section 7.

## 1. Problem

On the dryness map, the three observed views (`normal`, `el_nino_2015_16`, `el_nino_2023_24`) colour each of the 1,642 municipalities by its own CHIRPS rain. The `prediction` view (live forecast, hindcast and historical average) colours each of the 88 province shapes as a whole. The user wants municipal colours in every view.

## 2. Cause (confirmed in the code)

- **`/api/map` has only province rain for the prediction view.** `map_views` (`backend/app/layer2/map_output.py`) builds the prediction view from `scenario["rain"]`, which has one row per CHIRPS province (`pcode`) and quarter. `_shapes` joins it to the 88 shapes through `rain_pcode`. Nothing in the scenario is per municipality: the rain model (`predicted_rain` in `scenario.py`) is trained and run per province, and the historical average is a mean of the province CSV.
- **`/api/municipal_map` only accepts the observed views.** `load_municipal_map` (`backend/app/layer2/municipal_map.py`) raises `BadMapRequest` (422) for any view not in `MUNICIPAL_VIEWS = ["normal", "el_nino_2015_16", "el_nino_2023_24"]`, with the message "The prediction view is per province: see /api/map". `municipal_rows` only reads observed rain from `municipal_rain_quarterly.csv`.
- **The front end follows this.** `DrynessMap.tsx` sets `isMunicipal = view !== 'prediction'` and draws the province fill layer for the prediction view.
- **This was a decision, not a bug.** `specs/layer2-impact.md`, section 10, item 2 (decided 2026-11-26): the prediction view stays per province. It also rejected option (c), "scaling the province prediction by each municipality's past El Niño ratio", as a rule and noisy. The proposed fix below is close to (c). The user is now changing this decision, so section 10 must be updated.

## 3. Is the proposed fix sound?

Proposed: for each municipality and calendar quarter, take its usual ratio of (municipal % of normal) to (province % of normal) from past CHIRPS data, and multiply the scenario's province `rain_pct`, `rain_low` and `rain_high` by it.

**The arithmetic is valid, but it adds almost nothing.** Both numbers are already "% of their own normal" (1989-2018). Over the normal years each one averages about 100% by construction, so the usual ratio is close to 1 for every municipality. What differs between a municipality and its province in a given quarter is mostly year-to-year noise, not a steady pattern.

Measured on the real data (script in the scratchpad, not committed): ratios from 1981-2014, tested on 2015-2026 observed quarters against each municipality's real CHIRPS rain (1,633 municipalities, about 300,000 rows):

| Method | Error (MAE, points) | Same colour band as the real municipal rain |
| --- | --- | --- |
| Province value, unchanged | 5.74 | 94.3% |
| Province x mean ratio (the proposal) | 5.97 | 94.2% |
| Province x median ratio | 5.98 | 94.2% |
| Linear fit per municipality and quarter | 5.86 | 94.2% |
| Dry province quarters only (80% or less), ratio from dry quarters | 4.45 | 88.6% (unchanged province: 89.5%) |

- The ratios are between 0.978 and 1.024 for 90% of municipality-quarters. The linear-fit slopes are between 0.91 and 1.11.
- In 2016 Q1 (El Niño), 187 municipalities really had a different colour from their province. The ratio method gives 23, and not mostly the same ones.
- So no method tested beats "use the province value as it is". The ratio method shifts values by about 2%. That only flips colours for municipalities sitting right at a band edge (40% or 80%), which looks like local detail but is not.

**Conclusion:** the proposal is not harmful, but it is not sound as "more detail". It would make the map look more precise than the forecast is.

### Options

- **A (recommended): province prediction drawn per municipality.** Every municipality takes its own province's prediction `rain_pct` and colour, unchanged. The map uses the municipal shapes in every view, so the views look the same and the tooltip names the municipality. Labelled "Prediction (province value)". Honest, no leak, matches the province map exactly. Downside: no new detail inside a province, because the forecast has none.
- **B (the proposal): A plus the ratio, applied to `rain_pct`, `rain_low` and `rain_high`.** One extra task on top of A (task 5). Gives about 2% shifts. The test above used the observed province value, which is the ratio's best case; on a forecast it is unlikely to do better. If chosen, the ratio must use only years before the hindcast year in a hindcast, or it leaks (see section 5). Rejected before on 2026-11-26 as option (c).
- **C (rejected again): retrain the rain model on municipal rows.** Section 10 rejected it as option (b). The test above suggests it would also mostly relearn the province, and it reopens the model comparison.
- **D: leave it as it is.** Province colours in the prediction view, already labelled "Province prediction".

The rest of this plan is option A. Option B differences are marked "B:".

## 4. Design (option A)

Reviewed by two sub-agents (back end, front end) on 2026-11-29; their fixes are folded in below.

### Back end

- `municipal_map.py`:
  - `MUNICIPAL_VIEWS` gains `prediction`. The 422 message for the prediction view goes away; an unknown view still gives 422. Module docstring updated.
  - For the prediction view, each municipality takes `rain_pct` and `colour` from its province shape in the prediction view that `load_map_views(year)` already builds (keyed by `map_psgc`). So the colour equals the province map's by construction, with no copied rounding. `load_map_views` is already called there, so no extra work and no second scenario build.
  - No `rain_low` / `rain_high` in option A. The province map does not show the range either, and the request was for colours. (Option B adds them, because the proposal scales them.)
  - B: multiply by the municipality's ratio before rounding (task 5). That needs the scenario's unrounded rain, so B builds `climate_scenario(year)` once and calls `map_views` itself, and turns the NaN range of `historical_average` into null.
- `api/layer2.py`: docstring only (`view` now also accepts `prediction`).
- `/api/map` and `/api/impact` are unchanged.

### Front end

- `types.ts`: `MunicipalViewName` is removed and `MapViewName` used instead (`MunicipalMap.view`, the cast in `DrynessMap.tsx`, and `api.ts` where `getMunicipalMap` names the type).
- `api.ts`: `getMunicipalShapes()` keeps its promise in a module variable, so the 620 KB of shapes download once per page load. Without this they would download again on every year change, because `ImpactPage` remounts `DrynessMap` with `key={year}`.
- `DrynessMap.tsx`:
  - Every view is municipal, so `isMunicipal` and its branches go (the shapes effect, the municipal map fetch, the province fill layer, the loading and error messages, the note). The province fill layer and its helpers (`styleFor`, `addTooltip`, the colour lookup) are deleted.
  - Province outlines are drawn as soon as `/api/shapes` is loaded, not only after the municipal shapes arrive, so the map is not empty while they load.
  - View list label: "Province prediction" becomes "Prediction (province value)". Neutral, because in `historical_average` it is an average, not a forecast.
  - The note under the map switches on `view === 'prediction'`. Prediction view: "Each municipality shows its province's predicted rainfall. The prediction is per province, so all municipalities in a province share a colour." Then the existing sentence for the mode, reworded so it no longer says "each province is coloured": historical average "It is the average of past El Niño quarters, not a forecast."; otherwise "The colours show only the central (most likely) forecast, not its uncertainty."
  - Zoom and legend: unchanged.
- `MunicipalLayer.tsx`: the tooltip is bound once and reads rows through a ref. It also gets the view through a ref, so in the prediction view it says "Province prediction: X%" (or "No rainfall data" when null) instead of the municipality's own observed rain.
- Side effect: the map opens on the prediction view, so the municipal shapes now load when the page opens (about 1-2 s the first time), with the existing loading message and the province outlines visible.

## 5. Edge cases

- **Grey shapes:** the 9 municipalities with no CHIRPS province (8 in the Special Geographic Area, `1999900000`, and City of Isabela, `0990100000`) are grey with null rain in the prediction view, as their province shapes are grey today. In the observed views they keep their own CHIRPS colour, as now.
- **Kalayaan** (no observed CHIRPS value) gets Palawan's prediction in option A. B: no ratio exists, so it is grey.
- **Merged provinces** (NCR 4 shapes, Maguindanao 2, Davao del Sur 2): each shape already has its CHIRPS unit's colour in `/api/map`, so the municipalities follow.
- **Missing municipal data file:** the same 503 as now, naming `python -m app.layer2.municipal_rain`. The prediction view needs the file too, for the list of municipalities.
- **All modes and years:** `forecast` (no year, 2026, 2027), `hindcast` (2002 to 2025) and `historical_average` (1960 to 2001, 2028 to 2100) all go through `load_map_views`, so one code path covers them. Quarter labels follow the scenario as now; another year's label gives 422.
- **Missing hindcast model file:** the same 503 as now.
- **B only, leak:** in a hindcast, ratios must come only from years before the hindcast year. The municipal normal is 1989-2018 either way, which is the known leak already listed in the limitations.

## 6. Tests (`backend/tests/test_api_municipal.py`)

- Replace `test_prediction_view_is_rejected_with_a_pointer_to_the_province_map` with a test that an unknown view (for example `"rainfall"`) still gives 422.
- `test_municipal_shapes_and_map_match` loops over `MUNICIPAL_VIEWS` and expects only Kalayaan without a value. It must loop over the three observed views only, or it fails once `prediction` is added.
- Unit test of the prediction rows on a tiny hand-made table: a municipality gets its province shape's value and colour; a municipality whose province shape is grey gets null and grey.
- With the real files: the prediction view returns 1,642 unique municipalities, and each one's `rain_pct` and colour equal its province shape's in `/api/map`'s prediction view for the same quarter. Run for no year, 2015 (hindcast) and 2040 (historical average). Exactly the 9 municipalities above are grey.
- The other existing tests stay and must pass.
- B: a ratio test on a hand-made table, a NaN range becoming null, and a hindcast test that ratios use only earlier years.

## 7. Files to change

- `backend/app/layer2/municipal_map.py`
- `backend/app/api/layer2.py` (docstring)
- `backend/tests/test_api_municipal.py`
- `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/components/DrynessMap.tsx`, `frontend/src/components/MunicipalLayer.tsx`
- Specs: `specs/layer2-impact.md` (section 10 item 2; section 11 "the prediction view stays per province" and "the map tooltip says the colour is municipal rainfall"), `specs/frontend.md` (section 7), `specs/requirements.md` (the map upgrade line and the decisions list)
- B only: `backend/app/layer2/municipal_rain.py` or a new step that saves the ratio table to `data/processed/`

## 8. Limitations to state

- The forecast view has no detail inside a province: the rain model is per province. A municipality's colour in this view is its province's forecast, not a municipal forecast.
- B: the ratio shifts values by about 2% and was not better than the plain province value on 2015-2026 data.
