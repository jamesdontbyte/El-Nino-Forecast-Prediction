# Second yield diagnostic

Made by `python -m app.layer2.yield_checks` (backend/). Do not edit by hand. Plan: `specs/honest-hindcast.md`
section 12. Report only: no model, `features.normal_yield` or app response was changed.

Same rows, groups, honest window and rule as `notebooks/yield_diagnostic.md`: main rows are Q2-Q3 with the
app's hindcast ONI (18326 rows); all quarters use observed inputs (38038 rows); dry rows had observed
rain of 80% of normal or less. Anything fitted for year Y used only years up to Y-1. For each year,
the difference is 0%'s MAE minus the model's MAE (positive = the model was better). A **tie** is a mean
difference under 0.3 points with 42% to 58% of the years won (10 to 14 of 24);
otherwise a **win** or a **loss** by the sign of the mean difference.

## 1. Within-year skill

**This is a diagnostic of which provinces are hit harder, not a forecast:** the national mean is not known in
advance. For each crop, year and quarter, the national mean over that crop's provinces is subtracted from the
actual and, separately, from the predicted values. 0% then means "every province moves like its crop's national
mean". The last model row uses the mean over all crops instead, to show whether that choice matters. The
correlation is Pearson's, over the group's rows; the last column counts the years where it was above 0.

- current, predicted rain (the app) (main rows, all): **loss** against 0%, -0.02 points (-0.1%), better in 6 of 24 years.
- current, predicted rain (the app) (main rows, dry): **tie** against 0%, -0.04 points (-0.3%), better in 10 of 22 years.
- current, observed rain (main rows, all): **tie** against 0%, -0.01 points (-0.1%), better in 11 of 24 years.
- current, observed rain (main rows, dry): **loss** against 0%, -0.11 points (-0.9%), better in 9 of 22 years.
- current, observed inputs (all quarters rows, all): **tie** against 0%, -0.01 points (-0.1%), better in 13 of 24 years.
- current, observed inputs (all quarters rows, dry): **loss** against 0%, -0.04 points (-0.4%), better in 7 of 23 years.
- current, predicted rain, mean over all crops (main rows, all): **loss** against 0%, -0.02 points (-0.2%), better in 6 of 24 years.
- current, predicted rain, mean over all crops (main rows, dry): **loss** against 0%, -0.07 points (-0.5%), better in 9 of 21 years.

| Model | Rows | Group | Rows | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result | Correlation | Years with correlation above 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| current, predicted rain (the app) | main | all | 18326 | 11.91 | 11.89 | 6 of 24 | -0.02 | -0.00 | -0.1% | **loss** | -0.03 | 10 of 24 |
| current, predicted rain (the app) | main | dry | 3222 | 12.10 | 12.07 | 10 of 22 | -0.04 | -0.00 | -0.3% | **tie** | -0.05 | 7 of 22 |
| current, predicted rain (the app) | main | other | 15104 | 11.89 | 11.87 | 7 of 24 | -0.02 | -0.01 | -0.2% | **loss** | -0.03 | 9 of 24 |
| current, observed rain | main | all | 18326 | 11.90 | 11.89 | 11 of 24 | -0.01 | -0.01 | -0.1% | **tie** | -0.00 | 12 of 24 |
| current, observed rain | main | dry | 3222 | 12.17 | 12.07 | 9 of 22 | -0.11 | -0.02 | -0.9% | **loss** | -0.05 | 7 of 22 |
| current, observed rain | main | other | 15104 | 11.88 | 11.87 | 14 of 24 | -0.00 | +0.01 | -0.0% | **tie** | +0.00 | 14 of 24 |
| current, observed inputs | all quarters | all | 38038 | 11.74 | 11.73 | 13 of 24 | -0.01 | +0.00 | -0.1% | **tie** | +0.01 | 14 of 24 |
| current, observed inputs | all quarters | dry | 9522 | 11.50 | 11.46 | 7 of 23 | -0.04 | -0.03 | -0.4% | **loss** | -0.01 | 10 of 23 |
| current, observed inputs | all quarters | other | 28516 | 11.83 | 11.83 | 16 of 24 | -0.00 | +0.01 | -0.0% | **loss** | +0.01 | 16 of 24 |
| current, predicted rain, mean over all crops | main | all | 18326 | 12.05 | 12.03 | 6 of 24 | -0.02 | -0.01 | -0.2% | **loss** | -0.03 | 9 of 24 |
| current, predicted rain, mean over all crops | main | dry | 3222 | 12.19 | 12.13 | 9 of 22 | -0.07 | -0.00 | -0.5% | **loss** | -0.05 | 8 of 21 |
| current, predicted rain, mean over all crops | main | other | 15104 | 12.04 | 12.03 | 6 of 24 | -0.02 | -0.01 | -0.2% | **loss** | -0.03 | 7 of 24 |

## 2. Past dry quarters average

A dry quarter gets the mean actual yield change of past dry quarters (observed rain 80% or less, any
quarter, years up to Y-1) of the same crop ("crop mean"), or of the same province and crop when it has at least
5 of them ("province mean", else the crop mean). Other quarters get 0%. A quarter is flagged dry by the
app's predicted rain or by observed rain. With observed rain the other rows predict 0%, so they equal the baseline
by construction; only all and dry rows are shown.

**Rows flagged dry per year (main rows):**

| Year | Rows | Dry by observed rain | Dry by predicted rain | Both |
|---|---|---|---|---|
| 2002 | 607 | 151 | 0 | 0 |
| 2003 | 625 | 55 | 0 | 0 |
| 2004 | 647 | 255 | 0 | 0 |
| 2005 | 705 | 200 | 0 | 0 |
| 2006 | 717 | 99 | 0 | 0 |
| 2007 | 721 | 63 | 0 | 0 |
| 2008 | 722 | 11 | 0 | 0 |
| 2009 | 731 | 13 | 0 | 0 |
| 2010 | 756 | 278 | 350 | 200 |
| 2011 | 759 | 9 | 0 | 0 |
| 2012 | 764 | 11 | 0 | 0 |
| 2013 | 786 | 0 | 0 | 0 |
| 2014 | 793 | 122 | 0 | 0 |
| 2015 | 796 | 539 | 380 | 330 |
| 2016 | 804 | 231 | 381 | 160 |
| 2017 | 807 | 56 | 0 | 0 |
| 2018 | 802 | 117 | 0 | 0 |
| 2019 | 807 | 315 | 388 | 180 |
| 2020 | 807 | 190 | 355 | 48 |
| 2021 | 812 | 177 | 0 | 0 |
| 2022 | 835 | 28 | 0 | 0 |
| 2023 | 841 | 60 | 0 | 0 |
| 2024 | 841 | 242 | 383 | 239 |
| 2025 | 841 | 0 | 0 | 0 |
| Total | 18326 | 3222 | 2237 | 1157 |

Predicted rain flags 2237 rows dry against 3222 by observed rain, enough to judge both versions by count. But predicted rain flags rows only in 6 of 24 years (2010, 2015, 2016, 2019, 2020, 2024), and nearly all rows in those years: in every other year the predicted-rain version equals 0% exactly, so it cannot win those years.

- crop mean, flagged by predicted rain (main rows, all): **loss** against 0%, -0.14 points (-1.1%), better in 0 of 24 years.
- crop mean, flagged by predicted rain (main rows, dry): **loss** against 0%, -0.21 points (-1.7%), better in 0 of 22 years.
- province mean, flagged by predicted rain (main rows, all): **loss** against 0%, -0.19 points (-1.5%), better in 0 of 24 years.
- province mean, flagged by predicted rain (main rows, dry): **loss** against 0%, -0.32 points (-2.6%), better in 0 of 22 years.
- crop mean, flagged by observed rain (main rows, all): **loss** against 0%, -0.07 points (-0.5%), better in 6 of 24 years.
- crop mean, flagged by observed rain (main rows, dry): **loss** against 0%, -0.31 points (-2.5%), better in 6 of 22 years.
- province mean, flagged by observed rain (main rows, all): **loss** against 0%, -0.25 points (-2.0%), better in 3 of 24 years.
- province mean, flagged by observed rain (main rows, dry): **loss** against 0%, -1.28 points (-10.4%), better in 3 of 22 years.
- crop mean, flagged by observed rain (all quarters rows, all): **loss** against 0%, -0.12 points (-1.0%), better in 5 of 24 years.
- crop mean, flagged by observed rain (all quarters rows, dry): **loss** against 0%, -0.50 points (-4.2%), better in 5 of 23 years.
- province mean, flagged by observed rain (all quarters rows, all): **loss** against 0%, -0.38 points (-3.2%), better in 2 of 24 years.
- province mean, flagged by observed rain (all quarters rows, dry): **loss** against 0%, -1.37 points (-11.5%), better in 2 of 23 years.

| Model | Rows | Group | Rows | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| crop mean, flagged by predicted rain | main | all | 18326 | 12.48 | 12.34 | 0 of 24 | -0.14 | +0.00 | -1.1% | **loss** |
| crop mean, flagged by predicted rain | main | dry | 3222 | 12.60 | 12.39 | 0 of 22 | -0.21 | +0.00 | -1.7% | **loss** |
| province mean, flagged by predicted rain | main | all | 18326 | 12.53 | 12.34 | 0 of 24 | -0.19 | +0.00 | -1.5% | **loss** |
| province mean, flagged by predicted rain | main | dry | 3222 | 12.71 | 12.39 | 0 of 22 | -0.32 | +0.00 | -2.6% | **loss** |
| crop mean, flagged by observed rain | main | all | 18326 | 12.41 | 12.34 | 6 of 24 | -0.07 | -0.02 | -0.5% | **loss** |
| crop mean, flagged by observed rain | main | dry | 3222 | 12.70 | 12.39 | 6 of 22 | -0.31 | -0.32 | -2.5% | **loss** |
| province mean, flagged by observed rain | main | all | 18326 | 12.59 | 12.34 | 3 of 24 | -0.25 | -0.09 | -2.0% | **loss** |
| province mean, flagged by observed rain | main | dry | 3222 | 13.67 | 12.39 | 3 of 22 | -1.28 | -1.12 | -10.4% | **loss** |
| crop mean, flagged by observed rain | all quarters | all | 38038 | 12.28 | 12.16 | 5 of 24 | -0.12 | -0.03 | -1.0% | **loss** |
| crop mean, flagged by observed rain | all quarters | dry | 9522 | 12.41 | 11.92 | 5 of 23 | -0.50 | -0.36 | -4.2% | **loss** |
| province mean, flagged by observed rain | all quarters | all | 38038 | 12.55 | 12.16 | 2 of 24 | -0.38 | -0.24 | -3.2% | **loss** |
| province mean, flagged by observed rain | all quarters | dry | 9522 | 13.29 | 11.92 | 2 of 23 | -1.37 | -0.99 | -11.5% | **loss** |

## 3. Normal-yield check

National mean yield departure per year (all provinces and crops, equal weight per row), against the current
normal (a line through the 10 years before) and, as a check only, a line through the 5 years before. Same rows:
every yield row 2002-2025 with both normals, and the main rows among them. The 0% MAE is the mean absolute
departure: how far a year's rows are from their normal. No model was refitted on the 5-year target.

| Year | Rows | All rows, 10-year | All rows, 5-year | Main rows, 10-year | Main rows, 5-year | 0% MAE, 10-year | 0% MAE, 5-year |
|---|---|---|---|---|---|---|---|
| 2002 | 1280 | +7.05 | +3.09 | +3.79 | +1.55 | 14.87 | 12.81 |
| 2003 | 1318 | +6.80 | -0.25 | +4.15 | +0.03 | 15.92 | 13.69 |
| 2004 | 1439 | +9.36 | +6.32 | +8.83 | +8.19 | 14.63 | 13.39 |
| 2005 | 1476 | +8.13 | +4.86 | +9.16 | +6.75 | 15.48 | 13.90 |
| 2006 | 1494 | +7.98 | +4.54 | +10.81 | +6.84 | 14.22 | 13.02 |
| 2007 | 1497 | +5.79 | +2.40 | +7.35 | +1.73 | 12.84 | 11.87 |
| 2008 | 1508 | +1.14 | -0.95 | +1.35 | -2.69 | 11.96 | 13.16 |
| 2009 | 1559 | -3.55 | -4.39 | -1.54 | -3.13 | 12.58 | 12.92 |
| 2010 | 1550 | -8.34 | -4.97 | -9.55 | -7.46 | 14.12 | 15.49 |
| 2011 | 1559 | -3.99 | +4.01 | -4.54 | +3.83 | 12.28 | 13.62 |
| 2012 | 1611 | -1.17 | +7.92 | -2.52 | +7.28 | 10.92 | 13.72 |
| 2013 | 1624 | +0.43 | +5.57 | -0.52 | +5.67 | 10.53 | 11.39 |
| 2014 | 1637 | +2.09 | +2.06 | +0.70 | +1.93 | 11.01 | 10.10 |
| 2015 | 1656 | -0.41 | -3.04 | -1.53 | -3.78 | 10.83 | 10.81 |
| 2016 | 1659 | -1.86 | -3.04 | -1.97 | -2.56 | 11.90 | 11.68 |
| 2017 | 1658 | +5.05 | +7.58 | +6.47 | +9.65 | 11.65 | 14.59 |
| 2018 | 1656 | +3.66 | +4.68 | +4.79 | +5.64 | 12.21 | 12.17 |
| 2019 | 1662 | -1.15 | -0.68 | -1.50 | -2.42 | 11.73 | 11.11 |
| 2020 | 1672 | +0.54 | +1.29 | +2.66 | +3.10 | 10.18 | 11.01 |
| 2021 | 1695 | +1.47 | +1.08 | +2.30 | +1.21 | 10.46 | 10.67 |
| 2022 | 1703 | +0.38 | +1.34 | +0.31 | +0.75 | 9.96 | 10.36 |
| 2023 | 1707 | -0.02 | +1.09 | -1.22 | -0.38 | 10.21 | 10.68 |
| 2024 | 1711 | -2.78 | -2.02 | -4.33 | -3.27 | 10.64 | 11.15 |
| 2025 | 1707 | +1.46 | +4.79 | +1.29 | +6.44 | 10.72 | 11.39 |
| Mean |  | +1.59 | +1.80 | +1.45 | +1.87 | 12.16 | 12.28 |

Rule (decided): the early years are **biased positive** when at least 5 of the 6 years 2002-2007 are above 0 and
their mean is at least 2 points above the 2008-2025 mean.

- All rows, 10-year normal: 6 of 6 early years above 0; early mean +7.52, 2008-2025 mean -0.39, gap +7.91 points. **Biased positive** by the rule.
- All rows, 5-year normal: 5 of 6 early years above 0; early mean +3.49, 2008-2025 mean +1.24, gap +2.25 points. **Biased positive** by the rule.
- Main rows, 10-year normal: 6 of 6 early years above 0; early mean +7.35, 2008-2025 mean -0.52, gap +7.87 points. **Biased positive** by the rule.
- Main rows, 5-year normal: 6 of 6 early years above 0; early mean +4.18, 2008-2025 mean +1.10, gap +3.08 points. **Biased positive** by the rule.

Limits: dry rows are few in some years, so dry results are noisy. Nothing here was used to choose a model; any
change must be chosen on the validation years (2009 to 2016), not on these results.
