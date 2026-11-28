# Third yield diagnostic

Made by `python -m app.layer2.yield_checks_3` (backend/). Do not edit by hand. Plan: `specs/honest-hindcast.md`
section 13. Report only: no model, saved file or app response was changed.

Same honest window and rows as `notebooks/yield_diagnostic.md`: anything fitted or ranked for year Y used only
years up to Y-1. Main rows are Q2-Q3 with the app's hindcast ONI (18326 rows); all quarters use observed inputs
(38038 rows); dry rows had observed rain of 80% of normal or less. Errors are in yield change %.

**Result rule for this report only (decided 2026-11-28):** for each year, the difference is 0%'s MAE minus the
model's MAE (positive = the model was better), and the mean and median are over years (each year counts once). A
mean difference under 0.3 points is always a **tie**, whatever the share of years won. Only a mean difference
of 0.3 points or more is a **win** (model better) or a **loss**. The earlier reports keep their own rule.

## Answer

Wins against 0%: current, observed inputs (all quarters, severe). The severe-drought win is +0.3002 points, just at the line, in 4 of 8 years, and comes from one year: without 2010 it is -0.24, a tie.

## 1. Severe drought only (observed rain 40% of normal or less)

Scored on the all-quarters rows: the main rows have too few severe rows. Years with fewer than 30 severe
rows are too few to judge and left out of the verdict (8 years judged: 2003, 2010, 2014, 2015, 2016, 2019, 2020, 2024).
The shortfall line is the one of section 11 (threshold 80). The past severe quarters average is the mean
actual change of the same crop's past quarters at 40% or less (years up to Y-1), 0% if there are none.

| Year | Severe main rows | Severe all-quarter rows | Judged |
|---|---|---|---|
| 2002 | 0 | 5 | too few to judge |
| 2003 | 0 | 52 | judged |
| 2004 | 0 | 5 | too few to judge |
| 2005 | 0 | 26 | too few to judge |
| 2006 | 0 | 0 | too few to judge |
| 2007 | 0 | 0 | too few to judge |
| 2008 | 0 | 0 | too few to judge |
| 2009 | 0 | 0 | too few to judge |
| 2010 | 12 | 35 | judged |
| 2011 | 0 | 0 | too few to judge |
| 2012 | 0 | 0 | too few to judge |
| 2013 | 0 | 0 | too few to judge |
| 2014 | 0 | 43 | judged |
| 2015 | 0 | 33 | judged |
| 2016 | 0 | 207 | judged |
| 2017 | 0 | 0 | too few to judge |
| 2018 | 0 | 0 | too few to judge |
| 2019 | 0 | 116 | judged |
| 2020 | 0 | 31 | judged |
| 2021 | 0 | 0 | too few to judge |
| 2022 | 0 | 0 | too few to judge |
| 2023 | 0 | 0 | too few to judge |
| 2024 | 0 | 44 | judged |
| 2025 | 0 | 0 | too few to judge |

- current, observed inputs (all quarters rows, severe): **win** against 0%, +0.30 points (+2.7%), better in 4 of 8 years.
- shortfall, observed inputs (all quarters rows, severe): **loss** against 0%, -0.77 points (-7.0%), better in 3 of 8 years.
- past severe quarters average (all quarters rows, severe): **loss** against 0%, -1.37 points (-12.4%), better in 2 of 8 years.

| Model | Rows | Group | Rows | Years | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current, observed inputs | all quarters | severe | 561 | 8 | 10.76 | 11.06 | 4 of 8 | +0.30 | -0.00 | +2.7% | **win** |
| shortfall, observed inputs | all quarters | severe | 561 | 8 | 11.84 | 11.06 | 3 of 8 | -0.77 | -0.37 | -7.0% | **loss** |
| past severe quarters average | all quarters | severe | 561 | 8 | 12.43 | 11.06 | 2 of 8 | -1.37 | -2.42 | -12.4% | **loss** |

**Difference per judged year** (0%'s MAE minus the model's MAE, positive = model better). Each year counts once in
the mean, so one year can decide the result:

| Year | Rows | current, observed inputs | shortfall, observed inputs | past severe quarters average |
|---|---|---|---|---|
| 2003 | 52 | -1.56 | +0.48 | -4.89 |
| 2010 | 35 | +4.10 | -3.09 | +5.85 |
| 2014 | 43 | -1.06 | -2.86 | -3.46 |
| 2015 | 33 | +0.09 | -0.69 | -4.31 |
| 2016 | 207 | +1.26 | +0.37 | +1.00 |
| 2019 | 116 | +0.32 | -0.67 | -0.17 |
| 2020 | 31 | -0.10 | +0.34 | -3.58 |
| 2024 | 44 | -0.66 | -0.08 | -1.38 |

- current, observed inputs: mean without its best year (2010, +4.10) is -0.24 points, a **tie**.
- shortfall, observed inputs: mean without its best year (2003, +0.48) is -0.95 points, a **loss**.
- past severe quarters average: mean without its best year (2010, +5.85) is -2.40 points, a **loss**.

## 2. Big producers

For each crop and year Y, the provinces in the top third (rounded up) by mean yearly planted area over the years
before Y.

- current, predicted rain, big producers (main rows, all): **tie** against 0%, -0.08 points (-0.7%), better in 10 of 24 years.
- current, predicted rain, big producers (main rows, dry): **tie** against 0%, +0.01 points (+0.1%), better in 13 of 20 years.
- current, observed rain, big producers (main rows, all): **tie** against 0%, -0.04 points (-0.4%), better in 10 of 24 years.
- current, observed rain, big producers (main rows, dry): **tie** against 0%, +0.07 points (+0.7%), better in 12 of 20 years.
- current, observed inputs, big producers (all quarters rows, all): **tie** against 0%, -0.07 points (-0.6%), better in 9 of 24 years.
- current, observed inputs, big producers (all quarters rows, dry): **tie** against 0%, +0.18 points (+1.7%), better in 12 of 23 years.

| Model | Rows | Group | Rows | Years | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| current, predicted rain, big producers | main | all | 6780 | 24 | 11.40 | 11.32 | 10 of 24 | -0.08 | -0.09 | -0.7% | **tie** |
| current, predicted rain, big producers | main | dry | 1043 | 20 | 10.96 | 10.97 | 13 of 20 | +0.01 | +0.27 | +0.1% | **tie** |
| current, predicted rain, big producers | main | other | 5737 | 24 | 11.34 | 11.25 | 9 of 24 | -0.10 | -0.20 | -0.8% | **tie** |
| current, observed rain, big producers | main | all | 6780 | 24 | 11.36 | 11.32 | 10 of 24 | -0.04 | -0.05 | -0.4% | **tie** |
| current, observed rain, big producers | main | dry | 1043 | 20 | 10.89 | 10.97 | 12 of 20 | +0.07 | +0.10 | +0.7% | **tie** |
| current, observed rain, big producers | main | other | 5737 | 24 | 11.31 | 11.25 | 10 of 24 | -0.06 | -0.11 | -0.6% | **tie** |
| current, observed inputs, big producers | all quarters | all | 13858 | 24 | 11.15 | 11.09 | 9 of 24 | -0.07 | -0.09 | -0.6% | **tie** |
| current, observed inputs, big producers | all quarters | dry | 3282 | 23 | 10.54 | 10.73 | 12 of 23 | +0.18 | +0.13 | +1.7% | **tie** |
| current, observed inputs, big producers | all quarters | other | 10576 | 24 | 11.11 | 10.99 | 10 of 24 | -0.12 | -0.09 | -1.1% | **tie** |

**Area-weighted MAE, all provinces, per crop.** Planted area (`area_ha`) is in every row. Each row is weighted by
its own planted area. Given per crop, because Palay is the total of Irrigated and Rainfed Palay and Corn of White and
Yellow Corn, so a pooled weight would count the same land twice.

| Model | Rows | Group | Rows | Years | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Corn, predicted rain, area-weighted | main | all | 3424 | 24 | 11.88 | 11.83 | 11 of 24 | -0.05 | -0.02 | -0.4% | **tie** |
| Corn, observed rain, area-weighted | main | all | 3424 | 24 | 11.88 | 11.83 | 8 of 24 | -0.06 | -0.06 | -0.5% | **tie** |
| Corn, observed inputs, area-weighted | all quarters | all | 6845 | 24 | 11.67 | 11.70 | 12 of 24 | +0.02 | +0.01 | +0.2% | **tie** |
| Irrigated Palay, predicted rain, area-weighted | main | all | 3512 | 24 | 7.11 | 6.64 | 8 of 24 | -0.47 | -0.18 | -7.1% | **loss** |
| Irrigated Palay, observed rain, area-weighted | main | all | 3512 | 24 | 7.04 | 6.64 | 9 of 24 | -0.40 | -0.11 | -6.1% | **loss** |
| Irrigated Palay, observed inputs, area-weighted | all quarters | all | 7139 | 24 | 7.45 | 7.12 | 8 of 24 | -0.33 | -0.27 | -4.6% | **loss** |
| Palay, predicted rain, area-weighted | main | all | 3591 | 24 | 7.66 | 7.21 | 7 of 24 | -0.45 | -0.16 | -6.2% | **loss** |
| Palay, observed rain, area-weighted | main | all | 3591 | 24 | 7.60 | 7.21 | 7 of 24 | -0.39 | -0.16 | -5.4% | **loss** |
| Palay, observed inputs, area-weighted | all quarters | all | 7228 | 24 | 7.83 | 7.57 | 8 of 24 | -0.26 | -0.25 | -3.4% | **tie** |
| Rainfed Palay, predicted rain, area-weighted | main | all | 2026 | 24 | 10.23 | 10.05 | 9 of 24 | -0.18 | -0.16 | -1.8% | **tie** |
| Rainfed Palay, observed rain, area-weighted | main | all | 2026 | 24 | 10.20 | 10.05 | 6 of 24 | -0.15 | -0.08 | -1.5% | **tie** |
| Rainfed Palay, observed inputs, area-weighted | all quarters | all | 5121 | 24 | 10.19 | 10.18 | 12 of 24 | -0.01 | -0.01 | -0.1% | **tie** |
| White Corn, predicted rain, area-weighted | main | all | 3213 | 24 | 14.26 | 14.03 | 9 of 24 | -0.23 | -0.08 | -1.7% | **tie** |
| White Corn, observed rain, area-weighted | main | all | 3213 | 24 | 14.25 | 14.03 | 8 of 24 | -0.23 | -0.12 | -1.6% | **tie** |
| White Corn, observed inputs, area-weighted | all quarters | all | 6442 | 24 | 14.46 | 14.29 | 9 of 24 | -0.17 | -0.09 | -1.2% | **tie** |
| Yellow Corn, predicted rain, area-weighted | main | all | 2560 | 24 | 10.49 | 10.48 | 12 of 24 | -0.01 | +0.01 | -0.1% | **tie** |
| Yellow Corn, observed rain, area-weighted | main | all | 2560 | 24 | 10.53 | 10.48 | 12 of 24 | -0.05 | +0.01 | -0.5% | **tie** |
| Yellow Corn, observed inputs, area-weighted | all quarters | all | 5263 | 24 | 9.97 | 10.03 | 13 of 24 | +0.06 | +0.02 | +0.6% | **tie** |

## 3. Longer lags (observed rain only)

One fixed line without intercept on observed rain for this quarter and 1, 2 and 3 quarters earlier (each minus
100), plus ONI for this and last quarter, fitted per year on rows up to Y-1. Main rows keep the hindcast ONI.

- lags 0-3, observed rain (main rows, all): **tie** against 0%, -0.04 points (-0.3%), better in 12 of 24 years.
- lags 0-3, observed rain (main rows, dry): **tie** against 0%, -0.21 points (-1.7%), better in 10 of 22 years.
- lags 0-3, observed rain (all quarters rows, all): **tie** against 0%, -0.13 points (-1.0%), better in 10 of 24 years.
- lags 0-3, observed rain (all quarters rows, dry): **tie** against 0%, -0.20 points (-1.7%), better in 11 of 23 years.

| Model | Rows | Group | Rows | Years | Model MAE | 0% MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lags 0-3, observed rain | main | all | 18326 | 24 | 12.38 | 12.34 | 12 of 24 | -0.04 | -0.04 | -0.3% | **tie** |
| lags 0-3, observed rain | main | dry | 3222 | 22 | 12.60 | 12.39 | 10 of 22 | -0.21 | -0.06 | -1.7% | **tie** |
| lags 0-3, observed rain | all quarters | all | 38038 | 24 | 12.29 | 12.16 | 10 of 24 | -0.13 | -0.07 | -1.0% | **tie** |
| lags 0-3, observed rain | all quarters | dry | 9522 | 23 | 12.11 | 11.92 | 11 of 23 | -0.20 | -0.07 | -1.7% | **tie** |

## 4. Crop overlap in the earlier reports

The main rows (the rows of `layer2_hindcast_accuracy`, `yield_diagnostic` and `yield_checks`) include both total
crops and their parts:
- Palay rows: 3591, of which 3582 have at least one of its parts (Irrigated Palay, Rainfed Palay) for the same province, year and quarter.
- Corn rows: 3424, of which 3400 have at least one of its parts (White Corn, Yellow Corn) for the same province, year and quarter.

The main 0% comparison for the current model (predicted rain), again without the totals and with only the totals.
The old rule is the one of sections 11 and 12; the new rule is the one of this report. The earlier reports are
not changed.

| Rows | Group | Rows | Years won | Mean diff | Old rule | New rule |
|---|---|---|---|---|---|---|
| all crops (as in the earlier reports) | all | 18326 | 6 of 24 | -0.14 | loss | tie |
| all crops (as in the earlier reports) | dry | 3222 | 9 of 22 | -0.22 | loss | tie |
| totals removed | all | 11311 | 7 of 24 | -0.13 | loss | tie |
| totals removed | dry | 1965 | 8 of 22 | -0.25 | loss | tie |
| totals only | all | 7015 | 6 of 24 | -0.16 | loss | tie |
| totals only | dry | 1257 | 11 of 22 | -0.19 | tie | tie |

Verdicts that differ from the all-crops rows: totals only, dry.

Limits: severe drought is rare (8 judged years), so check 1 is noisy. Nothing here was used to choose a
model; any change must be chosen on the validation years (2009 to 2016), not on these results.
