# Layer 2 hindcast accuracy: before and after

Made by `python -m app.layer2.hindcast_accuracy` (backend/). Do not edit by hand.

Each hindcast year 2002 to 2025 runs the app's chain (Layer 1 hindcast ONI from March,
then predicted rain, then predicted yield change) twice. **Old**: the Layer 2 models trained on all
years, including the year itself (what past years used before). **New**: that year's own models,
trained only on rows up to the year before (specs/honest-hindcast.md). Both use the same ONI.

Rain errors are in rain % of normal, over all provinces and the year's forecast quarters (Q2 and Q3).
Yield errors are in yield change %, over province and crop cells with data, fed the predicted rain.

## Summary

- Mean over years of the rain MAE: old 17.29, new 19.36.
  New is higher in 19 of 24 years.
- Mean over years of the yield MAE: old 12.44, new 12.55.
  New is higher in 20 of 24 years.

## Selected years

| Year | Rain MAE old | Rain MAE new | Rain RMSE old | Rain RMSE new | Yield MAE old | Yield MAE new | Yield RMSE old | Yield RMSE new | Yield rows |
|---|---|---|---|---|---|---|---|---|---|
| 2010 | 19.47 | 20.69 | 22.24 | 24.54 | 12.76 | 12.83 | 17.98 | 18.04 | 761 |
| 2015 | 14.06 | 11.27 | 16.72 | 13.88 | 11.04 | 11.12 | 16.01 | 16.13 | 808 |
| 2019 | 17.07 | 17.26 | 21.36 | 22.23 | 12.83 | 12.84 | 18.79 | 18.80 | 809 |
| 2023 | 11.13 | 12.29 | 14.27 | 15.51 | 10.84 | 10.88 | 16.76 | 16.78 | 843 |

## Every year

| Year | Rain MAE old | Rain MAE new | Rain RMSE old | Rain RMSE new | Yield MAE old | Yield MAE new | Yield RMSE old | Yield RMSE new | Yield rows |
|---|---|---|---|---|---|---|---|---|---|
| 2002 | 12.67 | 14.97 | 16.31 | 19.27 | 14.07 | 14.07 | 19.78 | 19.78 | 625 |
| 2003 | 18.88 | 19.51 | 24.87 | 26.20 | 15.87 | 16.20 | 22.70 | 23.10 | 648 |
| 2004 | 17.66 | 19.52 | 20.28 | 22.53 | 14.54 | 14.67 | 21.31 | 21.46 | 705 |
| 2005 | 16.38 | 19.13 | 20.04 | 23.09 | 16.63 | 16.89 | 25.46 | 25.73 | 717 |
| 2006 | 15.00 | 15.91 | 20.09 | 21.89 | 14.21 | 14.04 | 22.72 | 22.43 | 724 |
| 2007 | 9.65 | 14.14 | 12.44 | 17.80 | 13.44 | 13.62 | 20.16 | 20.29 | 722 |
| 2008 | 24.95 | 23.85 | 29.71 | 28.43 | 12.38 | 12.83 | 18.02 | 18.17 | 731 |
| 2009 | 21.68 | 34.78 | 32.50 | 48.48 | 12.85 | 13.00 | 19.07 | 19.14 | 772 |
| 2010 | 19.47 | 20.69 | 22.24 | 24.54 | 12.76 | 12.83 | 17.98 | 18.04 | 761 |
| 2011 | 18.97 | 19.43 | 22.79 | 27.89 | 14.28 | 14.61 | 19.83 | 20.04 | 765 |
| 2012 | 24.81 | 19.58 | 30.82 | 25.86 | 10.95 | 11.17 | 15.09 | 15.31 | 790 |
| 2013 | 15.69 | 23.49 | 19.97 | 27.94 | 10.47 | 10.61 | 15.15 | 15.19 | 794 |
| 2014 | 13.75 | 14.35 | 18.59 | 19.38 | 10.53 | 10.64 | 16.64 | 16.72 | 800 |
| 2015 | 14.06 | 11.27 | 16.72 | 13.88 | 11.04 | 11.12 | 16.01 | 16.13 | 808 |
| 2016 | 12.45 | 20.20 | 15.36 | 24.70 | 12.31 | 12.54 | 17.35 | 17.49 | 811 |
| 2017 | 16.98 | 18.41 | 20.29 | 22.13 | 12.36 | 12.45 | 20.15 | 20.29 | 808 |
| 2018 | 16.75 | 24.94 | 19.63 | 29.38 | 12.87 | 12.88 | 19.91 | 19.97 | 809 |
| 2019 | 17.07 | 17.26 | 21.36 | 22.23 | 12.83 | 12.84 | 18.79 | 18.80 | 809 |
| 2020 | 12.79 | 12.09 | 17.25 | 15.41 | 11.06 | 11.06 | 17.65 | 17.65 | 815 |
| 2021 | 22.44 | 25.87 | 29.73 | 34.87 | 10.54 | 10.53 | 16.58 | 16.61 | 836 |
| 2022 | 17.51 | 18.81 | 23.61 | 25.31 | 10.41 | 10.45 | 15.68 | 15.69 | 844 |
| 2023 | 11.13 | 12.29 | 14.27 | 15.51 | 10.84 | 10.88 | 16.76 | 16.78 | 843 |
| 2024 | 19.11 | 18.86 | 23.65 | 24.19 | 10.52 | 10.53 | 15.26 | 15.25 | 843 |
| 2025 | 25.03 | 25.26 | 28.78 | 29.32 | 10.72 | 10.71 | 17.54 | 17.54 | 846 |

Limits: Layer 3 is not scored separately (its "without" change is this yield change plus fixed
crop gaps). The model types were chosen on 2009 to 2016, the CHIRPS normals are 1989 to 2018, and
PSA may publish the yield for the year before only after March, so even "new" is slightly generous.
Early years (2002 to 2004) have only 5 to 7 yield training years.
