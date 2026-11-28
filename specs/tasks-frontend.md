# Tasks: Front end

Work top to bottom. Tick each box when done. Details are in specs/frontend.md.

## 1. Scaffold
- [x] frontend/: Vite with the React + TypeScript template. Pin package versions after checking them on npm.
- [x] Tailwind CSS v4 through `@tailwindcss/vite`. `src/index.css` holds `@import "tailwindcss";`.
- [x] Leaflet and react-leaflet (v5 for React 19, v4 for React 18). `src/main.tsx` imports `leaflet/dist/leaflet.css`.
- [x] vite.config.ts: proxy `/api` and `/health` to `http://127.0.0.1:8000` (same port as uvicorn).
- [x] src/App.tsx: header and 3 tabs switched with `useState`, no router.

## 2. Types and API helper
- [x] src/types.ts: one type per JSON response (options, forecast, impact, map, shapes, simulate).
- [x] src/api.ts: one fetch helper that throws the back end's `detail` text on any non-2xx, and one function per route. Query strings built with `URLSearchParams`.
- [x] App loads `GET /api/options` once, with loading message and error text in red.

## 3. ForecastPage (Layer 1)
- [x] src/pages/ForecastPage.tsx: `GET /api/forecast` once, with loading message and error text in red.
- [x] Show `event_underway`, `start_month`, `strength`, `duration_months.text` (with a note when `duration_open_ended` is true), and `model_used`.
- [x] When `event_underway` is false: "No event underway", plus the predicted start and strength when `start_month` and `strength` are not null.
- [x] Table of `forecast_series` (month, oni, lower to upper) with each month's `event_status`.

## 4. Picker and Impact cards (Layer 2)
- [x] App keeps the chosen province and crop, shared by Impact and Simulation (moved here from step 2: TypeScript rejects state that nothing uses yet).
- [x] src/components/ProvinceCropPicker.tsx: two dropdowns from `/api/options`. Nothing chosen at start: "Choose a province" and "Choose a crop" placeholders.
- [x] src/pages/ImpactPage.tsx: "Choose a province and crop" until both are picked, with no call before that.
- [x] `GET /api/impact` on each choice change, with an ignore flag in the `useEffect` cleanup.
- [x] Two quarter cards (2026 Q4, 2027 Q1): `rain_pct`, `colour`, `yield_change_pct`, normal vs predicted yield. "Not enough data" when `enough_data` is false.
- [x] Loading message and error text in red (422, 503).

## 5. Shapes route and map
- [x] Back end: `GET /api/shapes`, one FeatureCollection of the 88 province shapes, built once and kept in memory.
- [x] Each feature keeps only `map_psgc` (10-digit string, padded with leading zeros) and `name` (`adm2_en`). Coordinates rounded to 3 decimals.
- [x] `GZipMiddleware` in backend/main.py. Missing files give the same 503 as the other Layer 2 routes.
- [x] Test: 88 features, every `map_psgc` is 10 characters and matches the `/api/map` codes.
- [x] Add the route to specs/layer2-impact.md.
- [x] src/components/DrynessMap.tsx: `GET /api/map` and `GET /api/shapes` once each, kept in state.
- [x] Controls: quarter (2026 Q4 / 2027 Q1) and view (`prediction`, `normal`, `el_nino_2015_16`, `el_nino_2023_24`).
- [x] Colour shapes from a `map_psgc -> colour` lookup, using the Tailwind hex shades in the spec. Map shows before any choice. Thick outline on the chosen province once picked. `<GeoJSON key={quarter + view}>` so it restyles.
- [x] Tooltip: GeoJSON name and `rain_pct`.
- [x] Explicit map height (for example `h-[500px]`).
- [x] OSM tile layer with the attribution "© OpenStreetMap contributors" linking to https://www.openstreetmap.org/copyright.
- [x] Caveat under the map: central forecast only, 2027 Q1 red count likely exaggerated.

## 6. SimulationPage (Layer 3)
- [x] src/pages/SimulationPage.tsx: checkboxes `irrigation`, `switching`. Optional inputs `pump_share` (0 to 1, default 0.2), `switch_share` (0 to 1, default 0.1), `irrigation_gain` (0 to 10, default 3.6).
- [x] Run button calls `GET /api/simulate`, with loading message and error text in red. Disabled until both a province and a crop are chosen.
- [x] Clear the results when the province or crop changes.
- [x] Per quarter, "without" and "with" side by side: `avg_yield_change_pct`, `groups` table, `pumps_given`, `switched`, `notes`. Handle `enough_data` false.
- [x] Show `irrigated_share` only when not null.
- [x] Bottom: the `assumptions` list and the `disclaimer`.

## 7. Checks
- [x] Front end from frontend/: `npx tsc -b`, `npm run lint`, `npm run build`.
- [x] Back end: ruff and pytest from backend/.
- [x] Start the server, /health returns ok, and click through all 3 tabs in the dev server.

## 8. Map upgrade (specs/layer2-impact.md, section 11)
- [x] Zoom: when a province is picked, fit the map to its shapes (both shapes for Maguindanao and Davao del Sur). Whole country when none is picked.
- [x] Municipal colours from `/api/municipal_map` and `/api/municipal_shapes` (shapes loaded the first time a municipal view is picked), province borders from `/api/shapes` as a thin outline, chosen province outlined thick. Zoom component outside the layers.
- [x] Tooltip: municipality name, its province, and its rain % ("no rainfall data" for Kalayaan).
- [x] Municipal layer built once and recoloured in place (`setStyle`), not keyed; province outline layer keyed on province. `preferCanvas` on `MapContainer`.
- [x] Labels: "Province prediction" view, "Province rainfall" and "Province estimate" on the Impact cards and the Simulation page, and the note on large percentages in dry quarters.
- [x] Checks: type check, lint, build, ruff, pytest, /health. Routes checked through the Vite proxy.
- [x] Mouse-wheel zoom off (`scrollWheelZoom={false}`), so scrolling the page over the map does not zoom it. The + and − buttons still zoom.
- [x] Click-through in a browser (done 2026-11-28): whole country with no province; zoom to Zambales and to both Maguindanao shapes; wheel scrolls the page and leaves the map zoom unchanged; + and − work; municipal view loads with province outlines and the chosen province thick; quarter change recolours in place; tooltip shows name, province and rain % (new values on the next hover); note under the map; "Province rainfall" and "Province estimate" labels; Kalayaan is the only municipality without a value and is grey (checked in the API data, not by hovering); no console errors.

## 9. One page with a shared year (decided 2026-11-27, built and checked)
- [x] specs/frontend.md rewritten for one page (no tabs), the shared-state flow and the dropped controls.
- [x] src/types.ts: `mode` on `Impact` and `Simulation`. src/api.ts: optional `year` on `getImpact`, `getMap`, `getMunicipalMap`, `getSimulation`, left out of the URL when null.
- [x] App.tsx owns all state (`year`, `province`, `crop`, `irrigation`, `switching`, `assumptions`). Tabs removed. Order: inputs card, Forecast, Impact (cards and map), Simulation.
- [x] Inputs card: year form (Show / Enter applies, "Live forecast" clears), `ProvinceCropPicker`, the two checkboxes. The three assumptions in a collapsed `<details>`, applied on blur or Enter.
- [x] ForecastPage, ImpactPage, SimulationPage take props instead of owning inputs. The Impact result key includes `year`.
- [x] SimulationPage: remove the Run button, keep the Scenario select. New `useEffect` with an ignore flag, keyed on province, crop, the year sent, both toggles, the three shares and the scenario. In replay mode send `event` without `year` (so a year change does not rerun a replay), and add the line "The year input does not apply to the replay."
- [x] DrynessMap: `key={year ?? "live"}`, pass `year` to `getMap` and `getMunicipalMap`, label past-event views "observed" in a hindcast.
- [x] Layers 2 and 3 show the back end's 422 text in grey (not red) for a far-future year or a year before 1997.
- [x] Hindcast label on Impact and Simulation: "Hindcast for <year>" plus the limitation line.
- [x] Checks: `npx tsc -b`, `npm run lint`, `npm run build` (all pass), then a browser click-through (done 2026-11-27: live, toggles, assumptions on blur, 2015 hindcast, 2040, 1990, 1900, replay with a year, municipal view).
- [x] Review fixes (2026-11-27): the year-limit message shows once in Impact (map only); the 2027 Q1 caveat is hidden in a hindcast; the year is checked in the inputs card (1960 to 2100, whole number) with one short message and no request.
