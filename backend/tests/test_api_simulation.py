import pytest
from fastapi.testclient import TestClient

from app.data.load_crops import load_crops
from app.simulation.simulate import IRRIGATION_GAIN_NOTE, REPLAY_NOTE, irrigated_share
from main import app
from tests.test_api_layer2 import saved_models_exist

client = TestClient(app)

ANTIQUE = {"province": "Antique", "crop": "Palay", "irrigation": True, "switching": True}


@pytest.mark.parametrize("bad", [
    {"province": "Atlantis"},
    {"crop": "Wheat"},
    {"pump_share": -0.1},
    {"pump_share": 1.5},
    {"switch_share": 2},
    {"irrigation_gain": -1},
    {"irrigation_gain": 10.5},
    {"irrigation_gain": "nan"},
    {"event": "el_nino_1997_98"},
    {"event": "el_nino_2015_16", "year": 2015},  # a replay and a year do not mix
    {"year": 1959},
])
def test_bad_input_is_422(bad):
    # Validation runs before any file is read, so this needs no saved models.
    assert client.get("/api/simulate", params=ANTIQUE | bad).status_code == 422


@pytest.fixture
def real_files():
    if not saved_models_exist():
        pytest.skip("saved models are missing: run both train commands")


def get_ok(params: dict) -> dict:
    response = client.get("/api/simulate", params=params)
    if response.status_code == 503:
        pytest.skip(response.json()["detail"])
    assert response.status_code == 200
    return response.json()


def test_antique_palay_shape_and_policy_effect(real_files):
    result = get_ok(ANTIQUE)
    assert result["province"] == "Antique" and len(result["quarters"]) == 2
    assert (result["mode"], result["event"], result["replay_note"]) == ("forecast", None, None)
    assert result["disclaimer"] == "What-if results under the stated assumptions, not a forecast or a certain outcome."
    assert {"name": "irrigation_gain", "value": 3.6, "note": IRRIGATION_GAIN_NOTE} in result["assumptions"]
    q4, q1 = result["quarters"]
    assert q4["with"] == q4["without"] | {"pumps_given": 0, "switched": 0}  # already planted
    assert q1["with"]["pumps_given"] > 0
    # Q1's colour follows the live forecast, so check the rule for whichever colour it gets.
    if q1["colour"] == "red":
        assert q1["with"]["avg_yield_change_pct"] > q1["without"]["avg_yield_change_pct"]
    else:  # a pump adds nothing outside red quarters (layer3 spec)
        assert q1["with"]["avg_yield_change_pct"] == q1["without"]["avg_yield_change_pct"]


def test_antique_replay_2015_16(real_files):
    result = get_ok(ANTIQUE | {"event": "el_nino_2015_16"})
    assert (result["mode"], result["event"], result["replay_note"]) == ("replay", "El Niño 2015-16", REPLAY_NOTE)
    assert [q["quarter"] for q in result["quarters"]] == ["2015 Q3", "2015 Q4", "2016 Q1", "2016 Q2"]
    first = result["quarters"][0]
    assert first["with"] == first["without"] | {"pumps_given": 0, "switched": 0}  # already planted


def test_options_lists_replay_events():
    options = client.get("/api/options").json()
    assert options["replay_events"] == [{"key": "el_nino_2015_16", "label": "El Niño 2015-16"}]


def test_default_shares_match_explicit_values(real_files):
    explicit = ANTIQUE | {"pump_share": 0.2, "switch_share": 0.1, "irrigation_gain": 3.6}
    assert get_ok(ANTIQUE) == get_ok(explicit)


def test_batanes_irrigated_palay_has_no_results(real_files):
    result = get_ok({"province": "Batanes", "crop": "Irrigated Palay", "irrigation": True, "switching": True})
    assert all(not q["enough_data"] and q["with"] is None for q in result["quarters"])


def test_year_omitted_is_forecast_and_past_year_is_hindcast(real_files):
    live = get_ok(ANTIQUE)
    assert live["mode"] == "forecast" and live["training"] is None
    result = get_ok(ANTIQUE | {"year": 2015})
    assert result["mode"] == "hindcast"
    assert result["training"]["trained_up_to"] == 2014  # the year's own models, not the all-years ones
    assert [q["quarter"] for q in result["quarters"]] == ["2015 Q2", "2015 Q3"]


@pytest.mark.parametrize("year", [None, 2026, 2027])
def test_forecast_mode_is_the_same_twice(real_files, year):
    params = ANTIQUE | ({} if year is None else {"year": year})
    first = get_ok(params)
    assert first["mode"] == "forecast" and first["mode_label"] == "Live forecast"
    assert get_ok(params) == first  # the fixed seed gives the same farmers every time


@pytest.mark.parametrize("year", [2002, 2015, 2025])
def test_hindcast_uses_the_irrigated_share_of_the_year_before(real_files, year):
    result = get_ok(ANTIQUE | {"year": year})
    assert result["mode"] == "hindcast" and str(year) in result["mode_label"]
    assert result["irrigated_share"] == round(irrigated_share(load_crops(), "Antique", year - 1)[0], 3)


@pytest.mark.parametrize("year", [1990, 2001, 2028, 2040])
def test_average_mode_simulates_every_quarter_with_policies_after_the_first(real_files, year):
    result = get_ok(ANTIQUE | {"year": year})
    assert result["mode"] == "historical_average"
    assert result["mode_label"].startswith("Average of past El Niño years")
    assert result["irrigated_share"] == round(irrigated_share(load_crops(), "Antique")[0], 3)  # newest year
    quarters = result["quarters"]
    assert [q["quarter"] for q in quarters] == [f"{year} Q{n}" for n in range(1, 5)]
    assert all(q["enough_data"] and q["without"] and q["with"] for q in quarters)
    assert quarters[0]["with"]["pumps_given"] == 0
    assert any("already planted" in note for note in quarters[0]["notes"])
    assert all(q["with"]["pumps_given"] > 0 for q in quarters[1:])
    assert get_ok(ANTIQUE | {"year": year}) == result  # the fixed seed


def test_replay_has_its_own_mode_label(real_files):
    result = get_ok(ANTIQUE | {"event": "el_nino_2015_16"})
    assert result["mode"] == "replay" and result["mode_label"] == "Replay of El Niño 2015-16"


def test_year_2101_is_422():
    assert client.get("/api/simulate", params=ANTIQUE | {"year": 2101}).status_code == 422
