# Connected Inputs: One Shared Climate Scenario

**Status:** done 2026-11-29: built, tested (251 back-end tests pass) and checked in a browser (section 9). Tasks are in `specs/tasks-connected-inputs.md`.

## 1. Why

Today the year drives all three layers, but Layers 2 and 3 return 422 in two cases:

- a far-future year ("No forecast for <year>")
- a year before 2002 ("No honest crop hindcast before 2002")

When that happens, the map, the impact cards and the simulation go blank. Each Layer 2 and Layer 3 route also rebuilds the forecast and the rain predictions on its own.

**Goal:** one shared "climate scenario", built once per request from the year. Layers 2 and 3 read only from it. Every year from 1960 to 2100 gives a result, and every result shows its mode and a plain label. The policy toggles apply on top of the scenario, so the simulation works in every mode.

## 2. Decisions

From the user (2026-11-29):

- **Years 1960 to 2001** use `historical_average` in Layers 2 and 3, so they no longer give 422. Layer 1 keeps its real hindcast for those years.
- **Average rain** is the observed CHIRPS rain (% of normal) for each province and calendar quarter, averaged over past El Niño quarters (`quarter_phase(...) == "El Nino"`, from 1981 on). This is real data, not a model output. The yield still comes from the yield model, fed with these averages and the mean ONI of the same quarters.
- **Confidence range (`rain_low`, `rain_high`):** in forecast and hindcast modes, the rain model runs three times per quarter: at the central ONI forecast, at the lower end of the ONI band and at the upper end. `rain_pct` is the central value. `rain_low` is the smallest and `rain_high` the largest of the three runs. Changed while building task d (2026-11-29): the plan used only the two band-end values, but on the real 2015 hindcast the central value (74.6%) fell outside them (75.1% to 75.6%), because XGBoost does not always give more rain for a lower ONI. Taking all three keeps the central value inside the range. When the model is flat at high ONI (the live 2026 Q4 forecast), the range has zero width. In average mode both are `null`, because a spread of past years is not a confidence range.

Two places where this plan departs from the original wording (approved 2026-11-29):

- **Where the scenario lives.** Layer 1 picks the mode, the ONI quarters and the label (all in `backend/app/api/forecast.py`). The rain part needs the Layer 2 rain model and the CHIRPS data. A module in `layer1_forecast/` would make Layer 1 depend on Layer 2, so the module is `backend/app/layer2/scenario.py`.
- **Layer 1 label for far-future years.** `/api/forecast` in that mode is the ONI average of all years, not of El Niño years. So Layer 1 gets its own label: "Average of all years 1950-2025, not a forecast". Layers 2 and 3 say "Average of past El Niño years".

## 3. Modes

B is the newest ONI month (now September 2026). B+6 is the last forecast month (now March 2027).

| Mode | Years (now) | Quarters | Rain | Models |
| --- | --- | --- | --- | --- |
| `hindcast` | 2002 to 2025 | Q2 and Q3, after the March anchor | rain model on the hindcast ONI | that year's own models |
| `forecast` | 2026 and 2027 (B's year to B+6's year) | after B (now 2026 Q4 and 2027 Q1) | rain model on the live ONI | live models |
| `historical_average` | 1960 to 2001, and 2028 to 2100 | Q1 to Q4 of the target year | mean observed El Niño-quarter rain | live yield model only |

- No year means `forecast`, the same result as today.
- FastAPI's 1960 to 2100 check stays, so 1959 and 2101 give 422.
- Layer 1 for 1960 to 2001 stays `hindcast`. Each section shows its own label, so the difference is visible on the page.

## 4. The scenario

`climate_scenario(year=None, province=None, crop=None) -> dict`, in `backend/app/layer2/scenario.py`. `province` and `crop` are only carried along. They are `None` for the map. The simulation builds one scenario and reads every crop type it needs from it.

Keys:

- `year`, `province`, `crop`, `mode`, `mode_label`
- `enso`: the ONI table as known "now" (cut at the March anchor for a hindcast)
- `quarters`: a table with columns `year, quarter, oni, oni_prev`
- `rain`: a table with columns `year, quarter, pcode, rain_pct, rain_low, rain_high`, for every province
- `observed_rain`: rain known "now", used to look up last quarter's rain. In average mode it holds the Q4 average, labelled as Q4 of the year before, so that Q1 has a previous quarter.
- `models`: the Layer 2 bundle from `load_layer2_models`, so `training` is passed on

How each mode is built:

- **Forecast and hindcast** call `layer1_for_year`, which no longer raises 422.
- **Average mode never calls `layer1_for_year` or the Layer 1 model.** Without this, 1990 would load a Layer 2 hindcast file that does not exist and give 503.
  - `oni` = the mean ONI of the El Niño quarters for that calendar quarter.
  - `oni_prev` = the mean ONI of the quarter just before each of those quarters, chained the same way as the rain.

Where things live:

- `mode_label(mode, year)` is in `api/forecast.py`. `scenario.py` imports from `forecast.py`, so `forecast.py` must never import `scenario.py`, or the two files would import each other (an import cycle).
- `combined_oni`, `forecast_quarters`, `predicted_rain`, `quarter_phase` and `_event_months` move unchanged from `map_output.py` to `scenario.py`. Their callers import them from the new place.

Labels:

- forecast: "Live forecast"
- hindcast: "Hindcast: what the system would have said in March {year}"
- historical_average: "Average of past El Niño years (1982-2026), not a forecast". The years are worked out from the data. They include 2026 Q2 and Q3 of the El Niño now underway.

Reused as they are: `forecast_mode` and `layer1_for_year` (`api/forecast.py`), `quarterly_oni`, `add_previous_quarter`, `RAIN_TARGET` (`layer2/features.py`), `load_layer2_models` (`layer2/train.py`), `load_rainfall`, `last_quarter_rain`, `impact_entries`.

## 5. Files to change

Back end:

- `backend/app/layer2/scenario.py` (new): the moved helpers, `climate_scenario`, `average_scenario`.
- `backend/app/api/forecast.py`:
  - `forecast_mode` returns `historical_average` instead of `climatology`.
  - `layer1_for_year` loses both 422s.
  - new `mode_label`.
  - `/api/forecast` adds `mode_label`.
- `backend/app/layer2/map_output.py`:
  - `map_views(scenario, rain, lookup)` reads `scenario["rain"]`.
  - `load_map_views(year)` returns `{mode, mode_label, quarters}`.
  - `main()` reads `["quarters"]`.
- `backend/app/layer2/municipal_map.py`: reads `["quarters"]`, and its response adds `mode` and `mode_label`.
- `backend/app/layer2/impact.py`:
  - `province_impact(province, crop, scenario, crops, lookup)`.
  - Each entry adds `rain_low` and `rain_high`.
  - `load_impact` adds `mode_label`.
  - `cell_normals` (`impact.py:65`) changes so a far year still has a normal yield (section 6, edge case 1).
- `backend/app/simulation/simulate.py`: when no replay event is chosen, `simulate` builds one scenario with `climate_scenario(year)` and passes it to `province_impact` for each crop type it needs (the chosen crop, Irrigated Palay, Rainfed Palay and Corn). This replaces its own calls to `layer1_for_year` and `load_layer2_models`. The response adds `mode_label`. The replay path, the seed, the farmer rules and the policy rules do not change. In a hindcast the irrigated share still uses data up to the year before; in forecast and average mode it uses the newest complete year.
- Callers of the moved helpers: `backend/app/layer2/hindcast_accuracy.py` and `yield_diagnostic.py` change their imports only. They keep calling `layer1_for_year` for hindcast years, which still works.
- `api/layer2.py` and `api/simulation.py`: docstrings only.
- Tests:
  - `test_api.py`, `test_api_layer2.py`, `test_api_municipal.py` and `test_api_simulation.py` change.
  - `test_layer2_map.py` changes in two places: the helper imports (lines 26-50) and the list-to-object change (lines 73-77).
  - `test_scenario.py` is new.

Front end:

- `types.ts`:
  - a new `Mode` type
  - `mode_label` on every response
  - a `MapResponse` object
  - `rain_low` and `rain_high`
  - the renamed far-future mode
- `api.ts`: `getMap` returns `MapResponse`, and `isYearLimit` is deleted.
- `components/ModeLabel.tsx` (new, a few lines): one badge that shows `mode_label`.
- `ForecastPage.tsx`, `ImpactPage.tsx`, `SimulationPage.tsx`: show `ModeLabel` next to each result. Keep `YIELD_CAVEAT` in every mode. Show the rain range when it exists.
- `DrynessMap.tsx`:
  - line 53: read `.quarters`.
  - line 160: the "observed" suffix uses the map's own mode.
  - line 226: the 2027 Q1 note shows only in forecast mode.
  - remove the `isHindcast` prop.
- `App.tsx`: delete the `hindcastYear`, `onHindcastYear` and `isHindcast` plumbing.

Specs, each updated in the same commit as its change:

- `specs/requirements.md` section 4 (User Inputs): the year rules for every mode, and that Layers 2 and 3 no longer show "no result".
- `specs/layer1-forecast.md` section 12 (Optional Target Year): the mode renamed to `historical_average`, the `mode_label` field, and the Layer 1 label.
- `specs/layer2-impact.md` section 12 (Year input): the shared scenario, the average mode, `rain_low` and `rain_high`, the map response object, and the newest-normal rule.
- `specs/layer3-simulation.md` section 12 (Year input): the simulation reads the scenario, and policies work in every mode.
- `specs/frontend.md` section 3 (One page): the mode label next to every result, and the year-limit messages removed.

## 6. Edge cases

1. **Normal yield for far years.** The normal yield is a trend line through the 10 years before. For 2040 (and for 1990, since crop data starts in 1987) there are no such years, so every yield would be empty. Fix: in average mode, `cell_normals` adds its row at the last crop year + 1, not at the target year. Each calendar quarter then uses that newest normal. The page says "normal yield = latest trend (about 2026), not the trend for {year}". This matters most for 1990.
2. **Q1 in average mode** needs last quarter's rain. It uses the Q4 average. Without it, `last_quarter_rain` stops with an error (`impact.py:57`).
3. **Every calendar quarter has El Niño samples, so no "no sample" branch is needed.** Counted from the real data since 1981: Q1 has 13 El Niño quarters, Q2 has 9, Q3 has 10 and Q4 has 15. So no special code is written for a quarter with no samples. A unit test with fake data still checks that the average uses only El Niño quarters and leaves out the others.
4. **Grey shapes** (City of Isabela, SGA) stay grey in every mode.
5. **Policies** in average mode: Q1 gets no policy, because the crop is already planted. Q2 to Q4 get policies. This already works by position (`simulate.py:180`), so it only needs a test. The irrigated share uses the newest complete year, as in forecast mode.
6. **Replay:** the replay event keeps its own `replay` mode. Sending `event` together with `year` still gives 422.
7. **Mode limits move with B.** The existing June and December tests stay. New ones cover 2001 and 2002, and 2027 and 2028.
8. **Municipal map** quarters for an average year are labelled "YYYY Q1" to "YYYY Q4". A quarter label from another year gives 422, as now.
9. **Missing files** still give 503: the CHIRPS CSV, the Layer 2 models, or a hindcast year file.

## 7. Tests

Mode x endpoint matrix. These use the real files and are skipped when the files are missing, like the existing tests.

| | `/api/impact` | `/api/map` | `/api/municipal_map` | `/api/simulate` |
| --- | --- | --- | --- | --- |
| forecast (no year, 2026, 2027) | mode, label, rain range set | 2 quarters, 88 shapes | a live quarter works | same result twice (seed) |
| hindcast (2002, 2015, 2025) | Q2 and Q3, the year's own `training` | Q2 and Q3 | 2015 Q3 works | hindcast irrigated share |
| average (2028, 2040) | 4 quarters, range null, yields filled | 2040 Q1 to Q4 | "2040 Q1" works | Q1 no policy, Q2 on gets policy notes, same result twice |
| average (1990, 2001) | mode average, not 422 | same | same | same |

Other tests:

- `/api/forecast` for 1990 still says `hindcast`. For 2040 it says `historical_average` and has its own label.
- 1959 and 2101 give 422 on all five routes.
- The missing hindcast file test (`test_api_layer2.py:187`) also covers `/api/municipal_map`.
- Unit tests in `test_scenario.py`, with fake data and no files:
  - the average uses El Niño quarters only
  - Q1's last-quarter rain is the Q4 average
  - `oni_prev` chains from the quarter before
  - the newest normal is used for a far year
  - the rain range is sorted, and null in average mode
  - the mode is picked correctly at the limits
- Old tests that change:
  - the 422 tests for 1980, 1990, 2001 and 2040 become average-mode tests
  - map tests read `["quarters"]`
  - `climatology` is renamed in `test_api.py`

## 8. Verification (after each task, as CLAUDE.md says)

- From `backend/`, run `ruff check .` and `pytest`.
- Start the server, confirm `/health` returns ok, then call the four routes with no year, 2015, 2040 and 1990.
- From task i on, also run the front-end type check, lint and build.
- Report any check that fails.

## 9. Browser check (2026-11-29)

Antique, Palay, irrigation on, at desktop width (1920 px) and phone width (390 px wide frame; the browser window could not be resized because it was maximized, so the page was loaded in a 390 px frame instead). For each year: every section showed a result, nothing was blank, no red error, no loading text left, no sideways scroll, the yield caveat was shown twice (Impact and Simulation), and there were four mode badges. No console errors.

| Year | Forecast badge | Impact, map and simulation badge | Quarters | Rain range | Other |
| --- | --- | --- | --- | --- | --- |
| none | Live forecast | Live forecast | 2026 Q4, 2027 Q1 | shown | 2027 Q1 map note shown |
| 2015 | Hindcast: ... March 2015 | Hindcast: ... March 2015 | 2015 Q2, Q3 | shown | 2015-16 view labelled "observed"; no 2027 Q1 note |
| 2040 | Average of all years 1950-2025, not a forecast | Average of past El Niño years (1982-2026), not a forecast | 2040 Q1 to Q4 | not shown | map note says average, not a forecast; four simulation quarters |
| 1990 | Hindcast: ... March 1990 | Average of past El Niño years (1982-2026), not a forecast | 1990 Q1 to Q4 | not shown | municipal "normal" view loads |
