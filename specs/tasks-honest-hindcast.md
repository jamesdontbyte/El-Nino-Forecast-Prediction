# Tasks: Honest Hindcast for Layers 2 and 3

**Status:** all eight tasks built 2026-11-28. Plan: `specs/honest-hindcast.md`.

After each task: ruff and pytest from `backend/`, the front-end type check, lint and build, start the server and confirm `/health` is ok. Report any failing check. Then commit.

1. **Per-year models.** In `backend/app/layer2/train.py`, fit the chosen rain and yield models for each year 2002-2025 on rows up to Y-1, and save `saved_models/layer2_hindcast/<year>.joblib`. Add the hindcast years to `layer2_models.json`. Test on a hand-made table: the fit for Y sees no row with year Y or later. Measure the train time.
2. **Use them in the back end.** Add `load_layer2_models(hindcast_year)` and use it in `impact.load_impact`, `map_output.load_map_views` and `simulate.simulate`. Move the first year to 2002 ("No honest crop hindcast before 2002"). Add the `training` field to `/api/impact` and `/api/simulate`. Update the replay note (in-sample). Tests: `training` set in hindcast and null live, 2001 gives 422, a missing year file gives 503. Measure the simulation time (must stay about 1.4 to 1.7 s).
3. **Front end.** New `HindcastNote`: one main line with the training years, the 2009-2016 line in a collapsible "More details" part, and the Layer 3 "only partly a hindcast" line visible on the Simulation section. The 2002 limit wherever 1997 is checked. Browser check: a year from 1960 to 2001 still shows Layer 1 normally, and the Layer 2/3 422 message appears once.
4. **Before-and-after report.** `python -m app.layer2.hindcast_accuracy` writes `notebooks/layer2_hindcast_accuracy.md` with old and new errors for every year 2002-2025.
5. **Specs.** Update `specs/layer2-impact.md` section 12, `specs/layer3-simulation.md` sections 6, 11 and 12, `specs/requirements.md` section 4, `specs/frontend.md` if it quotes the old note, and the train time in `CLAUDE.md`. Set the status lines here and in `specs/honest-hindcast.md` to built.
6. **Baseline comparison (built 2026-11-28).** Split into all, dry and other rows. Plan: `specs/honest-hindcast.md` section 10. Add the yield baselines (No change, Last year) and the rain baselines (Normal, Last year) to `python -m app.layer2.hindcast_accuracy`, scored on the same rows as the new models, with a plain verdict per baseline. Test the Last year baseline on a hand-made table. Do not change the models.
7. **Diagnostic plan (built 2026-11-28).** Section 11 of `specs/honest-hindcast.md`.
8. **Yield diagnostic (built 2026-11-28).** `python -m app.layer2.yield_diagnostic` writes `notebooks/yield_diagnostic.md` with the four experiments, the win/tie/loss rule, years won, mean and median yearly difference. Tests for the shortfall input and the palay split. Record the results in section 11. No model or app change.
