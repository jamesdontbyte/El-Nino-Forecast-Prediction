import numpy as np
import pandas as pd
import pytest

from app.layer2 import models
from app.layer2.features import (
    RAIN_TARGET,
    YIELD_TARGET,
    add_previous_quarter,
    el_nino_dryness,
    normal_yield,
    quarterly_oni,
    split_by_year,
    yield_change,
)
from app.layer2.train import with_predicted_rain


def test_quarterly_oni_is_the_mean_of_three_months_and_needs_all_three():
    dates = pd.date_range("2008-01-01", "2008-05-01", freq="MS")  # Q1 complete, Q2 has 2 months
    enso = pd.DataFrame({"date": dates, "oni": [0.3, 0.6, 0.9, 1.0, 1.0]})
    quarters = quarterly_oni(enso)
    assert quarters[["year", "quarter"]].values.tolist() == [[2008, 1]]
    assert quarters["oni"].iloc[0] == pytest.approx(0.6)


def test_previous_quarter_crosses_the_year_and_leaves_gaps_empty():
    table = pd.DataFrame({
        "pcode": ["A", "A", "A"], "year": [2008, 2009, 2009], "quarter": [4, 1, 3], "value": [1.0, 2.0, 3.0],
    })
    result = add_previous_quarter(table, "value", keys=["pcode"]).set_index(["year", "quarter"])
    assert result.loc[(2009, 1), "value_prev"] == 1.0  # 2009 Q1 uses 2008 Q4
    assert np.isnan(result.loc[(2009, 3), "value_prev"])  # 2009 Q2 is missing


def crop_rows(years, yields):
    return pd.DataFrame({"crop_type": "Palay", "province": "P", "quarter": 1, "year": years,
                         "yield_t_per_ha": yields})


def test_normal_uses_only_the_ten_previous_years():
    years = list(range(2000, 2013))
    crops = crop_rows(years, [float(y - 1999) for y in years])  # 1, 2, 3, ... a straight line
    crops.loc[crops["year"] == 2012, "yield_t_per_ha"] = 100.0  # the scored year must not matter
    normal = normal_yield(crops).set_axis(crops["year"])
    assert normal.loc[:2009].isna().all()  # fewer than 10 earlier years
    assert normal.loc[2010] == pytest.approx(11.0)
    assert normal.loc[2012] == pytest.approx(13.0)


def test_normal_is_empty_when_one_of_the_ten_years_is_missing():
    years = [y for y in range(2000, 2012) if y != 2005]  # 2005 has no yield
    crops = crop_rows(years, [5.0] * len(years))
    normal = normal_yield(crops).set_axis(crops["year"])
    assert np.isnan(normal.loc[2010]) and np.isnan(normal.loc[2011])


def test_yield_change_is_clipped_and_needs_a_positive_normal():
    change = yield_change(pd.Series([3.0, 0.5, 9.0, 1.0]), pd.Series([2.0, 2.0, 1.0, 0.0]))
    assert change.tolist()[:3] == [50.0, -75.0, 100.0]  # 800 percent is clipped to 100
    assert np.isnan(change.iloc[3])


def test_split_boundaries():
    splits = split_by_year(pd.DataFrame({"year": [2008, 2009, 2016, 2017]}))
    assert [part["year"].tolist() for part in splits.values()] == [[2008], [2009, 2016], [2017]]


@pytest.fixture
def rain_table():
    rng = np.random.default_rng(0)
    rows = pd.DataFrame([(p, y, q) for p in ["PH01", "PH02"] for y in range(1990, 2000) for q in range(1, 5)],
                        columns=["pcode", "year", "quarter"])
    rows["oni"] = rng.normal(size=len(rows))
    rows["oni_prev"] = rng.normal(size=len(rows))
    rows[RAIN_TARGET] = 100 - 20 * rows["oni"] + rng.normal(size=len(rows))
    return rows


def test_province_line_recovers_each_line():
    features = pd.DataFrame({"pcode": ["A"] * 4 + ["B"] * 4, "quarter": 1, "oni": [0.0, 1, 2, 3] * 2})
    target = pd.Series([100.0, 90, 80, 70, 50, 60, 70, 80])
    predicted = models.ProvinceLine().fit(features, target).predict(features)
    assert predicted == pytest.approx(target.to_numpy())


def test_every_model_fits_and_predicts(rain_table):
    yield_rows = rain_table.assign(crop_type="Palay", rain_pct=rain_table[RAIN_TARGET],
                                   rain_pct_prev=rain_table[RAIN_TARGET], **{YIELD_TARGET: rain_table["oni"]})
    for registry, table, target in [(models.RAIN_MODELS, rain_table, RAIN_TARGET),
                                    (models.YIELD_MODELS, yield_rows, YIELD_TARGET)]:
        scores, _ = models.compare(registry, table, table, target, reference=0.0)
        assert scores["rows"].nunique() == 1 and np.isfinite(scores["rmse"]).all()
        assert models.choose_best(scores, registry) in registry  # the reference never wins


def test_departure_line_predicts_zero_for_a_normal_quarter():
    rng = np.random.default_rng(0)
    rows = pd.DataFrame({"rain_pct": rng.uniform(40, 160, 50), "rain_pct_prev": rng.uniform(40, 160, 50),
                         "oni": rng.normal(0, 1, 50), "oni_prev": rng.normal(0, 1, 50)})
    target = 5.0 + (rows["rain_pct"] - 100) * 0.1  # a fixed +5 level the model must not learn
    model = models.DepartureLine().fit(rows, target)
    normal = pd.DataFrame({"rain_pct": [100.0], "rain_pct_prev": [100.0], "oni": [0.0], "oni_prev": [0.0]})
    assert model.predict(normal)[0] == pytest.approx(0.0)


def test_saved_models_load_and_predict():
    """The files written by `python -m app.layer2.train` load back and predict on real rows."""
    import joblib

    from app.layer2 import train
    from app.layer2.features import load_tables

    paths = [train.SAVED_MODELS_DIR / train.RAIN_MODEL_FILE, train.SAVED_MODELS_DIR / train.YIELD_MODEL_FILE]
    if not all(path.exists() for path in paths):
        pytest.skip("saved Layer 2 models are missing: run python -m app.layer2.train")
    try:
        tables = load_tables()
    except FileNotFoundError:
        pytest.skip("data files are missing (data is gitignored)")

    for path, table in zip(paths, [tables["rain"], tables["yield"]]):
        saved = joblib.load(path)
        predictions = saved["model"].predict(table.tail(5))
        assert len(predictions) == 5 and np.isfinite(predictions).all(), saved["model_name"]


def test_predicted_rain_replaces_observed_rain(rain_table):
    rain_model = models.RAIN_MODELS["province_line"]().fit(rain_table, rain_table[RAIN_TARGET])
    yield_rows = rain_table[rain_table["year"] == 1995].assign(rain_pct=-1.0, rain_pct_prev=-1.0)
    rows = with_predicted_rain(yield_rows, rain_table, rain_model)
    assert len(rows) == len(yield_rows) and (rows["rain_pct"] > 0).all()


def test_xgboost_rain_model_reads_oni_zero_as_zero_not_missing():
    # Rain falls steadily with ONI, so ONI 0.0 must predict close to ONI 0.001, not like a missing value.
    rng = np.random.default_rng(0)
    oni = rng.uniform(-2, 2, 2000)
    # Many provinces, as in the real data, so the one-hot columns would make the input sparse.
    rows = pd.DataFrame({"pcode": rng.choice([f"P{i}" for i in range(50)], 2000), "quarter": rng.integers(1, 5, 2000),
                         "oni": oni, "oni_prev": oni})
    model = models.RAIN_MODELS["xgboost"]().fit(rows, 100 - 20 * oni)
    at = {value: model.predict(rows.head(1).assign(oni=value, oni_prev=value))[0] for value in [0.0, 0.001]}
    assert at[0.0] == pytest.approx(at[0.001], abs=1)


def dryness_history():
    """Two provinces over 1980-1999. Strong quarters (ONI 1.5) are Q1 1983, 1990 and 1998."""
    rows = []
    for year in range(1980, 2000):
        for quarter in [1, 2, 3, 4]:
            oni = 1.5 if (year, quarter) in {(1983, 1), (1990, 1), (1998, 1)} else 0.2
            for pcode, rain in [("A", 50.0 + year - 1980), ("B", 100.0)]:
                rows.append({"pcode": pcode, "year": year, "quarter": quarter, "rain_pct_of_normal": rain, "oni": oni})
    return pd.DataFrame(rows)


def test_dryness_uses_only_strong_quarters_before_the_row_year():
    history = dryness_history()
    rows = pd.DataFrame({"pcode": ["A", "A", "A", "B", "A"], "year": [1983, 1984, 1995, 1995, 1995],
                         "quarter": [1, 1, 1, 1, 2]})
    values = el_nino_dryness(rows, history).tolist()

    assert np.isnan(values[0])  # 1983 Q1 itself is not "before 1983"
    assert values[1] == pytest.approx(53 - 76.5)  # 1983 only: A 53, country mean (53 + 100) / 2
    assert values[2] == pytest.approx(((53 - 76.5) + (60 - 80)) / 2)  # 1983 and 1990
    assert values[3] == pytest.approx(((100 - 76.5) + (100 - 80)) / 2)
    assert np.isnan(values[4])  # no strong Q2 quarter


def test_dryness_is_unchanged_by_data_from_the_row_year_on():
    history = dryness_history()
    rows = pd.DataFrame({"pcode": ["A", "B"], "year": [1995, 1995], "quarter": [1, 1]})
    before = el_nino_dryness(rows, history)

    changed = history.copy()
    later = changed["year"] >= 1995
    changed.loc[later, "rain_pct_of_normal"] += 500
    changed.loc[later, "oni"] = 2.0  # every later quarter becomes strong too
    assert el_nino_dryness(rows, changed).tolist() == pytest.approx(before.tolist())


class YearSpy:
    """Stands in for a model and remembers the years it was fitted on."""

    def fit(self, rows, target):
        self.years = set(rows["year"])
        return self


def test_hindcast_fit_for_a_year_sees_no_row_from_that_year_or_later(monkeypatch):
    from app.layer2 import train

    monkeypatch.setitem(models.RAIN_MODELS, "spy", YearSpy)
    monkeypatch.setitem(models.YIELD_MODELS, "spy", YearSpy)
    tables = {
        "rain": pd.DataFrame({"year": range(1981, 2027), RAIN_TARGET: 100.0}),
        "yield": pd.DataFrame({"year": range(1997, 2027), YIELD_TARGET: 0.0}),
    }
    hindcast = train.fit_hindcast_models(tables, "spy", "spy")
    assert min(hindcast) == 2002 and max(hindcast) == 2025
    for year, bundle in hindcast.items():
        assert max(bundle["rain"]["model"].years) == year - 1
        assert max(bundle["yield"]["model"].years) == year - 1
        assert bundle["training"]["trained_up_to"] == year - 1
    assert hindcast[2002]["training"] == {"trained_up_to": 2001, "rain_years": "1981 to 2001",
                                          "yield_years": "1997 to 2001", "yield_training_years": 5}


def test_app_yield_inputs_use_predicted_rain_and_observed_last_quarter_when_known():
    from app.layer2.hindcast_accuracy import app_yield_inputs

    yield_rows = pd.DataFrame({"pcode": "A", "year": 2015, "quarter": [2, 3], "crop_type": "Palay",
                               "rain_pct": [-1.0, -1.0], "rain_pct_prev": [90.0, -1.0],  # 90: observed Q1
                               "oni": [9.0, 9.0], "oni_prev": [9.0, 9.0], YIELD_TARGET: [1.0, 2.0]})
    predicted = pd.DataFrame({"pcode": "A", "year": 2015, "quarter": [2, 3], "oni": [0.8, 1.0],
                              "oni_prev": [0.6, 0.8], "rain_pct": [70.0, 60.0]})
    rows = app_yield_inputs(yield_rows, predicted).set_index("quarter")
    assert rows["rain_pct"].tolist() == [70.0, 60.0]
    assert rows["rain_pct_prev"].tolist() == [90.0, 70.0]  # Q2 keeps observed Q1, Q3 uses predicted Q2
    assert rows["oni"].tolist() == [0.8, 1.0]  # the forecast ONI, not the observed one


def test_last_year_baseline_takes_the_same_cell_a_year_before_and_drops_rows_without_one():
    from app.layer2.hindcast_accuracy import with_last_year

    history = pd.DataFrame({"pcode": ["A", "A", "B"], "quarter": [2, 3, 2], "year": 2014,
                            RAIN_TARGET: [60.0, 70.0, 90.0]})
    rows = pd.DataFrame({"pcode": ["A", "A", "B", "C"], "quarter": [2, 3, 3, 2], "year": 2015,
                         RAIN_TARGET: [1.0, 2.0, 3.0, 4.0]})
    result = with_last_year(rows, history, ["pcode", "quarter"], RAIN_TARGET)
    # B Q3 and C Q2 have no 2014 value for the same cell, so they are dropped.
    assert result[["pcode", "quarter", "last_year"]].values.tolist() == [["A", 2, 60.0], ["A", 3, 70.0]]


def test_shortfall_is_zero_at_or_above_80_and_grows_below_it():
    from app.layer2.yield_diagnostic import ShortfallLine

    rows = pd.DataFrame({"rain_pct": [120.0, 80.0, 60.0], "rain_pct_prev": [30.0, 100.0, 80.0],
                         "oni": 0.0, "oni_prev": 0.0})
    inputs = ShortfallLine.inputs(rows)
    assert inputs["shortfall"].tolist() == [0.0, 0.0, 20.0]
    assert inputs["shortfall_prev"].tolist() == [50.0, 0.0, 0.0]


class RowSpy:
    """Stands in for a model and remembers the rows it was fitted on."""

    def fit(self, rows, target):
        self.rows = rows
        return self


def test_palay_split_fits_one_crop_only_on_its_rows_before_the_year():
    from app.layer2.yield_diagnostic import fit_before

    table = pd.DataFrame({"crop_type": ["Irrigated Palay", "Rainfed Palay"] * 4,
                          "year": [2013, 2013, 2014, 2014, 2015, 2015, 2016, 2016], YIELD_TARGET: 0.0})
    model = fit_before(table, 2015, RowSpy, "Irrigated Palay")
    assert set(model.rows["crop_type"]) == {"Irrigated Palay"}
    assert model.rows["year"].max() == 2014


def test_relative_values_have_mean_zero_in_each_crop_year_and_quarter():
    from app.layer2.yield_checks import relative

    frame = pd.DataFrame({"crop_type": ["Corn", "Corn", "Palay", "Palay"], "year": 2015, "quarter": 2,
                          YIELD_TARGET: [-10.0, 0.0, 4.0, 8.0]})
    out = relative(frame, [YIELD_TARGET], ["crop_type", "year", "quarter"])
    assert out[YIELD_TARGET].tolist() == [-5.0, 5.0, -2.0, 2.0]


def test_past_dry_average_uses_dry_rows_before_the_year_and_falls_back_below_five():
    from app.layer2.yield_checks import dry_average, past_dry_means

    # Province A: 5 dry quarters before 2015 (mean -10); B: 1 (-40); one 2015 row and one wet row must be ignored.
    table = pd.DataFrame({
        "crop_type": "Corn", "province": ["A"] * 5 + ["B", "A", "B"],
        "year": [2010, 2011, 2012, 2013, 2014, 2014, 2015, 2013],
        "rain_pct": [70.0] * 7 + [120.0], YIELD_TARGET: [-10.0] * 5 + [-40.0, -99.0, 50.0]})
    by_crop, by_province = past_dry_means(table, 2015)
    assert by_crop["Corn"] == -15.0  # (5 * -10 + -40) / 6
    assert list(by_province.index) == [("Corn", "A")]
    rows = pd.DataFrame({"crop_type": "Corn", "province": ["A", "B", "A"]})
    flagged = pd.Series([True, True, False])
    assert dry_average(rows, flagged, by_crop, by_province).tolist() == [-10.0, -15.0, 0.0]
    assert dry_average(rows, flagged, by_crop).tolist() == [-15.0, -15.0, 0.0]


def test_five_year_normal_is_exact_on_a_straight_line_and_uses_only_the_five_years_before():
    from app.layer2.yield_checks import normal_yield_window

    crops = pd.DataFrame({"crop_type": "Corn", "province": "A", "quarter": 1, "year": range(2000, 2008),
                          "yield_t_per_ha": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 100.0]})
    normals = normal_yield_window(crops, 5)
    assert normals.iloc[:5].isna().all()  # fewer than 5 years before
    assert normals.iloc[5:].tolist() == pytest.approx([6.0, 7.0, 8.0])  # 2007's own 100 is not used


def test_third_report_rule_calls_any_mean_under_0_3_a_tie():
    from app.layer2.yield_checks_3 import result

    assert result(-0.29) == "tie" and result(0.29) == "tie"  # even with 0 of 24 years won
    assert result(0.3) == "win" and result(-0.31) == "loss"


def test_big_producers_use_only_areas_before_the_year_and_take_the_top_third_rounded_up():
    from app.layer2.yield_checks_3 import big_producers

    # Four provinces: A > B > C > D before 2015; in 2015 D becomes the biggest, which must not count.
    table = pd.DataFrame({"crop_type": "Corn", "province": list("ABCD") * 2, "year": [2014] * 4 + [2015] * 4,
                          "area_ha": [400.0, 300.0, 200.0, 100.0, 1.0, 1.0, 1.0, 9999.0]})
    assert big_producers(table, 2015) == {("Corn", "A"), ("Corn", "B")}  # ceil(4 / 3) = 2


def test_rain_lags_take_the_same_province_two_and_three_quarters_earlier_across_years():
    from app.layer2.features import RAIN_TARGET
    from app.layer2.yield_checks_3 import rain_lags

    rain = pd.DataFrame({"pcode": ["P1"] * 5 + ["P2"], "year": [2014, 2014, 2014, 2014, 2015, 2015],
                         "quarter": [1, 2, 3, 4, 1, 1], RAIN_TARGET: [10.0, 20.0, 30.0, 40.0, 50.0, 99.0]})
    row = rain_lags(rain).set_index(["pcode", "year", "quarter"]).loc[("P1", 2015, 1)]
    assert row[["rain_pct", "rain_pct_prev", "rain_pct_prev2", "rain_pct_prev3"]].tolist() == [50.0, 40.0, 30.0, 20.0]


def test_overlap_counts_find_totals_that_have_their_parts_in_the_same_place_and_quarter():
    from app.layer2.yield_checks_3 import overlap_counts

    frame = pd.DataFrame({"crop_type": ["Palay", "Irrigated Palay", "Palay", "Corn"], "province": ["A", "A", "B", "A"],
                          "year": 2015, "quarter": 2})
    assert overlap_counts(frame) == {"Palay": (2, 1), "Corn": (1, 0)}
