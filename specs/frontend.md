# Front End Plan

**Status:** first built as three tabs (sections 1 to 7 of `specs/tasks-frontend.md` are done). The map upgrade (section 8 there) is in progress. The merge into one page (2026-11-27) is built; type check, lint, build and a browser check (2026-11-27) pass. Sections 1 to 3 below describe the one page; section 5 is the record of the first build.

## 1. Stack

- **Build tool:** Vite, React + TypeScript template.
- **Styling:** Tailwind CSS v4 through the `@tailwindcss/vite` plugin. `src/index.css` holds `@import "tailwindcss";`.
- **Map:** Leaflet with react-leaflet. Use react-leaflet v5 if the template gives React 19, v4 for React 18.
- **Linter:** oxlint, which the Vite template ships instead of ESLint. Config in `.oxlintrc.json`, run with `npm run lint`.
- **Look:** plain and simple. White cards on a light grey background, one blue accent, Tailwind's default classes.
- **Routing:** none. One page, no tabs.
- **Dev server:** the Vite proxy sends `/api` and `/health` to `http://127.0.0.1:8000`, so the back end needs no CORS setup. The port must match the one uvicorn runs on.
- Rule from CLAUDE.md: React only sends inputs and shows results. No ML or data processing in the front end.

## 2. Folder structure

```
frontend/
  index.html, package.json, vite.config.ts, tsconfig*.json, .oxlintrc.json   (from the template)
  src/
    main.tsx                    mounts App, imports leaflet/dist/leaflet.css
    App.tsx                     header, all inputs (year, province, crop, toggles, assumptions) and the shared state, loads /api/options
    index.css                   @import "tailwindcss";
    api.ts                      one fetch helper + one function per route
    types.ts                    TypeScript types for each JSON response
    colours.ts                  dryness colour hex values and labels, shared by the Impact cards and the map
    pages/ForecastPage.tsx      Layer 1 section (takes props)
    pages/ImpactPage.tsx        Layer 2 section (takes props)
    pages/SimulationPage.tsx    Layer 3 section (takes props)
    components/ProvinceCropPicker.tsx   two dropdowns, now inside the inputs card in App
    components/DrynessMap.tsx           Leaflet map
    components/MunicipalLayer.tsx       the 1,642 municipal shapes, recoloured in place
```

## 3. One page: inputs and API calls (decided 2026-11-27, built and checked in a browser)

The page runs top to bottom: inputs card, Forecast section, Impact section (cards and map), Simulation section. The Forecast, Impact and Simulation "pages" are sections that take props. App owns the state: `year` (the applied year, or null for live), `province`, `crop`, `irrigation`, `switching` and `assumptions`. Any input change updates all three sections.

The fetch helper in `api.ts` throws the back end's `detail` text on any non-2xx response. Every page shows a loading message, and shows the error text in red (422 bad input, 503 model or data file missing). Query strings are built with `URLSearchParams`, because crop names have spaces (for example `Irrigated Palay`).

### App (inputs card)
- `GET /api/options` once: `{provinces, crops}` for the dropdowns.
- Year form: a "Target year (optional)" number box. The page checks the year on Show or Enter (decided 2026-11-27): a whole number from 1960 to 2100, the same range as the back end's `year` parameter. Otherwise one short red line under the box, "Enter a whole year from 1960 to 2100.", and no request is sent. The line clears when the box changes or on "Live forecast". The form keeps `noValidate`, so the browser's own pop-up does not appear, a Show button (a form submit, so Enter works; disabled while the box is empty), and a "Live forecast" button that clears the year. The year is applied only on Show or Enter, so typing "2015" does not send 1, 20, 201. The page opens on the live forecast.
- Province and crop dropdowns. Nothing is chosen at start. They show "Choose a province" and "Choose a crop" until the user picks. They apply at once.
- Irrigation and switching checkboxes. They apply at once.
- A collapsed `<details>` element "Assumptions" (native collapse) with three number inputs: `pump_share` (0 to 1, default 0.2), `switch_share` (0 to 1, default 0.1), `irrigation_gain` (0 to 10, default 3.6). They apply on blur or Enter, like the year, so typing "0.25" does not start four simulation runs.
- All requests fire at once. The chain Layer 1 -> Layer 2 -> Layer 3 lives in the back end: each Layer 2 and 3 route works out the Layer 1 forecast for the year itself. The page does not wait or keep extra state for it.
- Mode label (changed 2026-11-29, `specs/connected-inputs.md`): every year from 1960 to 2100 gives a result in all three sections, so the year-limit 422 messages and `isYearLimit` are gone. Each result shows the back end's `mode_label` in a small blue badge (`components/ModeLabel.tsx`): above the Forecast section's result, above the impact cards, under the map heading, and at the top of the simulation results. The page never builds the label text itself. For 1960 to 2001 the Forecast section says "Hindcast" while Layers 2 and 3 say "Average of past El Niño years", and each badge shows its own. The yield caveat stays in every mode.
- Hindcast label on Impact and Simulation (changed 2026-11-28, `specs/honest-hindcast.md`): "Hindcast for <year>", one main line from the `training` field (the rain and yield models were trained only on data up to the year before, with the years used), and a collapsible "More details" part (the model types were chosen using 2009-2016 data). The Simulation section also shows, outside "More details", that it is only partly a hindcast, because the crop gaps and the +3.6 irrigation gain come from all years (1997-2026).

### Forecast section (Layer 1)
- It has no year form of its own. It gets `year` from App and fetches as before. The loading or error text shows in the section.
- `api.ts`: `getForecast()` is unchanged for the live forecast. New `getForecastForYear(year)` calls `/api/forecast?year=` and returns `Forecast | Climatology`.
- The front end never decides the mode and never hard-codes the year ranges (they move with the newest ONI month). It reads `mode` and `note` from the response.
- Results are kept with the year they belong to, so an old result or error never shows next to a new year.
- `forecast` mode: label "Forecast for <year>" and the `note`; same status card and table as the live forecast.
- `hindcast` mode: label "Hindcast for <year>: what the model would have said in March <year>. Not a live forecast." plus `note`, plus a one-line caveat: hindcasts look better than real forecasts were, because past data is cleaner now and the model was chosen on 2009 to 2016. Status card titled "As forecast in March <year>". Table columns: Month, Predicted ONI, Likely range, Actual ONI (observed) from `observed_oni` ("not observed" when null), Predicted status. Model name shown as "Linear regression (hindcast)" (the " (hindcast)" suffix is split off before the name lookup). No MAE is shown: the back end does not return one.
- `historical_average` mode (was `climatology`): amber box "Historical average, not a forecast" plus `note`. No status card and no forecast table. A 12-row table: Month name, Mean ONI, and "share of years" columns El Niño, Neutral, La Niña, El Niño start (fractions shown as %). One line: mean ONI is near 0 in every month, the shares are the useful part. Model line "No model (historical average)". No data-source line.
- Bad input: a year outside 1960 to 2100 is stopped in the inputs card (above) and never sent. Any 422 the back end still returns is shown in red with its own text. A 503 shows the back end's retrain message, as on the other pages.
- `era5_used`: a small data-source line under the model line. True: "Data: ONI and ERA5 Pacific reanalysis", and in the live forecast and `forecast` mode also a note that the newest ERA5 months are an early release (ERA5T) that may still be revised. False: "Data: ONI only (ERA5 file not built, so the ONI-only model was used)". Not shown in climatology (the field is absent).
- Shows `event_underway`, `start_month`, `strength`, `duration_months.text` with a note when `duration_open_ended` is true, and `model_used`.
- Table of `forecast_series` (month, oni, lower to upper) with the matching `event_status` for each month.
- When no event is underway, `duration_months` is null and `duration_open_ended` is false. Show "No event underway" instead of the duration.
  - If `start_month` and `strength` are not null in that case, they belong to a predicted event. Show them as "Predicted El Niño: starts <start_month>, <strength>". If they are null, no event is predicted.

### Impact section (Layer 2)
- Until both a province and a crop are chosen, the cards area shows "Choose a province and crop" and `/api/impact` is not called.
- `GET /api/impact?province=&crop=&year=` each time an input changes (`year` left out when null). An ignore flag in the `useEffect` cleanup stops an older response from overwriting a newer one. The result key includes `year`, so an old year's result never shows as current.
- Quarter cards (2026 Q4 and 2027 Q1 for the live forecast; the quarters change with the year, and the historical average shows Q1 to Q4): `rain_pct`, `colour`, `yield_change_pct`, `normal_yield_t_per_ha` vs `predicted_yield_t_per_ha`. Show "not enough data" when `enough_data` is false. When `rain_low` and `rain_high` are set (forecast and hindcast), one grey line "Range x% to y% (from the ONI forecast range)". In the historical average, one grey line above the cards: the rain is the average of past El Niño quarters, and the normal yield is the newest trend in the crop data, not the trend for that year.
- Map: `GET /api/map?year=` and `GET /api/shapes`. `/api/shapes` is fetched once and kept in state. `DrynessMap` is rendered with `key={year ?? "live"}`, so a new year starts the component fresh: its fetch-once logic reruns with the year, and the chosen quarter and municipal data reset by themselves. `year` is also passed to `/api/municipal_map`. In a hindcast, the past-event views are labelled "observed" (for 2015 Q3 the 2015-16 view is what really happened). Since 2026-11-29 the map reads its own `mode` from `/api/map` (now `{mode, mode_label, quarters}`), so App no longer passes a hindcast flag down from the Forecast section.
  - Controls: quarter (the two forecast quarters) and view (`prediction`, `normal`, `el_nino_2015_16`, `el_nino_2023_24`).
  - Colour each shape from a lookup `map_psgc -> colour` (green, yellow, red, grey). The map loads and is coloured even before a choice. The chosen province gets a thick outline once one is picked.
  - Colour names map to Tailwind's standard shades, written as hex because Leaflet needs colour values, not class names: green `#22c55e` (green-500), yellow `#facc15` (yellow-400), red `#dc2626` (red-600), grey `#9ca3af` (gray-400).
  - Tooltip: the name from the GeoJSON `adm2_en` (the API's `province` is `null` for the 6 no-crop shapes: the 4 NCR districts, City of Isabela and the Special Geographic Area) and `rain_pct`.
  - react-leaflet's `<GeoJSON>` does not restyle on prop change, so it gets `key={quarter|view|province}`. The province is in the key so the thick outline moves to the newly chosen province.
  - The map container needs an explicit height (for example `h-[500px]`), or it is blank.
  - Caveat under the map: colours show only the central forecast, and the 2027 Q1 red count is likely exaggerated (see `specs/layer2-impact.md`, limitations). The 2027 Q1 sentence is shown only in forecast mode (changed 2026-11-29). In the historical average the caveat says the colours are the average rain of past El Niño quarters, not a forecast.
  - **Map upgrade (2026-11-26; details in `specs/layer2-impact.md`, section 11):** built: picking a province zooms the map to it (`ZoomToProvince` in `DrynessMap.tsx`, using react-leaflet's `useMap` and `fitBounds`); no choice shows the whole country. Back-end routes built: `/api/municipal_shapes` and `/api/municipal_map` (details in `specs/layer2-impact.md`, section 11). Front end built: see section 7.
- **OSM tiles:** an OpenStreetMap tile layer as the background, with the attribution "© OpenStreetMap contributors" linking to https://www.openstreetmap.org/copyright. The coloured provinces come from `/api/shapes`, not the tiles, so the map still works offline. Without internet, only the background is missing.

### Simulation section (Layer 3)
- It has no checkboxes, number inputs or Run button. Those inputs live in App.
- It keeps its "Scenario" select (decided 2026-11-27): "Live forecast or chosen year" (default) and each replay event from `/api/options` `replay_events` (now only "El Niño 2015-16"). The choice is local to this section and changes only the simulation. Why kept: a chosen year shows Q2 and Q3 of that year, so it never reaches 2016 Q1, the only red replay quarter, where the policies make a difference.
- In replay mode the request sends `event` and leaves out `year` (the back end gives 422 for both). An amber notice box above the results shows the event label as a heading, the back end's `replay_note`, and one line: "The year input does not apply to the replay."
- It runs in a `useEffect` with an ignore flag, keyed on province, crop, the year sent (none in replay), both toggles, the three shares and the scenario: `GET /api/simulate?province=&crop=&irrigation=&switching=&year=&...` (or `&event=` instead of `&year=`). Nothing is sent until both a province and a crop are chosen (it shows "Choose a province and crop"). A run takes about 1.1 to 1.7 seconds (timed 2026-11-27 and again 2026-11-28 with the per-year hindcast models, Antique Palay: live, hindcast and replay), so show a loading message. Each change still starts a run on the server; the ignore flag only stops old results from showing. While the replay is chosen, a year change does not rerun the simulation, because the replay sends no year.
- Per quarter, "without" and "with" side by side: `avg_yield_change_pct`, the `groups` table, `pumps_given`, `switched`, `notes`. Handle `enough_data` false.
- `irrigated_share` can be null. Show it only when present.
- Replay details: `specs/layer3-simulation.md`, section 11.
- Bottom: the `assumptions` list and the `disclaimer`.

### api.ts and types.ts
- `getImpact`, `getMap`, `getMunicipalMap` and `getSimulation` take an optional `year`, left out of the URL when null.
- `mode` (`forecast` or `hindcast`) is added to the `Impact` and `Simulation` types, so the page can label a hindcast. Since 2026-11-29: a shared `Mode` type (`forecast`, `hindcast`, `historical_average`; `Simulation` also has `replay`), `mode_label` on every response, `MapResponse` for `/api/map`, and `rain_low` and `rain_high` on `ImpactQuarter`.

## 4. Back-end addition: GET /api/shapes (built)

The map output has colours by `map_psgc` but no geometry. The 88 province shapes are 18 GeoJSON files (5.4 MB) in `data/raw/philippines/regions/medres/`, which is gitignored.

- `GET /api/shapes` (`backend/app/layer2/shapes.py`) returns one GeoJSON FeatureCollection of all 88 shapes.
- Built on the first request and kept in memory, not rebuilt per request.
- Each feature keeps only two properties: `map_psgc` (the 10-digit string, `String(adm2_psgc)` padded to 10 digits with leading zeros, so it matches `/api/map`) and `name` (`adm2_en`). In the files, `adm2_psgc` is a number without the leading zero.
- Coordinates are rounded to 3 decimals (about 110 m, not visible at province zoom).
- Responses are gzipped with Starlette's built-in `GZipMiddleware` (no new dependency).
- Measured size: 5.4 MB raw, 2.3 MB after rounding, about 455 KB rounded and gzipped.
- Missing files give the same 503 as the other Layer 2 routes.
- Test: 88 features, every `map_psgc` is 10 characters and matches the `/api/map` codes.
- The route is listed in `specs/layer2-impact.md`, section 2.

## 5. Build order (done, kept as a record)

1. Scaffold with Vite, add Tailwind and the proxy.
2. `types.ts` and `api.ts`.
3. ForecastPage.
4. ProvinceCropPicker and the Impact cards.
5. `/api/shapes` with its test, then DrynessMap.
6. SimulationPage.
7. Checks: `npx tsc -b`, `npm run lint`, `npm run build`, plus the back-end checks in CLAUDE.md.

### Build order for the one-page merge (2026-11-27, built and checked in a browser)

1. `App.tsx` owns all state and the inputs card; remove the tabs.
2. Turn the three pages into sections that take props. Forecast loses its year form, Impact loses its picker, Simulation loses its inputs and Run button but keeps its Scenario select.
3. Impact: pass `year` to `getImpact` and add it to the result key.
4. Simulation: a new `useEffect` with an ignore flag, keyed on all inputs.
5. `DrynessMap`: `key={year ?? "live"}`, pass `year` to `getMap` and `getMunicipalMap`, label past-event views "observed" in a hindcast.
6. `api.ts` and `types.ts`: optional `year`, and `mode`.
7. Checks: `npx tsc -b`, `npm run lint`, `npm run build`, plus the back-end checks in CLAUDE.md. Then change each input once in the browser and confirm all three sections update.

## 7. Municipal map (built 2026-11-26, clicked through in a browser 2026-11-28)

Rules from the user:
- The `normal`, `el_nino_2015_16` and `el_nino_2023_24` views are municipal. (Changed 2026-11-29: all four views are municipal. In the `prediction` view each municipality shows its province's predicted rain % and colour, labelled "Prediction (province value)", and the tooltip says "Province prediction: X%". The 9 municipalities with no CHIRPS province are grey. Details: `specs/municipal-forecast-map.md`. Old rule: the `prediction` view stays per province and is labelled "Province prediction".)
- Impact section cards: rain labelled "Province rainfall", yield labelled "Province estimate". The Simulation section's yields are labelled "What-if result" (changed 2026-11-29).
- Yield caveat (2026-11-29, `specs/yield-honesty.md`), front end only, once per section: "Low confidence: in tests on 2002-2025, this yield model was not better than assuming no change (0%)." Once under the Impact quarter cards, and once at the top of the Simulation results under the what-if line. The Simulation section is titled "Policy simulation (what-if)".
- A note under the map: municipal percentages can look very large in dry quarters, because the normal rain there is tiny (for example 300% of a 5 mm normal).

Plan:
- `types.ts`: `MunicipalShapes` and `MunicipalMap`. `api.ts`: `getMunicipalShapes()` and `getMunicipalMap(quarter, view)` (query string built with `URLSearchParams`).
- `DrynessMap.tsx` and `components/MunicipalLayer.tsx`:
  - Prediction view (changed 2026-11-29: now the municipal layer with the province value, no separate province fill layer; the municipal shapes are downloaded once per page load, kept in `api.ts`, so a year change does not download them again. Old text: the existing province layer, unchanged). The map still opens on it (user, 2026-11-26), also after a year change, because the map restarts for each year.
  - Municipal views: `/api/municipal_shapes` loaded once, the first time a municipal view is picked, with a loading message. `/api/municipal_map` fetched on each quarter or view change, with the ignore flag.
  - Municipal layer built once. On new data its colours change in place (`setStyle` through a ref), and the tooltip reads the latest values from a ref, so 1,642 shapes and tooltips are not rebuilt on every change. This replaces the `key` remount trick for this layer only.
  - Province borders from `/api/shapes` drawn on top as outlines only (no fill, `interactive: false`, so the municipal tooltips still work). This layer is keyed on the province, so the chosen province's thick outline moves (88 shapes, cheap).
  - `preferCanvas` on `MapContainer`: Leaflet draws all shapes on one canvas instead of one SVG element each.
  - Tooltip: municipality name, province, and its rain % ("no rainfall data" for Kalayaan).
  - The view list shows the year from the API, as now.
- Zoom (`ZoomToProvince`) is unchanged.
- Mouse-wheel zoom is off (`scrollWheelZoom={false}`), so scrolling the page over the map scrolls the page. Zoom with the + and − buttons.

**Browser check of the municipal prediction view (2026-11-29, `specs/municipal-forecast-map.md`): passed.** Desktop (1920 px) and phone width (390 px frame; the window was maximized, so the page was loaded in a 390 px frame, as in `specs/connected-inputs.md` section 9).
- No year (live forecast, 2026 Q4): the map opens on "Prediction (province value) (2026)" with municipal shapes and province outlines. Tooltip "Laak (Davao de Oro): Province prediction: 65.7% of normal rain", the same as Davao de Oro's 65.7% in `/api/map`. In the Normal year view the same municipality shows its own rain (88.6%) without the "Province prediction" prefix.
- 2015 (hindcast, 2015 Q2): mode badge "Hindcast: what the system would have said in March 2015"; 1,633 yellow and 9 grey.
- 1990 (historical average, 1990 Q1): badge "Average of past El Niño years (1982-2026), not a forecast"; 6 green, 1,507 yellow, 120 red and 9 grey; the note says it is an average, not a forecast.
- The 9 grey municipalities are the ones with no CHIRPS province, in every mode.
- `/api/municipal_shapes` was downloaded once over three year changes.
- Phone width: no sideways scroll (page 373 px wide inside the frame), map drawn, no loading or error text left. No console errors.
- Known and unchanged: a tooltip that is already open when the view changes keeps its old text until the mouse leaves the shape and comes back (the text is read when the tooltip opens).

## 8. Limitations

- OSM tiles need internet. The map still shows the coloured provinces without them.
- The OSM tile servers are for light use only. Fine for a class demo, not for heavy traffic.
- Rounding to 3 decimals slightly roughens coastlines.
- Package versions are pinned to exact versions in `frontend/package.json`. Update them on purpose, not by accident.
