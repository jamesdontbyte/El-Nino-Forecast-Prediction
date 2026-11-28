# Yield model diagnostic

Made by `python -m app.layer2.yield_diagnostic` (backend/). Do not edit by hand. Plan:
`specs/honest-hindcast.md` section 11. Report only: no model or app response was changed.

Every model is fitted per hindcast year Y (2002 to 2025) only on yield rows up to Y-1,
with fixed settings (a line without intercept, as the current model). Errors are in yield change %.

- **Main rows** (18326): the rows of the baseline comparison in `notebooks/layer2_hindcast_accuracy.md`
  (Q2 and Q3, the app's hindcast ONI from March).
- **All quarters** (38038): every yield row of Y (Q1 to Q4) with observed rain and observed ONI.
  This is not a hindcast (no forecast covers Q4 and Q1 from March); it tests the rain-to-yield link where
  El Niño damage mostly shows.
- **Groups:** dry rows had observed rain of 80% of normal or less; other rows are the rest.

**How results are judged (decided rule).** For each year, the difference is the other model's MAE minus this
model's MAE, so a positive difference means this model was better. Years won counts the years with a positive
difference. The mean and median are over years, so each year counts once. A result is a **tie** when the mean
difference is under 0.3 points and the years won are between 10 and 14 of 24 (for a group with fewer years,
the same share: 42% to 58% of its years). Otherwise it is a **win** if the mean
difference is positive and a **loss** if it is negative.

## Headline

No experiment beats 0% in any group.

## 1. Observed rain instead of predicted rain

- current, observed rain (main rows, all): **loss** against 0%, -0.09 points (-0.7%), better in 8 of 24 years.
- current, observed rain (main rows, dry): **tie** against 0%, -0.29 points (-2.3%), better in 10 of 22 years.
- current, predicted rain (the app) (main rows, all): **loss** against 0%, -0.14 points (-1.2%), better in 6 of 24 years.
- current, predicted rain (the app) (main rows, dry): **loss** against 0%, -0.22 points (-1.8%), better in 9 of 22 years.
- current, observed inputs (all quarters rows, all): **loss** against 0%, -0.12 points (-1.0%), better in 8 of 24 years.
- current, observed inputs (all quarters rows, dry): **loss** against 0%, -0.14 points (-1.1%), better in 8 of 23 years.

| Rows | Model | Against | Group | Rows | Years | Model MAE | Other MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | current, observed rain | 0% | all | 18326 | 24 | 12.43 | 12.34 | 8 of 24 | -0.09 | -0.08 | -0.7% | **loss** |
| main | current, observed rain | 0% | dry | 3222 | 22 | 12.68 | 12.39 | 10 of 22 | -0.29 | -0.13 | -2.3% | **tie** |
| main | current, observed rain | 0% | other | 15104 | 24 | 12.43 | 12.34 | 8 of 24 | -0.09 | -0.09 | -0.7% | **loss** |
| main | current, predicted rain (the app) | 0% | all | 18326 | 24 | 12.48 | 12.34 | 6 of 24 | -0.14 | -0.14 | -1.2% | **loss** |
| main | current, predicted rain (the app) | 0% | dry | 3222 | 22 | 12.61 | 12.39 | 9 of 22 | -0.22 | -0.06 | -1.8% | **loss** |
| main | current, predicted rain (the app) | 0% | other | 15104 | 24 | 12.49 | 12.34 | 7 of 24 | -0.15 | -0.18 | -1.2% | **loss** |
| main | current, observed rain | current, predicted rain | all | 18326 | 24 | 12.43 | 12.48 | 16 of 24 | +0.06 | +0.03 | +0.5% | **win** |
| main | current, observed rain | current, predicted rain | dry | 3222 | 22 | 12.68 | 12.61 | 8 of 22 | -0.07 | -0.03 | -0.5% | **loss** |
| main | current, observed rain | current, predicted rain | other | 15104 | 24 | 12.43 | 12.49 | 16 of 24 | +0.06 | +0.03 | +0.5% | **win** |
| all quarters | current, observed inputs | 0% | all | 38038 | 24 | 12.28 | 12.16 | 8 of 24 | -0.12 | -0.13 | -1.0% | **loss** |
| all quarters | current, observed inputs | 0% | dry | 9522 | 23 | 12.05 | 11.92 | 8 of 23 | -0.14 | -0.13 | -1.1% | **loss** |
| all quarters | current, observed inputs | 0% | other | 28516 | 24 | 12.36 | 12.21 | 8 of 24 | -0.15 | -0.12 | -1.3% | **loss** |

## 2. National means by year, and the El Niño quarters

Mean over all province and crop rows (main rows). Actual against the current model with predicted rain
(the app) and with observed rain.

| Year | Actual | Predicted (predicted rain) | Predicted (observed rain) |
|---|---|---|---|
| 2002 | +3.79 | -0.16 | -0.09 |
| 2003 | +4.15 | -2.53 | -2.79 |
| 2004 | +8.83 | -0.82 | -0.62 |
| 2005 | +9.16 | -1.72 | -1.40 |
| 2006 | +10.81 | +2.55 | +2.72 |
| 2007 | +7.35 | -0.43 | -0.07 |
| 2008 | +1.35 | +4.56 | +4.46 |
| 2009 | -1.54 | +1.99 | +0.37 |
| 2010 | -9.55 | -2.24 | -2.73 |
| 2011 | -4.54 | +2.79 | +2.07 |
| 2012 | -2.52 | +0.79 | +0.33 |
| 2013 | -0.52 | +1.24 | +0.28 |
| 2014 | +0.70 | +1.04 | +0.80 |
| 2015 | -1.53 | -1.41 | -1.14 |
| 2016 | -1.97 | -5.63 | -6.35 |
| 2017 | +6.47 | -0.62 | -1.16 |
| 2018 | +4.79 | +1.16 | +1.76 |
| 2019 | -1.50 | -2.03 | -2.09 |
| 2020 | +2.66 | -1.34 | -1.38 |
| 2021 | +2.30 | +1.66 | +2.12 |
| 2022 | +0.31 | +1.90 | +1.68 |
| 2023 | -1.22 | +0.66 | +0.50 |
| 2024 | -4.33 | -3.41 | -3.69 |
| 2025 | +1.29 | +0.42 | -0.16 |

**El Niño quarters among the main rows** (`quarter_phase`: 2 of 3 months inside an event). Fixed rules: the
direction is right when the predicted and actual means have the same sign, judged only when the actual is at
least 1 point away from 0; the size is roughly right when the prediction is between half and double the actual.
1998 is not shown: the hindcast years start in 2002.

| Quarter | Actual | 0% | Predicted (predicted rain) | direction | size | Predicted (observed rain) | direction | size |
|---|---|---|---|---|---|---|---|---|
| 2002 Q3 | +2.36 | +0.00 | -1.03 | wrong | wrong | -0.92 | wrong | wrong |
| 2004 Q3 | +7.63 | +0.00 | -0.27 | wrong | wrong | +0.22 | right | wrong |
| 2009 Q3 | -4.28 | +0.00 | +1.55 | wrong | wrong | -0.02 | right | wrong |
| 2015 Q2 | -3.91 | +0.00 | -0.65 | right | wrong | -0.49 | right | wrong |
| 2015 Q3 | +0.66 | +0.00 | -2.11 | too small to judge | too small to judge | -1.73 | too small to judge | too small to judge |
| 2016 Q2 | -8.30 | +0.00 | -7.85 | right | right | -8.72 | right | right |
| 2019 Q2 | -4.17 | +0.00 | -2.32 | right | right | -2.55 | right | right |
| 2023 Q3 | -3.92 | +0.00 | -0.13 | right | wrong | -0.29 | right | wrong |

- Current model, predicted rain: direction right in 4 of 7 El Niño quarters that could be judged; rough size right in 2 of 7.
- Current model, observed rain: direction right in 6 of 7 El Niño quarters that could be judged; rough size right in 2 of 7.

**El Niño quarters, all quarters** (observed inputs, including Q4 and Q1):

| Quarter | Actual | 0% | Current model | direction | size | Shortfall model | direction | size |
|---|---|---|---|---|---|---|---|---|
| 2002 Q3 | +2.07 | +0.00 | -0.47 | wrong | wrong | -0.22 | wrong | wrong |
| 2002 Q4 | +14.49 | +0.00 | -2.10 | wrong | wrong | -0.96 | wrong | wrong |
| 2003 Q1 | +7.49 | +0.00 | -5.77 | wrong | wrong | -2.83 | wrong | wrong |
| 2004 Q3 | +7.83 | +0.00 | +1.00 | right | wrong | +1.93 | right | wrong |
| 2004 Q4 | +7.96 | +0.00 | -0.95 | wrong | wrong | -0.09 | wrong | wrong |
| 2005 Q1 | +6.36 | +0.00 | -1.51 | wrong | wrong | +1.22 | right | wrong |
| 2006 Q4 | +0.53 | +0.00 | +0.26 | too small to judge | too small to judge | +0.24 | too small to judge | too small to judge |
| 2009 Q3 | -3.80 | +0.00 | -1.13 | right | wrong | +0.77 | wrong | wrong |
| 2009 Q4 | -9.95 | +0.00 | -1.56 | right | wrong | -0.51 | right | wrong |
| 2010 Q1 | -10.82 | +0.00 | -4.22 | right | wrong | -1.08 | right | wrong |
| 2014 Q4 | +6.79 | +0.00 | +0.40 | right | wrong | +1.25 | right | wrong |
| 2015 Q1 | +1.65 | +0.00 | -1.43 | wrong | wrong | +0.33 | right | wrong |
| 2015 Q2 | -4.00 | +0.00 | -0.04 | right | wrong | +0.53 | wrong | wrong |
| 2015 Q3 | +0.62 | +0.00 | -1.08 | too small to judge | too small to judge | -0.89 | too small to judge | too small to judge |
| 2015 Q4 | -0.20 | +0.00 | -4.15 | too small to judge | too small to judge | -2.40 | too small to judge | too small to judge |
| 2016 Q1 | -4.98 | +0.00 | -7.24 | right | right | -2.90 | right | right |
| 2016 Q2 | -8.03 | +0.00 | -9.25 | right | right | -7.69 | right | right |
| 2018 Q4 | +0.60 | +0.00 | +0.63 | too small to judge | too small to judge | +1.03 | too small to judge | too small to judge |
| 2019 Q1 | -2.39 | +0.00 | -1.57 | right | right | +0.20 | wrong | wrong |
| 2019 Q2 | -4.13 | +0.00 | -2.34 | right | right | -2.22 | right | right |
| 2019 Q4 | +0.68 | +0.00 | +0.11 | too small to judge | too small to judge | +0.07 | too small to judge | too small to judge |
| 2020 Q1 | -0.65 | +0.00 | -1.08 | too small to judge | too small to judge | -0.22 | too small to judge | too small to judge |
| 2023 Q3 | -3.91 | +0.00 | +0.01 | wrong | wrong | +0.09 | wrong | wrong |
| 2023 Q4 | +0.54 | +0.00 | -2.02 | too small to judge | too small to judge | -1.75 | too small to judge | too small to judge |
| 2024 Q1 | -1.47 | +0.00 | -4.82 | right | wrong | -3.74 | right | wrong |

- Current model: direction right in 11 of 18 El Niño quarters that could be judged; rough size right in 4 of 18.
- Shortfall model: direction right in 10 of 18 El Niño quarters that could be judged; rough size right in 3 of 18.

## 3. Rain shortfall input (non-zero only below 80% of normal)

- shortfall, predicted rain (main rows, all): **loss** against 0%, -0.25 points (-2.0%), better in 7 of 24 years.
- shortfall, predicted rain (main rows, dry): **loss** against 0%, -0.30 points (-2.4%), better in 9 of 22 years.
- shortfall, observed rain (main rows, all): **loss** against 0%, -0.23 points (-1.8%), better in 8 of 24 years.
- shortfall, observed rain (main rows, dry): **loss** against 0%, -0.37 points (-2.9%), better in 9 of 22 years.
- shortfall, observed inputs (all quarters rows, all): **loss** against 0%, -0.25 points (-2.1%), better in 5 of 24 years.
- shortfall, observed inputs (all quarters rows, dry): **loss** against 0%, -0.25 points (-2.1%), better in 8 of 23 years.

| Rows | Model | Against | Group | Rows | Years | Model MAE | Other MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | shortfall, predicted rain | 0% | all | 18326 | 24 | 12.59 | 12.34 | 7 of 24 | -0.25 | -0.09 | -2.0% | **loss** |
| main | shortfall, predicted rain | 0% | dry | 3222 | 22 | 12.69 | 12.39 | 9 of 22 | -0.30 | -0.14 | -2.4% | **loss** |
| main | shortfall, predicted rain | 0% | other | 15104 | 24 | 12.60 | 12.34 | 8 of 24 | -0.26 | -0.13 | -2.1% | **loss** |
| main | shortfall, predicted rain | current, predicted rain | all | 18326 | 24 | 12.59 | 12.48 | 14 of 24 | -0.10 | +0.01 | -0.8% | **tie** |
| main | shortfall, predicted rain | current, predicted rain | dry | 3222 | 22 | 12.69 | 12.61 | 8 of 22 | -0.08 | -0.02 | -0.6% | **loss** |
| main | shortfall, predicted rain | current, predicted rain | other | 15104 | 24 | 12.60 | 12.49 | 11 of 24 | -0.11 | -0.02 | -0.9% | **tie** |
| main | shortfall, observed rain | 0% | all | 18326 | 24 | 12.57 | 12.34 | 8 of 24 | -0.23 | -0.12 | -1.8% | **loss** |
| main | shortfall, observed rain | 0% | dry | 3222 | 22 | 12.75 | 12.39 | 9 of 22 | -0.37 | -0.16 | -2.9% | **loss** |
| main | shortfall, observed rain | 0% | other | 15104 | 24 | 12.56 | 12.34 | 8 of 24 | -0.22 | -0.13 | -1.8% | **loss** |
| main | shortfall, observed rain | current, observed rain | all | 18326 | 24 | 12.57 | 12.43 | 7 of 24 | -0.14 | -0.02 | -1.1% | **loss** |
| main | shortfall, observed rain | current, observed rain | dry | 3222 | 22 | 12.75 | 12.68 | 14 of 22 | -0.08 | +0.02 | -0.6% | **loss** |
| main | shortfall, observed rain | current, observed rain | other | 15104 | 24 | 12.56 | 12.43 | 10 of 24 | -0.14 | -0.01 | -1.1% | **tie** |
| all quarters | shortfall, observed inputs | 0% | all | 38038 | 24 | 12.41 | 12.16 | 5 of 24 | -0.25 | -0.15 | -2.1% | **loss** |
| all quarters | shortfall, observed inputs | 0% | dry | 9522 | 23 | 12.17 | 11.92 | 8 of 23 | -0.25 | -0.11 | -2.1% | **loss** |
| all quarters | shortfall, observed inputs | 0% | other | 28516 | 24 | 12.49 | 12.21 | 6 of 24 | -0.29 | -0.21 | -2.4% | **loss** |
| all quarters | shortfall, observed inputs | current, observed inputs | all | 38038 | 24 | 12.41 | 12.28 | 7 of 24 | -0.13 | -0.06 | -1.1% | **loss** |
| all quarters | shortfall, observed inputs | current, observed inputs | dry | 9522 | 23 | 12.17 | 12.05 | 11 of 23 | -0.11 | -0.01 | -0.9% | **tie** |
| all quarters | shortfall, observed inputs | current, observed inputs | other | 28516 | 24 | 12.49 | 12.36 | 7 of 24 | -0.13 | -0.04 | -1.1% | **loss** |

## 4. Irrigated and rainfed palay fitted separately

Each crop's own line is scored only on that crop's rows, against the current pooled model and 0% on the same rows.

- Irrigated Palay only, predicted rain (main rows, all): **loss** against 0%, -0.17 points (-2.1%), better in 7 of 24 years.
- Irrigated Palay only, predicted rain (main rows, dry): **tie** against 0%, -0.12 points (-1.4%), better in 10 of 22 years.
- Irrigated Palay only, observed rain (main rows, all): **loss** against 0%, -0.10 points (-1.3%), better in 8 of 24 years.
- Irrigated Palay only, observed rain (main rows, dry): **tie** against 0%, -0.20 points (-2.3%), better in 12 of 22 years.
- Irrigated Palay only, observed inputs (all quarters rows, all): **loss** against 0%, -0.10 points (-1.2%), better in 8 of 24 years.
- Irrigated Palay only, observed inputs (all quarters rows, dry): **tie** against 0%, -0.14 points (-1.8%), better in 11 of 23 years.
- Rainfed Palay only, predicted rain (main rows, all): **tie** against 0%, -0.24 points (-2.0%), better in 10 of 24 years.
- Rainfed Palay only, predicted rain (main rows, dry): **loss** against 0%, -0.56 points (-4.4%), better in 9 of 21 years.
- Rainfed Palay only, observed rain (main rows, all): **tie** against 0%, -0.20 points (-1.7%), better in 10 of 24 years.
- Rainfed Palay only, observed rain (main rows, dry): **loss** against 0%, -0.57 points (-4.5%), better in 8 of 21 years.
- Rainfed Palay only, observed inputs (all quarters rows, all): **loss** against 0%, -0.16 points (-1.4%), better in 9 of 24 years.
- Rainfed Palay only, observed inputs (all quarters rows, dry): **loss** against 0%, -0.05 points (-0.4%), better in 9 of 23 years.

| Rows | Model | Against | Group | Rows | Years | Model MAE | Other MAE | Years won | Mean diff | Median diff | Mean diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | Irrigated Palay only, predicted rain | 0% | all | 3512 | 24 | 7.96 | 7.79 | 7 of 24 | -0.17 | -0.11 | -2.1% | **loss** |
| main | Irrigated Palay only, predicted rain | 0% | dry | 638 | 22 | 8.67 | 8.55 | 10 of 22 | -0.12 | -0.00 | -1.4% | **tie** |
| main | Irrigated Palay only, predicted rain | 0% | other | 2874 | 24 | 7.92 | 7.74 | 8 of 24 | -0.18 | -0.15 | -2.3% | **loss** |
| main | Irrigated Palay only, predicted rain | current pooled model | all | 3512 | 24 | 7.96 | 8.09 | 20 of 24 | +0.13 | +0.10 | +1.7% | **win** |
| main | Irrigated Palay only, predicted rain | current pooled model | dry | 638 | 22 | 8.67 | 8.96 | 15 of 22 | +0.29 | +0.07 | +3.3% | **win** |
| main | Irrigated Palay only, predicted rain | current pooled model | other | 2874 | 24 | 7.92 | 8.05 | 19 of 24 | +0.13 | +0.09 | +1.6% | **win** |
| main | Irrigated Palay only, observed rain | 0% | all | 3512 | 24 | 7.89 | 7.79 | 8 of 24 | -0.10 | -0.08 | -1.3% | **loss** |
| main | Irrigated Palay only, observed rain | 0% | dry | 638 | 22 | 8.75 | 8.55 | 12 of 22 | -0.20 | +0.03 | -2.3% | **tie** |
| main | Irrigated Palay only, observed rain | 0% | other | 2874 | 24 | 7.85 | 7.74 | 8 of 24 | -0.11 | -0.09 | -1.4% | **loss** |
| main | Irrigated Palay only, observed rain | current pooled model | all | 3512 | 24 | 7.89 | 8.01 | 18 of 24 | +0.12 | +0.08 | +1.5% | **win** |
| main | Irrigated Palay only, observed rain | current pooled model | dry | 638 | 22 | 8.75 | 9.07 | 16 of 22 | +0.33 | +0.09 | +3.6% | **win** |
| main | Irrigated Palay only, observed rain | current pooled model | other | 2874 | 24 | 7.85 | 7.96 | 20 of 24 | +0.11 | +0.05 | +1.4% | **win** |
| all quarters | Irrigated Palay only, observed inputs | 0% | all | 7139 | 24 | 7.90 | 7.81 | 8 of 24 | -0.10 | -0.10 | -1.2% | **loss** |
| all quarters | Irrigated Palay only, observed inputs | 0% | dry | 1822 | 23 | 7.87 | 7.72 | 11 of 23 | -0.14 | -0.02 | -1.8% | **tie** |
| all quarters | Irrigated Palay only, observed inputs | 0% | other | 5317 | 24 | 7.90 | 7.77 | 10 of 24 | -0.13 | -0.15 | -1.7% | **tie** |
| all quarters | Irrigated Palay only, observed inputs | current pooled model | all | 7139 | 24 | 7.90 | 8.07 | 19 of 24 | +0.17 | +0.11 | +2.1% | **win** |
| all quarters | Irrigated Palay only, observed inputs | current pooled model | dry | 1822 | 23 | 7.87 | 8.06 | 16 of 23 | +0.20 | +0.14 | +2.5% | **win** |
| all quarters | Irrigated Palay only, observed inputs | current pooled model | other | 5317 | 24 | 7.90 | 8.09 | 20 of 24 | +0.18 | +0.09 | +2.2% | **win** |
| main | Rainfed Palay only, predicted rain | 0% | all | 2026 | 24 | 12.34 | 12.11 | 10 of 24 | -0.24 | -0.09 | -2.0% | **tie** |
| main | Rainfed Palay only, predicted rain | 0% | dry | 328 | 21 | 13.26 | 12.70 | 9 of 21 | -0.56 | -0.29 | -4.4% | **loss** |
| main | Rainfed Palay only, predicted rain | 0% | other | 1698 | 24 | 12.29 | 12.11 | 10 of 24 | -0.18 | -0.11 | -1.5% | **tie** |
| main | Rainfed Palay only, predicted rain | current pooled model | all | 2026 | 24 | 12.34 | 12.18 | 7 of 24 | -0.17 | -0.10 | -1.4% | **loss** |
| main | Rainfed Palay only, predicted rain | current pooled model | dry | 328 | 21 | 13.26 | 13.03 | 10 of 21 | -0.23 | -0.03 | -1.8% | **tie** |
| main | Rainfed Palay only, predicted rain | current pooled model | other | 1698 | 24 | 12.29 | 12.16 | 6 of 24 | -0.14 | -0.08 | -1.1% | **loss** |
| main | Rainfed Palay only, observed rain | 0% | all | 2026 | 24 | 12.31 | 12.11 | 10 of 24 | -0.20 | -0.14 | -1.7% | **tie** |
| main | Rainfed Palay only, observed rain | 0% | dry | 328 | 21 | 13.27 | 12.70 | 8 of 21 | -0.57 | -0.07 | -4.5% | **loss** |
| main | Rainfed Palay only, observed rain | 0% | other | 1698 | 24 | 12.25 | 12.11 | 10 of 24 | -0.15 | -0.11 | -1.2% | **tie** |
| main | Rainfed Palay only, observed rain | current pooled model | all | 2026 | 24 | 12.31 | 12.14 | 8 of 24 | -0.17 | -0.12 | -1.4% | **loss** |
| main | Rainfed Palay only, observed rain | current pooled model | dry | 328 | 21 | 13.27 | 13.02 | 11 of 21 | -0.25 | +0.05 | -1.9% | **tie** |
| main | Rainfed Palay only, observed rain | current pooled model | other | 1698 | 24 | 12.25 | 12.12 | 8 of 24 | -0.13 | -0.08 | -1.1% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | 0% | all | 5121 | 24 | 11.76 | 11.60 | 9 of 24 | -0.16 | -0.04 | -1.4% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | 0% | dry | 1276 | 23 | 11.62 | 11.57 | 9 of 23 | -0.05 | -0.28 | -0.4% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | 0% | other | 3845 | 24 | 11.87 | 11.70 | 9 of 24 | -0.17 | -0.09 | -1.5% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | current pooled model | all | 5121 | 24 | 11.76 | 11.61 | 5 of 24 | -0.14 | -0.11 | -1.2% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | current pooled model | dry | 1276 | 23 | 11.62 | 11.47 | 8 of 23 | -0.16 | -0.10 | -1.4% | **loss** |
| all quarters | Rainfed Palay only, observed inputs | current pooled model | other | 3845 | 24 | 11.87 | 11.77 | 6 of 24 | -0.11 | -0.08 | -0.9% | **loss** |

Limits: dry rows are few in some years, so dry means are noisy. Yield for the year before may be published by PSA
only after March, so fitting on rows up to Y-1 is slightly generous. Nothing here was used to choose a model; if an
experiment is adopted later, it must be chosen on the validation years (2009 to 2016), not on these results.
