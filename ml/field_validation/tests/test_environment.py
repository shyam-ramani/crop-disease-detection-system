"""Sensor histories: what counts as measured, and that no history becomes a risk. Readings are SYNTHETIC."""

from datetime import datetime, timedelta, timezone

import pytest

from ml.field_validation.common import SYNTHETIC
from ml.field_validation.expert_review.materials import RISK_RULES
from ml.field_validation.schemas import TABLES
from ml.field_validation.tests.support import World, as_real
from ml.field_validation.validation import environment as E
from ml.pipeline.common import PipelineError

START = datetime(2027, 8, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
SPOT = RISK_RULES.RULES["COTTON_TARGET_SPOT"]  # 25 to 30 degrees and humidity above 85 percent
BLIGHT = RISK_RULES.RULES["COTTON_BACTERIAL_BLIGHT"]
PLAN = {"window_days": 7, "max_gap_minutes": 60, "minimum_farm_groups": 2, "agreed_by": "LEAD_TEST", "agreed_on": "2027-05-01"}  # test values


@pytest.fixture
def world(tmp_path):
    return World(tmp_path / "data")


def codes(world):
    i = world.inspect()
    return i.problems.codes(), i.usable


def test_a_good_reading_is_usable(world):
    world.reading(START, 88)
    found, usable = codes(world)
    assert found == set() and usable[0]["value"] == 88 and usable[0]["at"] == START


@pytest.mark.parametrize("change,expected", [
    ({"value": ""}, "missing_reading"), ({"value": "wet"}, "invalid_reading"), ({"value": "nan"}, "invalid_reading"), ({"value": "inf"}, "invalid_reading"), ({"value": "140"}, "invalid_reading"),
    ({"value": "-3"}, "invalid_reading"), ({"unit": "fraction"}, "invalid_reading"), ({"parameter": "leaf_colour"}, "invalid_reading"), ({"value": "0.5"}, "unusual_reading"),
    ({"calibration_status": "UNCALIBRATED"}, "not_calibrated"), ({"calibration_status": "EXPIRED"}, "not_calibrated"), ({"calibration_status": "UNKNOWN"}, "not_calibrated"), ({"calibration_ref": ""}, "not_calibrated"),
    ({"parameter": "soil_moisture", "measurement_type": "RAW_ADC", "unit": "adc_count"}, "not_calibrated"),
    ({"measured_at": "2027-08-01T10:00:00"}, "invalid_timestamp"), ({"measured_at": "2029-08-01T10:00:00+05:30", "received_at": ""}, "invalid_timestamp"), ({"measured_at": ""}, "missing_metadata"),
    ({"received_at": "2027-07-01T00:00:00+00:00"}, "invalid_timestamp"), ({"sensor_id": ""}, "missing_metadata"),
    ({"field_id": "FARM_SYN_002_F01"}, "codes_do_not_match")])
def test_a_bad_reading_is_named_and_left_out(world, change, expected):
    world.reading(START, 88).update(change)
    found, usable = codes(world)
    assert expected in found and usable == [] and len([p for p in world.inspect().problems if p["code"] == expected]) == 1


def test_a_reading_without_its_own_time_is_not_given_the_time_of_the_message(world):
    world.reading(START, 88, measured_at="", received_at=START.isoformat())
    assert codes(world) == ({"missing_metadata"}, [])


def test_two_readings_of_one_moment_count_once(world):
    world.reading(START, 88)
    world.reading(START, 91)
    found, usable = codes(world)
    assert "duplicate_reading" in found and len(usable) == 1


def test_two_kinds_of_measurement_at_one_moment_are_not_the_same_reading(world):
    world.reading(START, 612, "soil_moisture", "RAW_ADC", "adc_count")
    world.reading(START, 24, "soil_moisture", "VOLUMETRIC_WATER_CONTENT", "percent")
    found, usable = codes(world)
    assert found == {"not_calibrated"} and [r["value"] for r in usable] == [24]


@pytest.mark.parametrize("change,expected", [({"withdrawal_date": "2027-10-01"}, "consent_withdrawn"), ({"collection_consent_status": "pending"}, "missing_consent"), ({"consent_date": "2027-08-02"}, "missing_consent"),
                                             ({"farm_id": "FARM_SYN_099"}, "missing_consent")])
def test_a_sensor_needs_the_consent_of_the_farmer(world, change, expected):
    world.rows["observations"].clear()
    world.reading(START, 88)
    world.reading(START + 48 * HOUR, 88)
    assert codes(world)[0] == set()
    world.rows["farm_registry"][0].update(change)
    i = world.inspect()
    assert [(p["code"], p["where"]) for p in i.problems] == [(expected, "environment_series:ENV_SYN_001")] and i.usable == []


@pytest.mark.parametrize("states,claimed", [(("CALIBRATED", "CALIBRATED"), "calibrated"), (("CALIBRATED", "EXPIRED"), "not_calibrated"), (("UNKNOWN", "UNCALIBRATED"), "not_calibrated"),
                                            (("CALIBRATED", "UNKNOWN"), "unknown")])
def test_an_observation_cannot_claim_another_state_than_its_sensors(world, states, claimed):
    for h, status in enumerate(states):
        world.reading(START + h * HOUR, 88, calibration_status=status)
    o = world.rows["observations"][0]
    for word in ("no_sensor", "calibrated", "not_calibrated", "unknown"):
        o.update(environment_series_id="ENV_SYN_001", sensor_calibration=word)
        assert ("sensor_state_differs" in world.codes()) is (word != claimed)


@pytest.mark.parametrize("name,claimed", [("ENV_SYN_099", "unknown"), ("ENV_SYN_002", "calibrated"), ("", "calibrated"), ("", "unknown")])
def test_a_sensor_history_must_exist_and_stand_in_the_same_field(world, name, claimed):
    for farm in (1, 2):
        world.reading(START, 88, farm=farm)
    o = world.rows["observations"][0]
    o.update(environment_series_id="ENV_SYN_001", sensor_calibration="calibrated")
    assert world.codes() == set()
    o.update(environment_series_id=name, sensor_calibration=claimed)
    assert [(p["code"], p["where"]) for p in world.inspect().problems] == [("sensor_state_differs", "observations:OBS_SYN_0001")]


def test_a_survey_cannot_borrow_the_sensors_of_another_field(world):
    _study(world)
    assert "sensor_state_differs" not in world.codes()
    world.rows["field_surveys"][0]["environment_series_id"] = "ENV_SYN_002"
    assert [p["where"] for p in world.inspect().problems if p["code"] == "sensor_state_differs"] == ["field_surveys:SUR_SYN_001"]


def test_one_series_belongs_to_one_field(world):
    world.reading(START, 88)
    world.reading(START + HOUR, 88, field_id="FARM_SYN_001_F02")
    assert "codes_do_not_match" in codes(world)[0]


def exposure(world, hours, rule=BLIGHT, gap=HOUR):
    return E.exposure(codes(world)[1], rule.conditions, START, START + hours * HOUR, gap)


def test_one_reading_shows_no_duration(world):
    world.reading(START, 95)
    assert exposure(world, 24) == {"readings": {"relative_humidity": 1}, "hours_in_period": 24.0, "hours_known": 0, "hours_unknown": 24.0, "hours_held": 0, "longest_hours_held": 0.0}


def test_time_counts_only_between_close_readings(world):
    for h in (0, 1, 2, 10, 11):  # eight silent hours in between
        world.reading(START + h * HOUR, 95)
    found = exposure(world, 12)
    assert (found["hours_known"], found["hours_held"], found["longest_hours_held"], found["hours_unknown"]) == (3.0, 3.0, 2.0, 9.0)
    assert exposure(world, 12, gap=timedelta(hours=8))["hours_held"] == 11.0  # the agreed gap decides, so it has no default


def test_the_time_of_a_change_is_not_counted_as_held(world):
    for h, value in enumerate((95, 95, 60, 95, 95)):
        world.reading(START + h * HOUR, value)
    found = exposure(world, 4)
    assert (found["hours_known"], found["hours_held"]) == (4.0, 2.0)


def test_all_conditions_must_hold_at_the_same_time(world):
    for h in range(5):
        world.reading(START + h * HOUR, 95 if h < 3 else 60)
        world.reading(START + h * HOUR, 27 if h > 0 else 40, "air_temperature", "AIR_TEMPERATURE", "celsius")
    found = exposure(world, 4, SPOT)
    assert (found["hours_known"], found["hours_held"]) == (4.0, 1.0)


def test_a_missing_sensor_leaves_the_time_unknown(world):
    for h in range(5):
        world.reading(START + h * HOUR, 95)
    assert exposure(world, 4, SPOT)["hours_known"] == 0


def test_two_sensors_for_one_parameter_need_a_decision(world):
    world.reading(START, 95)
    world.reading(START, 60, sensor_id="SEN_SYN_09")
    with pytest.raises(PipelineError, match="More than one sensor"):
        exposure(world, 4)


def test_readings_outside_the_period_are_stale(world):
    for h in range(3):
        world.reading(START - timedelta(days=30) + h * HOUR, 95)
    assert exposure(world, 24)["readings"] == {"relative_humidity": 0}


def test_a_period_and_a_gap_are_needed(world):
    for end, gap in ((START, HOUR), (START + HOUR, timedelta(0))):
        with pytest.raises(PipelineError, match="longer than zero"):
            E.exposure([], BLIGHT.conditions, START, end, gap)


def _study(world, humid=(1, 2), affected=(1, 2), hours=48):
    """Readings in every field before the survey, and one survey for each farm."""
    world.rows["observations"] = [o for o in world.rows["observations"] if o["plant_id"].endswith("P001")]
    for farm, o in enumerate(world.rows["observations"], 1):
        o.update(condition_label="COTTON_BACTERIAL_BLIGHT" if farm in affected else "healthy", environment_series_id=f"ENV_SYN_{farm:03d}", sensor_calibration="calibrated")
        for h in range(hours + 1):
            world.reading(datetime(2027, 8, 7, tzinfo=timezone.utc) + h * HOUR, 95 if farm in humid else 50, farm=farm)
        world.rows["field_surveys"].append(dict.fromkeys(TABLES["field_surveys"], "") | {
            "survey_id": f"SUR_SYN_{farm:03d}", "farm_id": o["farm_id"], "farm_group_id": o["farm_group_id"], "field_id": o["field_id"], "visit_id": o["visit_id"], "crop": "cotton",
            "surveyed_on": "2027-08-10", "condition_label": "COTTON_BACTERIAL_BLIGHT", "selection_method": "random_plants", "plants_inspected": "50", "plants_affected": "4" if farm in affected else "0",
            "confirming_observations": o["observation_id"] if farm in affected else "", "environment_series_id": f"ENV_SYN_{farm:03d}", "data_origin": SYNTHETIC})


def evidence(world, rule=BLIGHT, plan=PLAN):
    i = world.inspect()
    return E.rule_evidence(rule, i.dataset, i.usable, i.decisions, plan)


def test_a_complete_study_is_described_and_gives_no_limit(world):
    _study(world)
    world.confirm_all()
    found = evidence(world)
    assert found["status"] == "DESCRIBED_ONLY" and found["hours_held"] == {"with_disease": [48.0, 48.0], "without_disease": [0.0]}
    assert found["limit_or_risk_level"] == "NEVER_DERIVED_HERE" and "DURATION_NOT_STATED" in found["open_conditions"]
    assert not {"risk", "threshold", "LOW", "MEDIUM", "HIGH"} & set(found)


@pytest.mark.parametrize("missing", list(PLAN))
def test_no_study_without_an_agreed_plan(world, missing):
    _study(world)
    assert evidence(world, plan={**PLAN, missing: None})["reasons"] == ["PLAN_NOT_AGREED"]


@pytest.mark.parametrize("change", [{"window_days": "7"}, {"max_gap_minutes": 0}, {"minimum_farm_groups": -1}, {"window_days": True}, {"agreed_on": "in May"}])
def test_a_plan_with_impossible_values_is_not_an_agreed_plan(world, change):
    _study(world)
    assert evidence(world, plan={**PLAN, **change})["reasons"] == ["PLAN_NOT_AGREED"]


def test_a_survey_counts_only_if_the_plan_is_older(world):
    _study(world)
    world.confirm_all()
    assert evidence(world, plan={**PLAN, "agreed_on": "2027-08-09"})["status"] == "DESCRIBED_ONLY"
    assert evidence(world, plan={**PLAN, "agreed_on": "2027-08-10"})["left_out"] == {"SURVEY_NOT_AFTER_THE_PLAN": 3}


def test_a_label_that_is_only_suspected_does_not_count_even_if_experts_agree(world):
    """For some diseases the experts agree on a name, but the row stays 'suspected' until a laboratory has confirmed it."""
    _study(world)
    world.confirm_all()
    world.rows["observations"][0]["label_certainty"] = "suspected"
    assert evidence(world)["left_out"] == {"DISEASE_NOT_CONFIRMED_BY_EXPERTS": 1}


def test_a_disease_without_expert_approval_does_not_count(world):
    _study(world)
    found = evidence(world)
    assert found["status"] == "NOT_EVALUABLE" and found["left_out"] == {"DISEASE_NOT_CONFIRMED_BY_EXPERTS": 2}


def test_plants_chosen_by_convenience_do_not_count(world):
    _study(world)
    world.confirm_all()
    world.rows["field_surveys"][2]["selection_method"] = "convenience"
    found = evidence(world)
    assert found["left_out"] == {"PLANTS_CHOSEN_BY_CONVENIENCE": 1} and found["reasons"] == ["FIELDS_WITH_AND_WITHOUT_THE_DISEASE_ARE_NEEDED"]


def test_a_field_without_a_history_does_not_count(world):
    _study(world, hours=0)  # one reading for each field
    world.confirm_all()
    found = evidence(world)
    assert found["left_out"] == {"NO_USABLE_HISTORY_BEFORE_THE_SURVEY": 3} and found["status"] == "NOT_EVALUABLE"


def test_readings_after_the_survey_do_not_explain_it(world):
    _study(world)
    world.confirm_all()
    for r in world.rows["environment_readings"]:
        at = datetime.fromisoformat(r["measured_at"]) + timedelta(days=5)
        r.update(measured_at=at.isoformat(), received_at=at.isoformat())
    assert evidence(world)["left_out"] == {"NO_USABLE_HISTORY_BEFORE_THE_SURVEY": 3}


def test_readings_from_the_day_of_the_survey_do_not_count(world):
    _study(world)
    world.confirm_all()
    for s in world.rows["field_surveys"]:
        s["surveyed_on"] = "2027-08-08"
    assert evidence(world)["hours_held"]["with_disease"] == [18.0, 18.0]  # from 05:30 on 7 August to the last full reading before midnight in India


def test_the_history_of_another_field_does_not_count(world):
    _study(world)
    world.confirm_all()
    world.rows["field_surveys"][0]["environment_series_id"] = "ENV_SYN_002"
    assert evidence(world)["left_out"] == {"NO_USABLE_HISTORY_BEFORE_THE_SURVEY": 1}


def test_a_field_where_somebody_saw_the_disease_is_not_a_field_without_it(world):
    """The counted plants may be fine while a sick plant stands beside them. Such a field belongs to neither group."""
    _study(world)
    world.confirm_all()
    assert evidence(world)["left_out"] == {}
    healthy = world.rows["observations"][2]
    seen = {**healthy, "observation_id": "OBS_SYN_0099", "plant_id": "FARM_SYN_003_P099", "image_ids": "", "condition_label": "COTTON_BACTERIAL_BLIGHT", "label_certainty": "suspected",
            "expert_verification": "not_reviewed"}
    world.rows["observations"].append(seen)
    assert world.codes() == set() and evidence(world)["left_out"] == {"DISEASE_SEEN_OUTSIDE_THE_COUNT": 1}
    seen.update(visit_id="FARM_SYN_003_V0", observed_on="2027-07-10")  # another visit says nothing about this day
    assert evidence(world)["left_out"] == {}


def test_too_few_farms_are_not_evaluated(world):
    _study(world)
    world.confirm_all()
    assert evidence(world, plan={**PLAN, "minimum_farm_groups": 10})["reasons"] == ["TOO_FEW_FARM_GROUPS"]


def test_made_up_readings_are_refused_among_real_ones(world):
    world.reading(START, 88)
    real = as_real(world)
    real.rows["environment_readings"][0]["data_origin"] = SYNTHETIC
    assert any(p["code"] == "synthetic_in_real_data" and "RDG" in p["where"] for p in real.inspect().problems)


def test_a_sensor_is_compared_with_a_reference_without_a_verdict():
    found = E.against_reference([(81, 80), (83, 80), (79, 80), (85, 80)])
    assert found == {"pairs": 4, "mean_difference": 2.0, "spread": 2.582, "largest_difference": 5, "limits_of_agreement_95": [-3.061, 7.061]}
    with pytest.raises(PipelineError):
        E.against_reference([(80, 80)])
