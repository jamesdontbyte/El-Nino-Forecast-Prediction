import numpy as np
import pandas as pd
import pytest

from app.layer1_forecast import models, train
from app.layer1_forecast.features import LAG_COLUMNS, LEADS, build_features
from app.layer1_forecast.hindcast_accuracy import (
    hindcast_errors,
    summarise,
    write_report,
)


@pytest.fixture
def table():
    t = np.arange(240)
    dates = pd.date_range("2000-01", periods=len(t), freq="MS")
    return pd.DataFrame({"date": dates, "oni": 2.0 * np.sin(2 * np.pi * t / 40)})


@pytest.fixture
def bundle(table):
    """ONI-only bundle; the fixture starts in 2000, so hindcast years are 2002 to 2018."""
    return {
        "model_name": "linear_regression",
        "models": models.fit_per_lead(models.REGRESSORS["linear_regression"], build_features(table)),
        "rmse_by_lead": {h: 0.2 for h in LEADS}, "lag_columns": LAG_COLUMNS, "leads": LEADS,
        "hindcast_models": train.fit_hindcast_models(table, "linear_regression"),
    }


def test_errors_use_march_oni_as_baseline_and_observed_targets(table, bundle):
    errors = hindcast_errors(bundle, table, era5=None)
    oni = table.set_index("date")["oni"]

    assert sorted(errors["year"].unique()) == list(range(2002, 2019))
    assert (errors.groupby("year").size() == 6).all()
    row = errors[(errors["year"] == 2010) & (errors["lead"] == 4)].iloc[0]
    assert row["baseline"] == oni[pd.Timestamp("2010-03-01")]
    assert row["actual"] == oni[pd.Timestamp("2010-07-01")]
    assert row["model_error"] == pytest.approx(abs(row["predicted"] - row["actual"]))


def test_unobserved_months_are_left_out(table, bundle):
    cut = table[table["date"] <= "2018-06-01"]  # April to June 2018 observed, July to September not
    errors = hindcast_errors(bundle, cut, era5=None)
    assert errors.loc[errors["year"] == 2018, "lead"].tolist() == [1, 2, 3]


def test_summary_and_report(tmp_path):
    errors = pd.DataFrame({
        "year": [2001, 2001, 2002, 2002],
        "lead": [1, 2, 1, 2],
        "era5_used": [False, False, True, True],
        "model_error": [0.1, 0.3, 0.5, 0.7],
        "baseline_error": [0.2, 0.2, 0.4, 0.4],
    })
    summary = summarise(errors)

    assert summary["overall"]["model_mae"] == pytest.approx(0.4)
    assert summary["overall"]["baseline_mae"] == pytest.approx(0.3)
    assert summary["by_lead"].loc[2, "model_mae"] == pytest.approx(0.5)
    assert summary["by_year"].loc[2001, "model_mae"] == pytest.approx(0.2)
    assert summary["worst_years"].index.tolist() == [2002, 2001]

    path = tmp_path / "report.md"
    write_report(summary, errors, path)
    text = path.read_text(encoding="utf-8")
    assert "| All years and leads | 0.400 | 0.300 |" in text
    assert "ERA5 was used in 1\nof 2 years" in text
