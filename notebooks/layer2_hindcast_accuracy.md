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

## Against simple baselines

Only the **new** models (the honest hindcast) are compared. Baselines: rain is **normal (100%)**, or
the same as **last year** (the observed rain % of the same province and quarter in the year before);
yield change is **0%**, or the same as **last year** (the actual change of the same province, crop
and quarter in the year before). The model and both baselines are scored on exactly the same rows:
the rows above that also have a last-year value. **Dry** rows had observed rain of 80% of
normal or less (the yellow and red bands); **other** rows are the rest. "Beats" means a lower mean MAE,
where the mean is over years (each year counts once); a year with no rows in a group is left out.

The "last year" yield baseline uses the actual yield of the year before, which PSA may publish only
after March (the same limit as for the models), so that baseline is slightly generous too.

### Yield (errors in yield change %)

**Dry rows verdict:** In dry quarters the yield model beats only the Last year baseline.

| Group | Rows | Years | Model MAE | No change (0%) MAE | Last year MAE | Years model beats No change (0%) | Years model beats Last year |
|---|---|---|---|---|---|---|---|
| all | 18326 | 24 | 12.48 | 12.34 | 13.35 | 6 of 24 | 15 of 24 |
| dry | 3222 | 22 | 12.61 | 12.39 | 12.98 | 9 of 22 | 11 of 22 |
| other | 15104 | 24 | 12.49 | 12.34 | 13.35 | 7 of 24 | 16 of 24 |

**All rows**

- No change (0%): the yield model **does not beat** it. Lower MAE in 6 of 24 years; mean MAE 12.48 against 12.34, higher by 0.14 points (1.2%).
- Last year: the yield model **beats** it. Lower MAE in 15 of 24 years; mean MAE 12.48 against 13.35, lower by 0.86 points (6.5%).

**Dry rows**

- No change (0%): the yield model **does not beat** it. Lower MAE in 9 of 22 years; mean MAE 12.61 against 12.39, higher by 0.22 points (1.8%).
- Last year: the yield model **beats** it. Lower MAE in 11 of 22 years; mean MAE 12.61 against 12.98, lower by 0.37 points (2.9%).

**Other rows**

- No change (0%): the yield model **does not beat** it. Lower MAE in 7 of 24 years; mean MAE 12.49 against 12.34, higher by 0.15 points (1.2%).
- Last year: the yield model **beats** it. Lower MAE in 16 of 24 years; mean MAE 12.49 against 13.35, lower by 0.86 points (6.5%).

| Year | Rows | MAE model | MAE No change (0%) | MAE Last year | RMSE model | RMSE No change (0%) | RMSE Last year | Dry rows | Dry MAE model | Dry MAE No change (0%) | Dry MAE Last year |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2002 | 607 | 13.94 | 13.95 | 13.71 | 19.60 | 19.62 | 19.84 | 151 | 13.60 | 13.87 | 15.35 |
| 2003 | 625 | 16.12 | 15.56 | 14.92 | 22.95 | 22.29 | 22.87 | 55 | 19.87 | 19.16 | 17.92 |
| 2004 | 647 | 14.48 | 14.12 | 16.47 | 21.17 | 20.77 | 25.31 | 255 | 15.83 | 15.73 | 16.51 |
| 2005 | 705 | 16.61 | 16.00 | 15.97 | 25.42 | 24.81 | 24.04 | 200 | 18.34 | 17.20 | 17.13 |
| 2006 | 717 | 14.07 | 14.83 | 15.28 | 22.48 | 23.54 | 23.16 | 99 | 8.90 | 9.65 | 13.25 |
| 2007 | 721 | 13.63 | 13.53 | 14.37 | 20.30 | 20.26 | 21.05 | 63 | 13.09 | 11.11 | 12.59 |
| 2008 | 722 | 12.85 | 11.89 | 16.51 | 18.23 | 18.06 | 23.93 | 11 | 14.73 | 13.20 | 11.12 |
| 2009 | 731 | 12.81 | 12.33 | 13.66 | 18.65 | 18.42 | 21.14 | 13 | 9.91 | 9.81 | 6.86 |
| 2010 | 756 | 12.71 | 13.86 | 16.12 | 17.83 | 19.09 | 25.08 | 278 | 11.99 | 13.57 | 16.08 |
| 2011 | 759 | 14.55 | 13.30 | 15.18 | 20.01 | 19.21 | 24.99 | 9 | 10.81 | 10.37 | 17.41 |
| 2012 | 764 | 11.13 | 10.63 | 10.91 | 15.25 | 14.85 | 19.00 | 11 | 9.41 | 8.50 | 5.80 |
| 2013 | 786 | 10.54 | 10.31 | 10.86 | 15.11 | 15.04 | 16.62 | 0 | - | - | - |
| 2014 | 793 | 10.57 | 10.41 | 10.27 | 16.68 | 16.53 | 16.14 | 122 | 11.61 | 11.87 | 11.04 |
| 2015 | 796 | 11.11 | 11.04 | 11.35 | 16.10 | 16.00 | 18.36 | 539 | 10.77 | 10.86 | 10.86 |
| 2016 | 804 | 12.45 | 12.23 | 11.65 | 17.15 | 17.40 | 16.69 | 231 | 11.36 | 9.94 | 10.48 |
| 2017 | 807 | 12.46 | 12.26 | 16.14 | 20.30 | 20.03 | 27.22 | 56 | 12.22 | 12.05 | 11.72 |
| 2018 | 802 | 12.79 | 12.93 | 12.71 | 19.87 | 20.19 | 19.62 | 117 | 11.84 | 11.83 | 9.99 |
| 2019 | 807 | 12.84 | 13.17 | 14.90 | 18.82 | 18.91 | 22.05 | 315 | 12.99 | 13.40 | 15.70 |
| 2020 | 807 | 11.07 | 10.96 | 13.40 | 17.71 | 17.43 | 21.53 | 190 | 8.90 | 8.94 | 11.82 |
| 2021 | 812 | 10.49 | 10.43 | 11.03 | 16.62 | 16.82 | 16.73 | 177 | 10.17 | 10.16 | 11.89 |
| 2022 | 835 | 10.25 | 9.83 | 9.94 | 15.45 | 15.28 | 16.33 | 28 | 9.48 | 9.03 | 9.68 |
| 2023 | 841 | 10.90 | 10.85 | 10.55 | 16.80 | 16.85 | 16.40 | 60 | 19.40 | 19.79 | 19.30 |
| 2024 | 841 | 10.53 | 11.06 | 11.69 | 15.26 | 15.93 | 17.55 | 242 | 12.18 | 12.52 | 13.07 |
| 2025 | 841 | 10.73 | 10.73 | 12.73 | 17.58 | 17.62 | 20.94 | 0 | - | - | - |

### Rain (errors in rain % of normal)

**Dry rows verdict:** In dry quarters the rain model beats both baselines.

| Group | Rows | Years | Model MAE | Normal (100%) MAE | Last year MAE | Years model beats Normal (100%) | Years model beats Last year |
|---|---|---|---|---|---|---|---|
| all | 3888 | 24 | 19.36 | 19.95 | 27.14 | 11 of 24 | 20 of 24 |
| dry | 718 | 23 | 29.02 | 29.56 | 38.20 | 13 of 23 | 15 of 23 |
| other | 3170 | 24 | 17.79 | 16.66 | 24.44 | 8 of 24 | 20 of 24 |

**All rows**

- Normal (100%): the rain model **beats** it. Lower MAE in 11 of 24 years; mean MAE 19.36 against 19.95, lower by 0.59 points (3.0%).
- Last year: the rain model **beats** it. Lower MAE in 20 of 24 years; mean MAE 19.36 against 27.14, lower by 7.78 points (28.7%).

**Dry rows**

- Normal (100%): the rain model **beats** it. Lower MAE in 13 of 23 years; mean MAE 29.02 against 29.56, lower by 0.53 points (1.8%).
- Last year: the rain model **beats** it. Lower MAE in 15 of 23 years; mean MAE 29.02 against 38.20, lower by 9.18 points (24.0%).

**Other rows**

- Normal (100%): the rain model **does not beat** it. Lower MAE in 8 of 24 years; mean MAE 17.79 against 16.66, higher by 1.13 points (6.8%).
- Last year: the rain model **beats** it. Lower MAE in 20 of 24 years; mean MAE 17.79 against 24.44, lower by 6.65 points (27.2%).

| Year | Rows | MAE model | MAE Normal (100%) | MAE Last year | RMSE model | RMSE Normal (100%) | RMSE Last year | Dry rows | Dry MAE model | Dry MAE Normal (100%) | Dry MAE Last year |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2002 | 162 | 14.97 | 15.20 | 22.03 | 19.27 | 20.14 | 26.80 | 44 | 30.74 | 33.82 | 35.91 |
| 2003 | 162 | 19.51 | 18.76 | 25.78 | 26.20 | 23.39 | 31.82 | 18 | 18.12 | 25.16 | 23.26 |
| 2004 | 162 | 19.52 | 22.24 | 27.01 | 22.53 | 25.32 | 34.05 | 64 | 28.59 | 30.42 | 35.07 |
| 2005 | 162 | 19.13 | 16.52 | 33.90 | 23.09 | 20.50 | 38.55 | 46 | 33.90 | 30.94 | 39.08 |
| 2006 | 162 | 15.91 | 15.28 | 25.18 | 21.89 | 18.87 | 30.71 | 24 | 44.56 | 33.33 | 30.16 |
| 2007 | 162 | 14.14 | 10.48 | 17.98 | 17.80 | 13.67 | 22.72 | 14 | 35.78 | 26.23 | 33.83 |
| 2008 | 162 | 23.85 | 31.43 | 37.65 | 28.43 | 43.15 | 49.75 | 3 | 64.73 | 32.56 | 14.44 |
| 2009 | 162 | 34.78 | 37.81 | 25.77 | 48.48 | 52.54 | 32.99 | 5 | 24.18 | 25.43 | 42.82 |
| 2010 | 162 | 20.69 | 23.91 | 57.45 | 24.54 | 28.13 | 73.87 | 59 | 12.31 | 35.53 | 96.44 |
| 2011 | 162 | 19.43 | 28.96 | 44.41 | 27.89 | 37.67 | 58.52 | 2 | 38.77 | 26.81 | 73.66 |
| 2012 | 162 | 19.58 | 19.31 | 29.98 | 25.86 | 25.46 | 39.32 | 2 | 30.57 | 22.02 | 72.74 |
| 2013 | 162 | 23.49 | 15.59 | 16.43 | 27.94 | 19.21 | 21.09 | 1 | 35.69 | 31.43 | 72.15 |
| 2014 | 162 | 14.35 | 15.84 | 23.65 | 19.38 | 20.32 | 28.50 | 29 | 20.21 | 33.74 | 42.75 |
| 2015 | 162 | 11.27 | 27.79 | 23.90 | 13.88 | 30.46 | 30.64 | 114 | 12.64 | 34.07 | 29.39 |
| 2016 | 162 | 20.20 | 14.49 | 17.64 | 24.70 | 18.00 | 22.00 | 48 | 19.95 | 27.71 | 10.96 |
| 2017 | 162 | 18.41 | 15.39 | 22.74 | 22.13 | 18.30 | 27.62 | 10 | 20.61 | 26.57 | 6.44 |
| 2018 | 162 | 24.94 | 14.82 | 25.73 | 29.38 | 18.20 | 30.56 | 24 | 42.06 | 24.81 | 38.19 |
| 2019 | 162 | 17.26 | 20.89 | 19.78 | 22.23 | 23.91 | 25.05 | 66 | 15.14 | 30.32 | 23.32 |
| 2020 | 162 | 12.09 | 15.06 | 24.78 | 15.41 | 19.01 | 30.88 | 42 | 20.20 | 31.80 | 40.98 |
| 2021 | 162 | 25.87 | 20.45 | 20.07 | 34.87 | 26.79 | 28.07 | 40 | 60.45 | 36.17 | 16.18 |
| 2022 | 162 | 18.81 | 26.30 | 28.12 | 25.31 | 36.34 | 38.66 | 6 | 30.96 | 27.64 | 21.04 |
| 2023 | 162 | 12.29 | 11.44 | 30.69 | 15.51 | 14.22 | 39.49 | 13 | 20.14 | 26.15 | 47.35 |
| 2024 | 162 | 18.86 | 17.93 | 23.99 | 24.19 | 21.69 | 28.44 | 44 | 7.26 | 27.17 | 32.55 |
| 2025 | 162 | 25.26 | 22.98 | 26.76 | 29.32 | 26.98 | 34.63 | 0 | - | - | - |
