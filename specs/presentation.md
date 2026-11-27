# Presentation Outline

This is an outline, not slides. Every number comes from the specs or `notebooks/hindcast_accuracy.md`, and each one names its source. File names are in `specs/` unless shown otherwise.

## Slide 1: Title and theme

- Title: An AI-Driven Predictive Simulation of El Niño Impact on Philippine Agriculture.
- Course theme: "Predicting the Future: The Power of AI and ML".
- Say what we deliver: a working app, the source code, and this presentation.

Numbers:
- None.

## Slide 2: Problem

- El Niño is a warm spell in the Pacific Ocean. It tends to bring dry weather to the Philippines.
- Dry weather lowers crop yield. Farmers and local governments need warning and options.
- The app answers three questions: is El Niño coming, what will it do to my province and crop, and what if we act?
- Agriculture is the focus. Disease, a separate drought-risk feature and reservoirs are out of scope.

Numbers:
- In the 2015-16 El Niño, 361 of 567 province-quarters were yellow or red on the rain map. Source: `layer2-impact.md` section 2 (Dryness colours, Why rainfall).
- In El Niño quarters, median rainfall is 72% of normal, against 99% in neutral quarters. Source: `layer2-impact.md` section 2 (Why rainfall).

## Slide 3: What the user does

- The user picks a province, a crop, and policy choices: irrigation support and crop switching.
- Optional: the user can set the pump share, switch share and irrigation gain.
- Optional: a target year on the Forecast page. A past year shows a hindcast (what the system would have said then). A later year shows the historical average.
- Optional: replay the named event "El Niño 2015-16". It is chosen by name, not by year.
- The system picks the forecast date, the horizon and the model. The user never does.

Numbers:
- Policy defaults: pump share 20%, switch share 10%, irrigation gain +3.6 points. Source: `requirements.md` section 4; `layer3-simulation.md` section 5.
- Target-year range: 1960 to 2100. Source: `layer1-forecast.md` section 12.

## Slide 4: Data

- Show the data table below. Say how much data there is: ERA5 alone is about 1.2 GB.
- ONI is the Oceanic Niño Index: the sea-surface temperature difference in a key Pacific area, as a three-month average. El Niño is ONI at +0.5 or above.
- ERA5 is a gridded climate dataset (sea temperature, wind, pressure, rain). CHIRPS is satellite rainfall.

| Layer | Dataset | Size |
| --- | --- | --- |
| 1 | ONI index, 1950 to September 2026 (NOAA) | About 920 rows |
| 1 | ERA5 Pacific monthly data, January 1950 to October 2026 | About 1.2 GB, four files |
| 2 | PSA palay and corn area and production by province, quarterly, 1987 to 2026 | 327 rows per table, 4 tables |
| 2 | CHIRPS rainfall by province, every ten days, 1981 to 2026 | 17 regions and 81 provinces |
| 2 | Province shapes and municipal shapes | 88 shapes and 1,642 shapes |
| 2 | CHIRPS rainfall grid, 0.05 degrees (municipal map) | 174 MB, 530 months |

Must say: we use ONI, not RONI. NOAA moved its official monitoring to RONI in February 2026. We kept ONI because it has a long history and the strength cutoffs were written for it.

Must say: the TAO buoy data (1980 to 1998) is not used. It was found but never opened.

Numbers:
- Table rows. Source: `requirements.md` section 6.
- NOAA moved to RONI in February 2026. Source: `layer1-forecast.md` section 4 (Note, line 90).
- CHIRPS grid: 174 MB total, 530 months. Source: `layer2-impact.md` section 10 item 1.
- TAO buoy data not opened. Source: `layer1-forecast.md` section 4 (Data table).

## Slide 5: Layer 1 method

- Features are lags: the ONI from 1, 3, 6 and 12 months earlier. A lag is an old value used to predict a later one. ERA5 lags are added too.
- One model per lead time. A lead is how many months ahead we predict, 1 to 6.
- Split by date, never random, because random splits leak the future into training.
- The model was chosen on the validation years only, before any test score existed.
- Models compared: linear regression (the baseline to beat), Random Forest, XGBoost, plus logistic regression for the El Niño, neutral or La Niña status.

Numbers:
- Train 1950 to 2008, validate 2009 to 2016, test 2017 to the latest month. Source: `layer1-forecast.md` section 6.
- Leads 1 to 6 months. Source: `layer1-forecast.md` section 2.
- ONI lags 1, 3, 6, 12. Source: `layer1-forecast.md` section 5 (item 3).
- Rows: train 691, validation 90, test 117. Source: `layer1-forecast.md` section 13 (Join).

## Slide 6: Layer 1 results

- Score used: RMSE (root mean squared error) on the ONI forecast. It is the typical size of the error, and big misses count extra. MAE is the plain average error.
- Persistence is a reference with no model: it repeats the newest ONI for every lead.
- Linear regression has the lowest validation RMSE, so it was chosen. This is the justification for the final choice.
- ERA5 lowered the error, so it is kept. The ERA5 rule was fixed before the run.
- The test scores are for the 1950 to 2016 fit, so they are an estimate for the saved model.

Mean validation RMSE, leads 1 to 6:

| Model | ONI only | ONI + ERA5 |
| --- | --- | --- |
| Linear regression (chosen) | 0.488 | 0.436 |
| XGBoost | 0.525 | 0.507 |
| Random Forest | 0.561 | 0.540 |
| Persistence | 0.685 | - |

Test results (linear regression):
- RMSE 0.107 at lead 1, rising to 0.664 at lead 6. Persistence 0.189 to 0.893.
- With ERA5 (second look): mean RMSE 0.409 to 0.382, lead 1 0.107 to 0.102, lead 6 0.664 to 0.625. Mean MAE 0.336 to 0.318.
- Status accuracy (logistic regression): 0.92 at lead 1 down to 0.51 at lead 6. Most-common-class reference about 0.43.
- Events found: all 4 test events at lead 1, 3 of 4 at leads 2 to 4, 2 of 4 at leads 5 and 6.
- The confusion matrix is in `notebooks/02_model_comparison.ipynb`. The specs do not copy its values.

Must say: there are only about 20 events since 1950, so the results are rough.

Must say: skill drops as the lead gets longer. We show the long leads, not hide them.

Must say: the test years were scored twice. The ERA5 test scores (0.409 against 0.382) are the second look. The ERA5 choice itself was made on validation only.

Numbers:
- Validation RMSE table and persistence 0.685. Source: `layer1-forecast.md` section 7 (Model choice, ERA5 comparison table).
- Test RMSE, accuracy and event counts. Source: `layer1-forecast.md` section 7 (Test results).
- ERA5 test scores. Source: `layer1-forecast.md` section 7 (ERA5 test scores).
- About 20 events. Source: `layer1-forecast.md` section 6 (line 133).
- Skill drops with lead. Source: `layer1-forecast.md` section 7 (line 143).
- Second look at test years. Source: `layer1-forecast.md` section 7 (line 159) and section 13 (line 302).
- Justify the choice. Source: `requirements.md` section 7 (line 114).

## Slide 7: Hindcast accuracy

- A hindcast is a forecast made for a past year, using only data known then. It tests the system on 66 past years, 1960 to 2025.
- Each year is forecast from March, for April to September.
- The baseline predicts the March ONI for all six months. It is the simple thing to beat.
- The model beats the baseline overall and at every lead. By lead, the error grows the further ahead we look.
- Be honest about misses: 2010 is the worst year, and the baseline wins in some years.

| | Model MAE | Baseline MAE |
| --- | --- | --- |
| All years and leads | 0.282 | 0.525 |

Note: 0.525 is also XGBoost's mean validation RMSE on slide 6. That is a coincidence. They are different measures.

| Lead (months) | Model MAE | Baseline MAE |
| --- | --- | --- |
| 1 | 0.076 | 0.186 |
| 2 | 0.139 | 0.357 |
| 3 | 0.225 | 0.496 |
| 4 | 0.323 | 0.616 |
| 5 | 0.414 | 0.704 |
| 6 | 0.516 | 0.788 |

Five worst years (model MAE): 2010 (0.852), 1965 (0.838), 2015 (0.587), 1987 (0.543), 1973 (0.540).

Must say (limits, `layer1-forecast.md` section 12, lines 240 to 242):
- The model type and the confidence band were chosen and measured on 2009 to 2016. So hindcasts up to 2016 use a choice made with later data.
- NOAA revises past ONI, and ERA5 is built after the fact. So the inputs are cleaner than what forecasters had then.
- The confidence band is too narrow for early years, when there was little training data.
- So hindcasts look better than real forecasts were.

Numbers:
- All values and the five worst years. Source: `notebooks/hindcast_accuracy.md` (Overall, By lead, Five worst years).
- Baseline wins in 15 of 66 years (model worse than baseline). Source: `layer1-forecast.md` section 12 (line 259).
- 396 forecast months, ERA5 used in 66 of 66 years. Source: `notebooks/hindcast_accuracy.md` (intro).
- Years 1960 to 2025, March anchor. Source: `layer1-forecast.md` section 12.

## Slide 8: Layer 2 impact models

- Layer 2 predicts rainfall and crop yield change for the chosen province and crop, per quarter.
- Rainfall: XGBoost. Inputs are ONI this quarter and last quarter, the quarter, and the province.
- Yield: the departure line. It is a straight line that links yield change to rain and ONI departures from normal. A normal quarter always predicts 0%.
- Why the departure line: linear regression, Random Forest and XGBoost all lost to "always 0%". The departure line is level with it.
- Yield change is measured against the province's own normal: a straight line through the last 10 years.
- The El Niño effect on yield is real but small: about 5% lower yield per +1 rise in last quarter's ONI.

Rainfall (percent of normal):

| Model | Val MAE | Val RMSE | Test MAE | Test RMSE |
| --- | --- | --- | --- | --- |
| Reference (always 100%) | 30.7 | 41.5 | 27.6 | 36.1 |
| Province line | 26.0 | 36.5 | 21.9 | 30.5 |
| Random Forest | 25.5 | 34.9 | 25.9 | 35.3 |
| XGBoost (chosen) | 24.0 | 33.9 | 23.1 | 31.8 |

Yield change (%):

| Model | Val MAE | Val RMSE | Test MAE | Test RMSE |
| --- | --- | --- | --- | --- |
| Reference (always 0%) | 11.75 | 17.08 | 10.79 | 16.77 |
| Linear regression | 14.43 | 19.48 | 11.64 | 17.16 |
| Random Forest | 15.01 | 20.68 | 12.24 | 17.80 |
| XGBoost | 14.38 | 19.34 | 11.83 | 17.27 |
| Departure line (chosen) | 11.77 | 16.98 | 10.85 | 16.78 |

Must say: on the test years, the province line beat XGBoost for rainfall (30.5 against 31.8). We keep XGBoost anyway, because the choice was made on validation, before the test scores.

Must say: there is no yield skill on the test years. The chosen yield model is level with "always normal" (16.78 against 16.77).

Numbers:
- Both score tables. Source: `layer2-impact.md` section 7.
- Test note (30.5 against 31.8). Source: `layer2-impact.md` section 7 (test_note, line 244).
- Departure line 16.98 against 17.08 on validation, 16.78 against 16.77 on test. Source: `layer2-impact.md` section 7 (line 243).
- About 5% per +1 ONI. Source: `layer2-impact.md` section 6 (Step 2).
- Split: train 1987 to 2008, validate 2009 to 2016, test 2017 to 2026. Source: `layer2-impact.md` section 7.

## Slide 9: Map

- The map shows dryness by colour, from PAGASA rainfall bands (percent of normal): red is 40% or less, yellow is 41 to 80%, green is above 80%. Grey means no data.
- Two views. The province view colours all 88 province shapes, and the prediction view stays per province.
- The municipal view colours each municipality from CHIRPS grid rainfall. It covers the three past-data views: normal year, El Niño 2015-16, El Niño 2023-24.
- Picking a province zooms the map to it.
- Crop yield stays a province number, labelled "province estimate", because PSA crop data is per province only.
- Caveat to show: the colours show only the central forecast. In strong El Niño quarters most provinces get the same predicted rain, so the red count is likely too high.

Numbers:
- Colour bands. Source: `requirements.md` section 5 (line 74); `layer2-impact.md` section 2.
- 88 province shapes and 1,642 municipal shapes (1,493 municipalities and 149 cities). Source: `layer2-impact.md` section 3.
- Municipal colour differs from its province in 6 to 188 municipalities depending on the quarter. Source: `layer2-impact.md` section 11 (Step 2b table).
- Grid check: quarter normals rebuilt from the grid differ from the CSV by 0.6% on average (1989 to 2018 normal). Source: `layer2-impact.md` section 10 item 3a.

## Slide 10: Layer 3 simulation and the 2015-16 replay

- Layer 3 is rule-based. There is no machine learning here.
- About 100 farmer agents and one local government. A fixed random seed means the same inputs always give the same result.
- Two policies: irrigation support (pumps for rainfed palay farmers) and crop switching (rainfed palay to corn). Both act in every forecast quarter after the first, because the first quarter is already planted.
- The output shows "without" and "with" side by side, in yield change % and t/ha. No pesos.
- The user can change three assumptions: pump share, switch share and irrigation gain.
- Corn switching is expected to give no gain. Past data shows corn lost as much as rainfed palay in very dry quarters. The simulation shows this honestly.
- Replay "El Niño 2015-16": quarters 2015 Q3, 2015 Q4, 2016 Q1, 2016 Q2, with observed rain and ONI. The policies change the result only in 2016 Q1, by +0.3 points.

Numbers:
- About 100 farmers. Source: `layer3-simulation.md` section 3.
- Pump share 20%, switch share 10%, irrigation gain +3.6 points (range 0 to 10). Source: `layer3-simulation.md` section 5.
- Corn switching expects no gain. Source: `layer3-simulation.md` section 3 (line 63) and section 4 (line 126).
- Red-quarter gap irrigated against rainfed palay: +3.6 points, p = 0.06. Without 1998 Q1 and 2016 Q1: -0.9 points, p = 0.57. Source: `layer3-simulation.md` section 4 (Check table).
- Of the 158 red Palay rows, 46 are 1998 Q1 and 37 are 2016 Q1. Source: `layer3-simulation.md` section 4 (Caution, line 114).
- Replay demo, Antique Palay 2016 Q1: rain 33.8% (red), average -6.4 without and -6.1 with, 8 pumps, 4 switched. Source: `layer3-simulation.md` section 11 (Demo numbers).
- Replay quarters. Source: `layer3-simulation.md` section 11.

Must say: these are possible scenarios, not certain outcomes. Source: `requirements.md` section 7 (line 117); `layer3-simulation.md` section 1.

Must say (required replay wording, `layer3-simulation.md` line 261): the +3.6 irrigation gain comes mostly from 1998 Q1 and 2016 Q1. So replaying 2016 is partly circular. The replay gives that assumption back, and it does not prove that pumps work.

## Slide 11: Live demo script

Before the demo: train the models and start the server and the front end (see CLAUDE.md "Checks").

1. Forecast tab, live forecast: point out that an El Niño is underway (observed start May 2026), then strength, duration range, model used, and the 6-month table with its range.
2. Forecast tab, type 2015 in "Target year (optional)" and press Show: the hindcast, with "Actual ONI" next to the prediction. Then try a far year such as 2050 to show the climatology (historical average, not a forecast).
3. Impact tab: choose Antique and Palay. Show the two quarter cards (2026 Q4 and 2027 Q1) with rain, colour and yield. Note the "province estimate" labels.
4. Impact tab, map: change the quarter and view. Show the prediction view, then the normal year and El Niño 2015-16 views. Say that municipal colours show the finer pattern.
5. Simulation tab: keep Antique and Palay. Tick irrigation and switching, press Run. Show "without" next to "with". Under the live forecast the policies may add nothing, because 2027 Q1 is yellow and pumps act only in red quarters. Say so.
6. Simulation tab, Scenario: choose "El Niño 2015-16" and press Run. Show the amber replay notice, then 2016 Q1 where the policies change the result.
7. Close on the assumptions list and the disclaimer at the bottom of the page.

Numbers:
- Antique Palay irrigated share 0.663 (2025), so 35 of 100 farmers are rainfed. Source: `layer3-simulation.md` section 8 (line 210).
- Antique 2027 Q1 is yellow at 40.9% under the ERA5 forecast of November 2026. Pumps are given but add nothing. Average -6.3% with and without. Source: `layer3-simulation.md` section 8 (line 210).
- Antique replay, 2016 Q1: -6.4 without, -6.1 with. Source: `layer3-simulation.md` section 11.
- The demo province's colours change when the live forecast changes. Check the real colours just before the demo. Source: `layer3-simulation.md` section 8.
- Page layout, three tabs, optional year box, replay Scenario select. Source: `frontend.md` section 3.

## Slide 12: Limits, future work and closing

- Few events (about 20) and few red El Niño rows, so results are rough.
- The hindcasts look better than real forecasts were.
- The irrigation gain is an assumption, not a data result.
- Layer 2 gives nearly the same percent yield change for every province and crop. Provinces differ mainly in their t/ha and irrigated share.
- The Layer 1 forecast error is not carried into Layer 2, so the app's confidence is understated.
- The yellow-quarter gap, in one line: irrigated palay beat rainfed by about +1.0 point in yellow El Niño quarters, but pumps add nothing in yellow quarters in the simulation. Not built, because the effect on the average is about 0.07 points.
- Future work: LSTM (a model for time series), CNN on ERA5 maps, TAO buoy data, a cropland mask for the map, Sentinel vegetation data (NDVI).
- Close: the system forecasts El Niño, shows its effect on a chosen province and crop, and lets the user test policies as scenarios.

Numbers:
- Yellow gap +1.0 point (p = 0.006). Source: `layer3-simulation.md` section 4 (line 132) and section 9 (line 225).
- About 0.07 points on the average. Source: `layer3-simulation.md` section 9 (line 225).
- Yield change range across provinces: 2026 Q4 -4.4% to -5.0%, 2027 Q1 -5.9% to -6.6%. Source: `layer2-impact.md` section 6 (Limitations, line 211).
- Future work list: LSTM, CNN, TAO, cropland mask, Sentinel. Source: `requirements.md` sections 6 and 9; `layer1-forecast.md` section 5; `layer2-impact.md` section 11 (Step 3).

## Open questions

These are places where two sources disagree. I did not pick a side.

1. 2027 Q1 prediction colours. `layer2-impact.md` section 2 (line 63) says the 2027 Q1 prediction view is 0 green, 6 yellow, 80 red, 2 grey. `layer3-simulation.md` section 9 (line 224) and section 8 (line 210) say that under the ERA5 forecast of November 2026, 72 of 86 shapes have 40.9% (yellow) in 2027 Q1 and no province with palay data is red. The Layer 2 example (Nueva Ecija 2027 Q1, rain 38.3% red, line 45) and the ONI values (2.45 and 1.77, line 15) look like the earlier ONI-only forecast. The slides avoid the 2027 Q1 red count until the user decides which text is current.
2. Simulation run time. `frontend.md` section 3 (line 77) says a run takes about 4 seconds. `layer3-simulation.md` section 6 (line 166) says about 1.2 s. Matters only for what to say during the demo.
3. Replay front end status. `layer3-simulation.md` line 3 says the replay front end is not built yet. Section 11 of the same file (line 232) and `frontend.md` line 81 say it is built. The demo script assumes it is built.
