# Honest Hindcast for Layers 2 and 3

**Status:** built 2026-11-28. Measured: train 29 s in total, 24 hindcast files of 8.4 MB, simulation 1.1 to 1.4 s. Results: `notebooks/layer2_hindcast_accuracy.md`. Tasks are in `specs/tasks-honest-hindcast.md`.

## 1. Why

Only Layer 1 is a true hindcast today. The Layer 2 rain and yield models are refitted on all years, so a past year (for example 2015) uses data the model could not have had then, and looks better than a real forecast would. Goal: a past year Y uses Layer 2 models trained only on data up to Y-1. The live forecast keeps using all data.

## 2. What uses year Y or later today (from the code)

| Part | Where | Uses Y or later? |
| --- | --- | --- |
| Rain model (XGBoost, `layer2_rain.joblib`) | `layer2/train.py` `main()` refits on all rows 1981-2026 | **Yes**, fixed by this plan |
| Yield model (departure line, `layer2_yield.joblib`) | same, refits on all rows 1997-2026 | **Yes**, fixed by this plan (only 4 coefficients, so the effect is probably small) |
| Metadata `layer2_models.json` | same | Describes the all-years fit; gains the hindcast years |
| Normal yield (10-year trend line) | `features.normal_yield`, `rolling(10).shift(1)` | **Already clean**: year Y uses Y-10 to Y-1 |
| Observed rain for "last quarter" | `impact.province_impact` cuts at the anchor | Already clean |
| ONI input | `layer1_for_year` cuts at March of Y and uses the Layer 1 hindcast models | Already clean |
| Map `normal` view year | `latest_neutral_year` on the cut table | Already clean |
| Map past-event views | observed rain, labelled "observed" | Not a prediction, no change |
| Irrigated share (Layer 3) | `irrigated_share(up_to_year=Y-1)` | Already clean |
| Crop gap table `CROP_GAPS` | hand-typed in `simulation/simulate.py`, from El Niño quarters 1997-2026 | **Yes**, kept fixed (decided), labelled |
| Irrigation gain +3.6 | from 1998 Q1 and 2016 Q1 | **Yes**, kept fixed (decided; the user can change it), labelled |
| Model choice (XGBoost for rain, departure line for yield), the lag choice, and the dryness decision | chosen on validation 2009-2016 | Yes for Y up to 2016. Same accepted limit as Layer 1. Stated. |
| Model settings | fixed by hand, not tuned (`models.py`: "Fixed settings, no tuning") | No data was used to pick them |
| CHIRPS normals (`rfh_avg`, 1989-2018) | the rain % target | Yes, a known limit we cannot change. Stated. |

**Layer 3 is only partly a hindcast (decided 2026-11-28).** Its Layer 2 input becomes a true hindcast, but the crop gaps and the irrigation gain come from all years (1997-2026). Layer 3 must never be described as a full hindcast, in the specs or on the page.

## 3. Approach: expanding window, pre-built (decided)

For each hindcast year Y from 2002 to 2025, refit the already-chosen rain model on rain rows with year up to Y-1, and the chosen yield model on yield rows with year up to Y-1. Same model types and fixed settings. No new model choice per year. This mirrors Layer 1's `fit_hindcast_models`.

Rejected: fixed cut-offs (for example one model per 5 years). A request only loads a model and never trains, so fewer models saves no request time. A 5-year cut-off would still leak, or throw away, up to 4 years.

**Request time:** a hindcast request loads one year's file instead of the all-years file. It is the same size, so the simulation should stay at about 1.4 to 1.7 s. This is measured before the task is called done.

## 4. Where the models live

- Built by `python -m app.layer2.train`, after the existing steps. Never on demand, never at request time.
- One file per year: `backend/app/saved_models/layer2_hindcast/<year>.joblib` (gitignored), holding the rain bundle, the yield bundle, `trained_up_to` (Y-1) and the training years of each model. One file per year so a request loads only the year it needs.
- Size: estimated about 9 MB (24 x 0.36 MB); measured 8.4 MB.
- Train time: measured 29 s for the whole `python -m app.layer2.train` run, including the 24 extra fits. `CLAUDE.md` updated.
- A helper `load_layer2_models(hindcast_year)` in `layer2/train.py` returns the rain and yield bundles. It replaces the `joblib.load` calls in `impact.load_impact`, `map_output.load_map_views` and `simulate.simulate`. A missing year file raises `FileNotFoundError`, which the routes already turn into the 503 naming the train command.

## 5. Live forecast and later years

- No year, or a year in forecast mode, uses the current all-years `layer2_rain.joblib` and `layer2_yield.joblib`. Unchanged.
- Mode comes from `forecast_mode` (`api/forecast.py`). Newest ONI is September 2026, so: 2025 and earlier are hindcast; 2026 and 2027 (up to March 2027, six months after September 2026) are forecast and use the live models trained on all years; 2028 and later are climatology and get the existing 422. When new ONI months arrive, the boundaries move with them.

## 6. Page

- `/api/impact` and `/api/simulate` gain a `training` field in hindcast mode (null otherwise), for example `{"trained_up_to": 2014, "rain_years": "1981 to 2014", "yield_years": "1997 to 2014", "yield_training_years": 18}`. The back end owns these facts.
- `HindcastNote` (`frontend/src/pages/ImpactPage.tsx`, reused by `SimulationPage.tsx`) drops the old "trained on all years ... looks better than a real forecast" text. It stays short (decided 2026-11-28):
  - One main line: the rain and yield models for this year were trained only on data up to Y-1 (the rain years, the yield years, and the number of yield training years).
  - A collapsible "More details" part: the model types were chosen using 2009-2016 data, so hindcasts up to 2016 are not perfectly clean.
  - Simulation only, visible without opening anything: Layer 3 is only partly a hindcast, because the crop gaps and the +3.6 irrigation gain come from all years (1997-2026).
- The map's prediction view uses the same per-year rain model. `/api/map` has no mode field, so the map keeps its existing hindcast label and the Impact note covers it.

## 7. Edge cases

- **First year 2002 (decided 2026-11-28):** yield rows start in 1997 (the normal needs 10 earlier years), so 2002 gives 5 training years (1997-2001, including the 1997-98 El Niño). `FIRST_CROP_IMPACT_YEAR` in `api/forecast.py` moves from 1997 to 2002, with the 422 message "No honest crop hindcast before 2002". Layer 1 keeps its 1960 limit. Front-end year checks that mention 1997 are updated.
- **Last hindcast year:** 2025.
- **El Niño 2015-16 replay (decided 2026-11-28):** kept as it is, with the all-years yield model and no rain model. Its note gains: the yield model was trained on all years, including 2015-16, so the replay numbers are in-sample. The demo table in `specs/layer3-simulation.md` section 11 stays unchanged.
- **Date split (train 1987-2008, validate 2009-2016, test 2017-2026):** unchanged. It is still how the model types were chosen and scored, and the test scores in `specs/layer2-impact.md` section 7 stay. The hindcast models are refits of the chosen type at each cut-off, exactly like Layer 1.

## 8. Check: before-and-after table

New script `python -m app.layer2.hindcast_accuracy` writes `notebooks/layer2_hindcast_accuracy.md` (same style as `notebooks/hindcast_accuracy.md`, "do not edit by hand"). Every hindcast year 2002-2025 gets a row, with old and new errors. 2010, 2015, 2019 and 2023 are also shown first.

- Both use the same Layer 1 hindcast ONI, so only the Layer 2 models differ. Old = all-years models, new = the year's own models.
- Rain: MAE and RMSE of predicted rain % against observed, over all provinces and the year's two forecast quarters (Q2 and Q3).
- Yield: MAE and RMSE of predicted yield change against actual, over province and crop cells with data, fed the predicted rain (the app's chain).
- Layer 3 is not scored separately. Its "without" result is the Layer 2 yield change plus the fixed gaps, so its change equals the yield change.
- New errors are expected to be higher, but maybe not in every year (the yield line has only 4 coefficients). The report states what it finds.
- Result (2026-11-28): mean rain MAE over the years went from 17.29 to 19.36 (new higher in 19 of 24 years). Mean yield MAE went from 12.44 to 12.55 (new higher in 20 of 24 years, mostly by less than 0.2). The yield line has only 4 coefficients, so fitting it on fewer years changes it little.

## 9. Risks and limits

- Request time and train time were measured (section 4 and the status line): the simulation takes 1.1 to 1.4 s, no slower than before.
- Early years (2002-2004) have only 5 to 7 yield training years, so their yield numbers are thin.
- The crop gaps and the +3.6 irrigation gain still use later data (decided, labelled).
- The model types were chosen on 2009-2016, and the CHIRPS normals are 1989-2018.
- PSA may publish the yield for Y-1 only after March of Y, so training on yield rows up to Y-1 is slightly generous for yield.
