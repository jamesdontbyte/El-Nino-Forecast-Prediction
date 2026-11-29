# Yield honesty: caveats, what-if wording, evaluation slide

**Status:** planned 2026-11-29, approved with changes the same day (front end only, once per section, "-" with a footnote on the slide). Built 2026-11-29. Browser check (Antique, Palay; live forecast and hindcast 2015; desktop and 390 px phone width): the caveat shows once in the Impact section and once at the top of the Simulation results, with the what-if line, the new title, labels and disclaimer; the text wraps inside the screen, no horizontal scroll, no console errors after the check started (errors from the first page load were not captured).

## 1. Why

The yield model does not reliably beat "No change (0%)" (`specs/honest-hindcast.md` sections 10-13). The only formal win, severe drought with observed inputs (+0.3002 points), comes from 2010 alone and is a tie without it (`notebooks/yield_checks_3.md`). The page shows yield change numbers without saying this. This plan adds a caveat, rewords Layer 3 as a what-if, and adds one slide for the presentation. No model or saved file changes.

## 2. Caveat once per section (decided 2026-11-29)

**Text (one constant, the same everywhere):**

> Low confidence: in tests on 2002-2025, this yield model was not better than assuming no change (0%).

**Where the yield change numbers are today (checked 2026-11-29):** the Impact section shows one `QuarterCard` per quarter ("+x.x% yield", normal and predicted t/ha), and the Simulation section shows two `Outcome` blocks per quarter ("+x.x% average yield" and the group table).

**Decided (2026-11-29): once per section, not after every number.**

| Section | Caveat placed |
|---|---|
| Impact (`frontend/src/pages/ImpactPage.tsx`) | once, directly under the grid of quarter cards, so it applies to every card |
| Simulation (`frontend/src/pages/SimulationPage.tsx`, `SimulationResults`) | once, at the top of the results, together with the what-if line (section 3) |

- **No other place:** the map (`DrynessMap.tsx`) shows rainfall colours only, and its text says yield is a province estimate without a number. Not changed.
- **Style:** small grey text (`text-sm text-gray-500`), the same as the "Normal ... t/ha" line, so it reads as part of the number, not as an error.
- **Front end only, no API field (decided 2026-11-29).** The caveat is a fixed statement about how the model scored in tests. It does not depend on the request, province or year, so the API has nothing to compute. One exported constant `YIELD_CAVEAT` in `ImpactPage.tsx`, which `SimulationPage.tsx` already imports from (`HindcastNote`). No back-end or API test change.
- **Trade-off:** someone calling the API directly does not see the caveat. Today the only client is this front end. If the API gets other users later, a `yield_caveat` field (like Layer 3's `disclaimer`) would be the place.

## 3. Layer 3 as a "what-if under stated assumptions"

| Place | Today | Planned |
|---|---|---|
| Section title (`frontend/src/App.tsx`) | "Policy simulation" | "Policy simulation (what-if)" |
| Top of the results (`SimulationResults`, before the quarters) | nothing | "What-if under stated assumptions: these numbers show what would happen to yields if the assumptions listed below hold. They are not a forecast." followed by the caveat of section 2 |
| Label above each outcome (`Outcome`) | "Province estimate" | "What-if result" |
| `disclaimer` in `/api/simulate` (`backend/app/simulation/simulate.py`, `DISCLAIMER`), shown at the bottom under the assumptions | "These are possible scenarios, not certain outcomes." | "What-if results under the stated assumptions, not a forecast or a certain outcome." |

- **This changes one API response field (`disclaimer`):** same field, new text. Nothing else in the response changes. A test checks the new text in `backend/tests/test_api_simulation.py` (none checks it today).
- The module docstring of `simulate.py` ("a set of possible scenarios") gets the same wording.
- Not changed: the "Live forecast or chosen year" scenario choice (that part really is a forecast input), the replay note, the hindcast note, the assumptions list.
- **Specs updated to match:** `specs/layer3-simulation.md` (line 9 and the `disclaimer` field), `specs/requirements.md` (the "possible scenarios" requirement), `specs/frontend.md` (the caveat and the new labels).

## 4. Slide: `notebooks/yield-evaluation-slide.md`

Numbers only from `notebooks/yield_checks_3.md`. I checked every table there: all rows have the same number of columns as their header, and none is cut off. (The per-year severe table and the full area-weighted table are long; the slide uses a few rows only.)

Draft content:

> **Does the yield model beat "no change"?**
>
> | Setting (rows) | Model MAE | "No change" MAE | Mean difference | Years better | Result |
> |---|---|---|---|---|---|
> | App model, predicted rain (Q2-Q3, all rows) | - | - | -0.14 | 6 of 24 | tie |
> | App model, predicted rain (Q2-Q3, dry rows) | - | - | -0.22 | 9 of 22 | tie |
> | Big producers, predicted rain (Q2-Q3, all rows) | 11.40 | 11.32 | -0.08 | 10 of 24 | tie |
> | Rain lags 0-3 quarters, observed rain (all quarters) | 12.29 | 12.16 | -0.13 | 10 of 24 | tie |
> | Severe drought, rain 40% or less, observed rain (8 years) | 10.76 | 11.06 | +0.30 | 4 of 8 | win |
> | Severe drought, shortfall input (8 years) | 11.84 | 11.06 | -0.77 | 3 of 8 | loss |
>
> Errors in yield change percentage points. Difference = "no change" MAE minus model MAE (positive = model better), averaged over years.
>
> **Rule:** a mean difference under 0.3 points is a tie, whatever the share of years won.
>
> **2010 caveat:** the only win (+0.3002) comes from one year. 2010 alone gives +4.10; without 2010 the mean is -0.24, a tie.
>
> **Conclusion:** rain and ONI do not explain province yield change well enough to beat "no change", so the app's yield numbers are shown with a low-confidence caveat.

- The first two rows come from section 4 of the report (crop overlap, "all crops" rows). That table has no MAE columns, so the slide shows "-" there, with a footnote saying why (decided 2026-11-29).
- The slide is a hand-written Markdown file, not generated by a script, so it does not change if the reports are rerun.

## 5. Tasks (each: ruff and pytest from `backend/`, front-end type check, lint and build, `/health`; then commit)

1. Caveat constant, once in the Impact section (front end only).
2. Layer 3 wording: the four places in section 3 and the caveat at the top of the results, the `disclaimer` test, the specs.
3. The slide file.
4. Browser check at desktop and phone width: the Impact section and the Simulation results each show the caveat once, and the new labels, for a hindcast year and the live forecast. Set the status line here to built.

## 6. Risks

- Once per section means a reader who looks only at one card may miss the caveat. It sits directly under the cards to keep it close.
- "2002-2025" in the caveat must change if the hindcast years change.
- The `disclaimer` text change is visible to any API client.
