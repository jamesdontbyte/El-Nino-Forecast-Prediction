# Honest Hindcast for Layers 2 and 3

**Status:** built 2026-11-28. Measured: train 29 s in total, 24 hindcast files of 8.4 MB, simulation 1.1 to 1.4 s. Results: `notebooks/layer2_hindcast_accuracy.md`. Tasks are in `specs/tasks-honest-hindcast.md`. Section 10 (baseline comparison) built 2026-11-28. Section 11 (yield diagnostic) built 2026-11-28. Sections 12 and 13 (second and third yield diagnostics) built 2026-11-28.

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

## 10. Baseline comparison (built 2026-11-28)

Why: the before-and-after table shows how much the honest hindcast costs, but not whether the models are useful at all. A model is only worth having if it beats a simple guess.

Added to the same script and report (`python -m app.layer2.hindcast_accuracy`, `notebooks/layer2_hindcast_accuracy.md`). The models are not changed. The existing before-and-after tables stay as they are.

**Baselines, for every hindcast year 2002-2025:**

| Part | Baseline | Prediction for province (and crop) p, year Y, quarter q |
| --- | --- | --- |
| Yield | No change | 0% (the same as the existing `YIELD_REFERENCE`) |
| Yield | Last year | the actual yield change of the same province, crop and quarter in Y-1 |
| Rain | Normal | 100% of normal (the existing `RAIN_REFERENCE`) |
| Rain | Last year | the observed rain % of the same province and quarter in Y-1 |

- **Which model:** the "new" (honest, per-year) models, fed through the app's chain as in section 8. Only these are compared with the baselines.
- **Same rows:** the model and both baselines are scored on exactly the same rows: the section 8 rows that also have a Y-1 value for the same cell. Rows without one are dropped for all three, so the baseline rows can be slightly fewer than the before-and-after rows. The report states the row count.
- **Fair to the baselines:** both "Last year" baselines only use Y-1 data for Q2 and Q3, which is known by March of Y (with the same PSA caveat as section 9).
- **Numbers:** MAE and RMSE per year for the model and both baselines.
- **"Beats":** a lower MAE. Per baseline, the report states in plain words: in how many of the 24 years the model beats it, and the mean MAE over the years for both, with the difference in points and in percent. If the model's mean MAE is not lower, the report says "does not beat" it.
- **If a model does not beat a baseline:** the report says so. Suggestions for what to improve are written here and in the reply after the results are seen (they need judgment, so the script does not write them). Nothing is fixed in this task.
- **Split by dryness (added 2026-11-28):** every comparison is reported for (a) all rows, (b) dry rows: the observed rain of that province and quarter is 80% of normal or less (`YELLOW_MAX`, the yellow and red bands), and (c) the other rows. The grouping uses observed rain, not predicted rain, so it shows how the model does when it was really dry. Each group shows its row count and a plain verdict per baseline. Dry rows get their own short verdict line, because that is where the model matters. A year with no dry rows is left out of the dry-group year count.
- **PSA line in the report:** the "Last year" yield baseline uses the Y-1 actual yield, which PSA may publish only after March of Y (the same limit as section 9).
- **Test:** a small hand-made table checks that the "Last year" baseline takes the same cell's Y-1 value and that rows without one are dropped.

**Risk:** during model choice the yield models other than the departure line lost to the "always 0%" reference (`specs/layer2-impact.md` section 6), and the departure line was built to stay close to 0. So the yield model may beat "No change" only by a small margin, or not in every year.

**Result (2026-11-28, `notebooks/layer2_hindcast_accuracy.md`):** mean MAE over years, new models.

| Part | Group | Rows | Model | Fixed baseline | Last year | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Yield | all | 18,326 | 12.48 | 12.34 (0%) | 13.35 | loses to 0% (6 of 24 years); beats last year (15 of 24) |
| Yield | dry | 3,222 | 12.61 | 12.39 (0%) | 12.98 | loses to 0% (9 of 22); beats last year (11 of 22) |
| Yield | other | 15,104 | 12.49 | 12.34 (0%) | 13.35 | loses to 0% (7 of 24); beats last year (16 of 24) |
| Rain | all | 3,888 | 19.36 | 19.95 (100%) | 27.14 | beats both (11 and 20 of 24) |
| Rain | dry | 718 | 29.02 | 29.56 (100%) | 38.20 | beats both (13 and 15 of 23) |
| Rain | other | 3,170 | 17.79 | 16.66 (100%) | 24.44 | loses to 100% (8 of 24); beats last year (20 of 24) |

**The yield model does not beat "No change (0%)"** in any group, including dry rows: it is about 1 to 2% worse. The rain model beats "Normal" only narrowly (3% overall), and loses to it in non-dry quarters.

**Suggestions (not done, for a later decision):**
- Check the yield model's rain coefficient: it is negative in the live and per-year fits (about -0.02 per rain % point), so more rain predicts a lower yield. That runs against the El Niño story and may come from the rain columns and ONI being correlated.
- Let only a rain shortfall count (for example a "rain below 80%" input), because dry damage is one-sided, and score it again on dry rows.
- Fit irrigated and rainfed palay separately, or add the crop type: one line for all crops may average out the effect.
- Score the yield model with observed rain too. If it still loses to 0%, the weak link is rain-to-yield, not the rain forecast.
- For rain, compare the model fed observed ONI with the model fed the Layer 1 forecast, to see how much of the loss in non-dry quarters comes from the ONI forecast.
- The dry-group means are noisy: some years have 1 to 5 dry rows (for example 2008, 2011 to 2013), and each year counts once.

## 11. Yield model diagnostic (built 2026-11-28)

Why: the yield model loses to "No change (0%)" in every group, including dry quarters (section 10). Goal: find out why with four simple experiments, report only. The production models, `models.py`, the saved files and the app are not changed. Output: `notebooks/yield_diagnostic.md` from `python -m app.layer2.yield_diagnostic`.

**Facts the plan depends on:**
- 1998 cannot be shown: the hindcast years are 2002-2025, and 1998 is only in the training rows. The El Niños in our event list (`find_events`) that touch 2002-2025: 2002-03, 2004-05, 2006-07, 2009-10, 2014-16, 2018-19, 2019-20, 2023-24.
- The hindcast rows are Q2 and Q3 only (March anchor), but most El Niño damage shows in Q4 and Q1 (2010 Q1, 2016 Q1, 2019 Q1, 2024 Q1). Decided (2026-11-28): report the same Q2-Q3 rows, plus an extra all-four-quarters table for the experiments that use observed rain.
- An "El Niño quarter" is decided by the existing rule `quarter_phase` (`layer2/map_output.py`: 2 of 3 months inside an event).

**Rows and window:**
- Honest expanding window: for year Y (2002-2025), every model is fitted only on yield rows up to Y-1.
- Main rows: exactly the yield rows of the section 10 baseline comparison (Q2-Q3, the app's hindcast ONI).
- Extra rows (all quarters): every yield row of Y (Q1-Q4) with observed rain and observed ONI, for experiments 1, 3 and 4 only. Labelled "observed inputs", not "hindcast", because no forecast covers Q4 and Q1 from a March anchor.
- Groups as in section 10: all rows, dry rows (observed rain 80% of normal or less), other rows.

**Experiments:**
1. **Observed rain:** the saved per-year yield model fed observed rain (this and last quarter) instead of predicted rain. ONI stays the hindcast ONI on the main rows. If it still loses to 0%, the weak link is rain to yield, not the rain forecast.
2. **By year and El Niño quarters:** per year, the national mean (all province and crop rows) of the actual yield change, the prediction with predicted rain, the prediction with observed rain, and 0%. Then the El Niño quarters among the scored rows. Fixed rules: the direction is right when the predicted and actual means have the same sign (judged only when the actual is at least 1 point away from 0); the size is roughly right when the prediction is between half and double the actual.
3. **Rain shortfall input:** a line without intercept on `shortfall = max(0, 80 - rain_pct)`, the same for last quarter, `oni` and `oni_prev`. The threshold is fixed at 80 (`YELLOW_MAX`), not searched. Fitted per year on rows up to Y-1 (observed rain, like the production training), scored with predicted rain (main rows) and observed rain (main and all-quarter rows).
4. **Palay split:** the current departure line fitted only on Irrigated Palay rows, and separately only on Rainfed Palay rows (per year, up to Y-1). Each is scored only on its own crop's rows, against the current pooled model on the same rows and 0%, with predicted and observed rain.

No tuning: fixed settings, as `DepartureLine` (LinearRegression without intercept). Nothing is chosen using any year's results. The experiment models live only in the diagnostic script.

**Comparison rule (decided 2026-11-28, stated in the report):** for every comparison, the report shows the years won (lower MAE that year), the mean difference (the mean over years of the yearly MAE difference, each year counted once) in points and percent, and the median yearly difference. The result is:
- a **tie** when the mean difference is under 0.3 points and the years won are between 10 and 14 of 24 (for a group with fewer years, the same share: 10/24 to 14/24 of its years);
- otherwise a **win** if the model's mean MAE is lower, and a **loss** if it is higher.

**Report:** one short verdict per experiment first (win, tie or loss against 0%, for all and dry rows), then the tables. If nothing beats 0%, it says so plainly.

**Tests:** the shortfall is 0 at or above 80 and grows below it; the palay split fits each crop only on its own rows up to Y-1.

**Risks:** Q2-Q3 may hold little El Niño signal (the all-quarter table tests this). Dry rows are few in some years. If an experiment wins, adopting it is a separate, user-approved change, with the model choice made on the validation years (2009-2016), not the test years.

**Result (built 2026-11-28, `notebooks/yield_diagnostic.md`):** no experiment beats 0% in any group. Best results are ties.

- **Experiment 1 (observed rain):** still loses to 0% on all rows (-0.09 points, better in 8 of 24 years), and only ties on dry rows (-0.29, 10 of 22). Observed rain barely helps compared with predicted rain (+0.06 points). So the weak link is rain to yield, not the rain forecast. The same holds on all four quarters with observed inputs (-0.12, 8 of 24).
- **Experiment 2 (by year):** the national actual yield change swings by year (+4 to +11 in 2002-2007, -10 in 2010), and the model's yearly means are much smaller and often of the wrong sign. In the El Niño quarters, the direction is right in 6 of 7 judged Q2-Q3 quarters with observed rain (4 of 7 with predicted rain), and in 11 of 18 on all quarters. The size is roughly right only in 2 of 7 and 4 of 18: the model predicts the right sign but far too small a drop (2010 Q1: -4.2 against -10.8). Several El Niño quarters had above-normal yields (2002 Q4, 2003 Q1, 2004 Q3-Q4), which no rain or ONI input can explain.
- **Experiment 3 (rain shortfall):** loses to 0% everywhere (-0.23 to -0.37 points) and is no better than the current model (ties or losses).
- **Experiment 4 (palay split):** Irrigated Palay with its own line beats the current pooled model on its rows in every group (+0.11 to +0.33 points, 15 to 20 years), but still only ties or loses to 0%. Rainfed Palay with its own line is worse than the pooled model and loses to 0% on dry rows (-0.56).

**What this means:** the inputs (rain and ONI for this and last quarter) explain almost none of the province-level yield change. The error (about 12 points) is mostly year-wide swings and province noise that these inputs do not carry. Next steps are the user's decision; nothing was changed.

## 12. Second yield diagnostic (built 2026-11-28)

Why: section 11 found that rain and ONI explain almost none of the province yield change, and that the national yearly mean swings a lot. Three report-only checks test where the remaining skill and the error come from. The production models, `features.normal_yield`, the saved files and the app are not changed. Output: `notebooks/yield_checks.md` from `python -m app.layer2.yield_checks`, a new script that reuses `year_rows` and `compare` from `yield_diagnostic.py`.

**Same setup as section 11:** honest expanding window (anything fitted for year Y uses only rows up to Y-1), the same main rows (Q2-Q3, the app's hindcast ONI) plus the all-quarters rows with observed inputs, the same groups (all, dry with observed rain 80% of normal or less, other), and the same win/tie/loss rule (tie: mean difference under 0.3 points and 10/24 to 14/24 of the years won). Every check shows years won, the mean and median yearly difference and the result.

**Checks:**
1. **Within-year skill.** For each crop, year and quarter, the national mean (over all provinces of that crop, year and quarter, before splitting into groups; decided 2026-11-28) is subtracted from the actual value and, separately, from the predicted value. The current model on these relative values is scored against 0% (which now means "every province moves like the national mean"), with predicted rain and with observed rain on the main rows, and observed inputs on the all-quarters rows. Also reported: the correlation (Pearson) between the relative predicted and relative actual values per group, and the number of years in which it is above 0. One extra row uses the national mean over all crops instead, to show whether the choice matters. The report states that this check is a diagnostic of which provinces are hit harder, not a forecast: the national actual mean is not known in advance. It only tests whether rain explains which provinces are hit harder.
2. **Past dry quarters average.** For a dry quarter, the prediction is the mean actual yield change of the same crop's past dry quarters (observed rain 80% or less, any quarter, years up to Y-1); for other quarters it is 0%. A second version uses the province and crop's own past dry quarters, when there are at least 5 of them (fixed, not searched); otherwise it falls back to the crop mean. The scored quarter counts as dry by predicted rain (the app's view) or by observed rain (a check), each scored against 0% on all and dry rows. The report shows how many rows predicted rain flags dry in each year; if very few, it says so plainly and the observed-rain version is the main result of this check (decided 2026-11-28). With observed rain, the other rows predict 0%, so they equal the baseline by construction; the report says so.
3. **Normal-yield check.** The national mean yield departure for each year 2002-2025, over all yield rows (all quarters) and over the main rows. Fixed rule for "early years biased positive": at least 5 of the 6 years 2002-2007 are above 0, and their mean is at least 2 points above the 2008-2025 mean. As a check only, the departure is measured again against a straight line through the 5 years before (a copy of `normal_yield` in the script with 5 instead of 10 years), on the same rows (rows that have both normals), and the same national means and rule are shown for it. The report also gives the 0% MAE under each normal: it shows how noisy the target is. No model is refitted on the 5-year target.

**Tests:** the relative values have a mean of 0 within each year and quarter; the past dry average for Y uses only dry rows before Y and falls back to the crop mean below 5 province rows; the 5-year normal of a straight-line yield series is exact and uses only Y-5 to Y-1.

**Risks:**
- Predicted rain rarely falls to 80% or less, so check 2 with predicted rain may flag few dry quarters.
- The 5-year line is noisier than the 10-year line, so a lower bias may come with a larger spread.
- Check 1 mixes provinces of different sizes with equal weight in the national mean.

**Result (built 2026-11-28, `notebooks/yield_checks.md`):** none of the three checks finds skill that beats 0%.

- **Check 1 (within-year skill):** even with the national mean per crop removed, the current model does not beat 0%: on main rows with predicted rain it loses (-0.02 points, 6 of 24 years) and on dry rows it ties (-0.04, 10 of 22); with observed rain it ties on all rows (-0.01, 11 of 24) and loses on dry rows (-0.11, 9 of 22). The correlation between the relative predicted and actual values is about 0 (-0.05 to +0.01). The all-crops mean gives the same picture. Removing the national mean lowers the 0% MAE only from 12.34 to 11.89 points, so most of the error is province-level variation within a year, not the national swing. Rain does not explain which provinces are hit harder.
- **Check 2 (past dry quarters average):** loses to 0% everywhere. Predicted rain flags 2,237 rows dry (observed rain: 3,222), but only in 6 of 24 years (2010, 2015, 2016, 2019, 2020, 2024), so the observed-rain version is the main result: crop mean -0.07 points on all rows (6 of 24 years) and -0.31 on dry rows (6 of 22); the province mean is worse (-1.28 on dry rows). Past dry quarters did not average to a useful drop for later dry quarters.
- **Check 3 (normal yield):** the early years are biased positive by the rule: with the 10-year normal, all 6 years 2002-2007 are above 0 (mean +7.52 points on all rows, against -0.39 for 2008-2025). The 5-year normal shrinks the gap from +7.91 to +2.25 points, but it is still biased by the rule, and its departures are larger in most later years (mean 0% MAE 12.28 against 12.16). The cause of the early bias is not known from this check.

**What this means:** the province-level yield change is mostly noise that rain and ONI do not explain, both at the national level and between provinces. The 10-year normal also adds a positive bias in 2002-2007. Next steps are the user's decision; nothing was changed.


## 13. Third yield diagnostic (built 2026-11-28)

Why: sections 11 and 12 found no setting where the yield model beats "No change (0%)". This last round tests three narrower places where a rain signal could still show: severe drought, big producers and longer rain lags. Report only: the production models, `features.py`, the saved files and the app are not changed. Output: `notebooks/yield_checks_3.md` from `python -m app.layer2.yield_checks_3`, reusing `year_rows`, `compare`, `ShortfallLine`, `fit_before` and `past_dry_means`.

**Same as before:** honest expanding window (anything fitted or ranked for year Y uses only years up to Y-1), the main rows (Q2-Q3, the app's hindcast ONI) and the all-quarters rows (observed inputs). Every result shows years won, the mean and median yearly difference (0%'s MAE minus the model's, positive = model better), in points and percent.

**Result rule for this report (decided 2026-11-28, stated in the report):** a mean difference under 0.3 points is always a **tie**, whatever the share of years won. Only a mean difference of 0.3 points or more is a **win** (model better) or a **loss**. Sections 11 and 12 keep their old rule.

**Facts the plan depends on (checked 2026-11-28):**
- `RED_MAX` is 40 (`layer2/map_output.py`). Main rows with observed rain of 40% or less: only 12, all in 2010. So check 1 is scored on the all-quarters rows (observed inputs); the main-row count is shown but cannot be judged.
- All-quarters rows at 40% or less per year: 30 or more only in 2003, 2010, 2014, 2015, 2016, 2019, 2020 and 2024 (8 years, 561 rows); 2002, 2004 and 2005 have 5 to 26.
- Planted area (`area_ha`) is in every yield row (no gaps, no zeros).
- The crop list overlaps: Palay is the total of Irrigated and Rainfed Palay, and Corn of White and Yellow Corn. A pooled area-weighted MAE would count the same land twice, so it is given per crop.

**Checks:**
1. **Severe drought only.** Rows with observed rain of 40% of normal or less. Three models, against 0% on those rows:
   - the current model with observed rain;
   - the shortfall line of section 11 (fitted as before, threshold 80);
   - the past severe quarters average: the mean actual change of the same crop's past quarters at 40% or less (years up to Y-1), 0% if there are none. Interpretation: the average uses past severe quarters, not all past dry quarters, so it matches the rows it is scored on.

   The row count is shown per year. Years with fewer than 30 rows are marked "too few to judge" and left out of the verdict, so the verdict is over at most 8 years.
2. **Big producers.** For each crop and year Y, provinces are ranked by mean yearly planted area (the sum over quarters in a year, averaged over the years before Y). The top third (rounded up) are the big producers. The current model is scored against 0%, with predicted and observed rain on the main rows and with observed inputs on the all-quarters rows, in all, dry and other groups. Also the area-weighted MAE (each row weighted by its own planted area), for all provinces, per crop, model against 0%. Weighting by the year's own area only weights the score; it is not a model input.
3. **Longer lags.** One fixed departure line without intercept on observed rain for this quarter and 1, 2 and 3 quarters earlier (`rain_pct`, `rain_pct_prev`, `rain_pct_prev2`, `rain_pct_prev3`, each minus 100), plus `oni` and `oni_prev` as in the current line. Fitted per year on rows up to Y-1. Scored with observed rain only, on the main rows (hindcast ONI) and the all-quarters rows, in all and dry groups.

4. **Crop overlap (added 2026-11-28).** Check whether the rows of the earlier reports (`layer2_hindcast_accuracy`, `yield_diagnostic`, `yield_checks`) hold both a total crop (Palay, Corn) and its parts (Irrigated and Rainfed Palay, White and Yellow Corn) for the same province, year and quarter, and count them. If yes, the main 0% comparison for the current model (predicted rain, main rows, all and dry groups) is run again once without the totals and once with only the totals, with the verdict under the old rule (as in sections 11 and 12) and the new rule, and the report says whether any verdict changes. The earlier reports are not changed.

**Report:** a short verdict per check by the new rule, then the tables, and a final plain answer: is there any group or setting where the yield model beats 0%? If none, it says so clearly.

**Tests:** the new result rule (a mean under 0.3 is a tie even with 0 of 24 years won); the big producers for Y use only areas before Y and take the top third rounded up; the rain lags 2 and 3 take the same province's rain two and three quarters earlier, also across a year boundary; the total crops are found as Palay and Corn.

**Risks:**
- Severe drought is rare: at most 8 years can be judged, so the result is noisy.
- The top-third ranking changes little from year to year, so big producers are almost the same provinces in every year.
- Lags 2 and 3 add inputs; if they win only slightly, that may be chance.

**Result (built 2026-11-28, `notebooks/yield_checks_3.md`):** one formal win, and it is not robust. Everything else is a tie or a loss.

- **Severe drought (8 judged years, 561 rows, all quarters):** the current model with observed inputs is a **win** by the new rule, but only just: +0.3002 points (+2.7%), better in 4 of 8 years, median -0.00. It comes from one year: 2010 gives +4.10, and without 2010 the mean is -0.24 (a tie). The shortfall line loses (-0.77, 3 of 8) and the past severe quarters average loses (-1.37, 2 of 8).
- **Big producers:** ties everywhere (-0.12 to +0.18 points). On dry rows it is slightly positive (+0.01 to +0.18, 12 to 13 of 20-23 years), but under 0.3.
- **Area-weighted MAE per crop:** ties for corn, rainfed palay and the corn types (-0.23 to +0.06); losses for Irrigated Palay (-0.33 to -0.47) and Palay with Q2-Q3 rows (-0.39 to -0.45). No crop wins.
- **Longer lags (rain 0-3 quarters earlier):** ties on every group (-0.04 to -0.21 points), no better than the current two-quarter line.
- **Crop overlap:** yes. The main rows hold both totals and their parts: 3,582 of 3,591 Palay rows and 3,400 of 3,424 Corn rows share their province, year and quarter with at least one part. Removing the totals, or keeping only them, changes one verdict under the old rule (totals only, dry rows: loss becomes tie, 11 of 22 years), and none under the new rule (all ties). The direction and size of the differences stay the same (-0.13 to -0.25 points).

**What this means:** there is no group or setting where the yield model reliably beats "No change". The only formal win (severe drought, observed rain) rests on one year (2010) and 8 judged years, so it should not be read as skill. Next steps are the user's decision; nothing was changed.

