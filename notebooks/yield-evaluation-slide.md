# Does the yield model beat "no change"?

| Setting (rows) | Model MAE | "No change" MAE | Mean difference | Years better | Result |
|---|---|---|---|---|---|
| App model, predicted rain (Q2-Q3, all rows) | -* | -* | -0.14 | 6 of 24 | tie |
| App model, predicted rain (Q2-Q3, dry rows) | -* | -* | -0.22 | 9 of 22 | tie |
| Big producers, predicted rain (Q2-Q3, all rows) | 11.40 | 11.32 | -0.08 | 10 of 24 | tie |
| Rain lags 0-3 quarters, observed rain (all quarters) | 12.29 | 12.16 | -0.13 | 10 of 24 | tie |
| Severe drought, rain 40% or less, observed rain (8 years) | 10.76 | 11.06 | +0.30 | 4 of 8 | win |
| Severe drought, shortfall input (8 years) | 11.84 | 11.06 | -0.77 | 3 of 8 | loss |

Errors are in yield change percentage points. Difference = "no change" MAE minus model MAE (positive = model better), averaged over years 2002-2025, each model trained only on years before the one it predicts.

**Rule:** a mean difference under 0.3 points is a tie, whatever the share of years won.

**2010 caveat:** the only win (+0.3002) comes from one year. 2010 alone gives +4.10; without 2010 the mean is -0.24, a tie.

**Conclusion:** rain and ONI do not explain province yield change well enough to beat "no change", so the app shows its yield numbers with a low-confidence caveat.

\* All numbers come from `notebooks/yield_checks_3.md`. Its table for the app model (section 4) gives only the mean difference and the years better, not the MAE values, so those cells are left empty rather than filled from another report.
