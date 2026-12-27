"""Environmental assessments: validation, data quality, evidence, separation from disease risk, and the HTTP contract.

All readings are made up (tests/synthetic_telemetry.py). Nothing here was measured in a field.
"""

import ast
import copy
import dataclasses
import glob
import json
import os
import re
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from synthetic_telemetry import SCENARIOS, UNITS, at, message, reading

from app.core.config import Settings
from app.core.metrics import metrics
from app.main import app
from app.schemas.environment import EnvironmentalAssessmentRequest, EnvironmentalAssessmentResponse
from app.services.environmental_intelligence import engine, quality, rules
from app.services.environmental_intelligence.parameters import PARAMETERS
from app.services.knowledge import KnowledgeBase

URL = "/v1/environmental-assessments"
NOW = datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc)
SOIL = "soil_temperature"
_MODULE = os.path.dirname(rules.__file__)


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase(Settings().knowledge_base_dir)


@pytest.fixture
def client(kb):
    app.state.knowledge_base = kb
    return TestClient(app, raise_server_exceptions=False)


def _ask(kb, readings=None, scenario="valid", now=NOW, **more):
    body = message(scenario, NOW, **more)
    if readings is not None:
        body["readings"] = readings
    return engine.assess(kb, EnvironmentalAssessmentRequest(**body), now)


def _one(kb, parameter=SOIL, minutes_ago=1, crop="cotton", location=None, **change):
    """The quality and the interpretation of a single reading."""
    result = _ask(kb, [reading(parameter, NOW, minutes_ago, **change)], crop=crop, location=location)
    return result.sensor_quality[0], next(i for i in result.environmental_interpretation if i.parameters == [parameter])


def _codes(item):
    return [i.code for i in item.issues]


# --- 1. Validation of single readings


@pytest.mark.parametrize("parameter", list(UNITS))
def test_all_six_parameters_accept_a_normal_reading(kb, parameter):
    found, _ = _one(kb, parameter)
    assert (found.status, found.issues, found.usable_for_interpretation) == ("VALID", [], True)


@pytest.mark.parametrize("change,status,code", [
    ({"value": None}, "MISSING", "NO_VALUE"),
    ({"value": "36.0"}, "INVALID", "NOT_A_NUMBER"),
    ({"value": True}, "INVALID", "NOT_A_NUMBER"),
    ({"value": [36]}, "INVALID", "NOT_A_NUMBER"),
    ({"value": {"a": 1}}, "INVALID", "NOT_A_NUMBER"),
    ({"value": float("nan")}, "INVALID", "NOT_FINITE"),
    ({"value": float("inf")}, "INVALID", "NOT_FINITE"),
    ({"value": 10 ** 400}, "INVALID", "NOT_FINITE"),
    ({"value": -127}, "INVALID", "PHYSICALLY_IMPOSSIBLE"),
    ({"value": 101}, "INVALID", "PHYSICALLY_IMPOSSIBLE"),
    ({"value": 71}, "SUSPICIOUS", "UNUSUAL_VALUE"),
    ({"unit": "fahrenheit"}, "INVALID", "UNSUPPORTED_UNIT"),
    ({"unit": None}, "INVALID", "NO_UNIT"),
    ({"measurement_type": None}, "INVALID", "NO_MEASUREMENT_TYPE"),
    ({"measurement_type": "AIR_TEMPERATURE"}, "INVALID", "UNSUPPORTED_MEASUREMENT_TYPE"),
    ({"quality": {"error_flag": True}}, "INVALID", "SENSOR_ERROR"),
    ({"calibration_status": "UNCALIBRATED"}, "UNCALIBRATED", "NOT_CALIBRATED"),
    ({"calibration_status": "EXPIRED"}, "UNCALIBRATED", "NOT_CALIBRATED"),
    ({"calibration_status": "UNKNOWN"}, "UNCALIBRATED", "CALIBRATION_UNKNOWN"),
    ({"measured_at": "yesterday"}, "INVALID", "INVALID_TIMESTAMP"),
    ({"measured_at": "2026-12-26T05:59:00"}, "INVALID", "INVALID_TIMESTAMP"),
    ({"measured_at": 1798264740}, "INVALID", "INVALID_TIMESTAMP"),
    ({"measured_at": "0001-01-01T00:00:00+14:00"}, "INVALID", "INVALID_TIMESTAMP"),
    ({"measured_at": "2026-12-26T06:30:00Z"}, "INVALID", "FUTURE_TIMESTAMP"),
    ({"measured_at": "2026-12-25T06:00:00Z"}, "STALE", "TOO_OLD"),
])
def test_a_bad_reading_gets_its_own_status_and_is_never_interpreted(kb, change, status, code):
    found, said = _one(kb, **change)
    assert (found.status, found.usable_for_interpretation) == (status, False)
    assert code in _codes(found)
    assert (said.status, said.reasons, said.observed_value, said.condition) == ("NOT_ASSESSED", [status], None, None)


def test_a_reading_without_its_calibration_status_counts_as_unknown(kb):
    row = reading(SOIL, NOW)
    del row["calibration_status"]
    assert _codes(_ask(kb, [row]).sensor_quality[0]) == ["CALIBRATION_UNKNOWN"]


@pytest.mark.parametrize("parameter,kind", [(p, k) for p, kinds in PARAMETERS.items() for k in kinds])
def test_every_limit_is_inclusive_and_impossible_is_separate_from_unusual(kb, parameter, kind):
    m = PARAMETERS[parameter][kind]
    status = lambda v: _one(kb, parameter, value=v, measurement_type=kind, unit=m.unit)[0].status  # noqa: E731
    assert status(m.lowest - 0.01) == "INVALID"
    assert status(m.lowest) != "INVALID"
    if m.highest is not None:
        assert status(m.highest) != "INVALID"
        assert status(m.highest + 0.01) == "INVALID"
    for limit, step in ((m.check_below, -0.01), (m.check_above, 0.01)):
        if limit is not None:
            assert status(limit) == "VALID"
            assert status(limit + step) == "SUSPICIOUS"


@pytest.mark.parametrize("parameter,wrong", [
    ("light_intensity", "umol_m2_s"), ("light_intensity", "w_m2"), ("relative_humidity", "g_m3"), ("soil_moisture", "adc_count"),
    ("leaf_wetness", "percent"), ("air_temperature", "kelvin"),
])
def test_units_are_never_converted_or_mixed_up(kb, parameter, wrong):
    assert _codes(_one(kb, parameter, unit=wrong)[0]) == ["UNSUPPORTED_UNIT"]


@pytest.mark.parametrize("parameter", ["soil_moisture", "leaf_wetness"])
def test_a_raw_signal_stays_uncalibrated_whatever_the_sender_claims(kb, parameter):
    found, said = _one(kb, parameter, value=2310, unit="adc_count", measurement_type="RAW_ADC", calibration_status="CALIBRATED")
    assert (found.status, _codes(found)) == ("UNCALIBRATED", ["RAW_SIGNAL"])
    assert said.status == "NOT_ASSESSED"


def test_the_most_serious_issue_decides_and_all_are_listed(kb):
    result = _ask(kb, [reading(SOIL, NOW, 24 * 60, value=71, calibration_status="UNKNOWN")])
    assert result.sensor_quality[0].status == "STALE"
    assert result.stale_parameters == result.suspicious_parameters == result.uncalibrated_parameters == [SOIL]


def test_an_unsupported_parameter_does_not_hide_the_others(kb):
    rain = {**reading("air_temperature", NOW), "parameter": "rainfall", "unit": "mm", "measurement_type": "RAINFALL"}
    result = _ask(kb, [rain, reading(SOIL, NOW)])
    assert [q.status for q in result.sensor_quality] == ["INVALID", "VALID"]
    assert (result.unsupported_parameters, result.invalid_parameters, result.interpretation_possible) == (["rainfall"], [], True)


# --- 2. Time


def test_each_parameter_has_its_own_configurable_age_limit(kb, monkeypatch):
    limits = Settings().sensor_max_age_seconds
    assert set(limits) == set(PARAMETERS) and len(set(limits.values())) > 1
    for name, limit in limits.items():
        for seconds, expected in ((limit, "VALID"), (limit + 1, "STALE")):
            moment = (NOW - timedelta(seconds=seconds)).isoformat()
            assert _one(kb, name, measured_at=moment)[0].status == expected, name
    monkeypatch.setenv("SENSOR_MAX_AGE_MINUTES_SOIL_TEMPERATURE", "5")
    assert Settings().sensor_max_age_seconds[SOIL] == 300
    monkeypatch.setenv("SENSOR_MAX_AGE_MINUTES_SOIL_TEMPERATURE", "0")
    with pytest.raises(ValueError):
        Settings()


def test_measurement_ingestion_and_delay_are_three_different_times(kb):
    result = _ask(kb, [reading(SOIL, NOW, 50)], timestamp=at(NOW, 45), received_at=at(NOW, 10))
    found = result.sensor_quality[0]
    assert (found.seconds_since_measurement, found.seconds_since_ingestion, found.reporting_delay_seconds) == (3000, 600, 2400)


def test_a_late_message_is_stale_even_if_it_has_just_arrived(kb):
    found = _ask(kb, [reading(SOIL, NOW, 600)], timestamp=at(NOW, 599), received_at=at(NOW)).sensor_quality[0]
    assert (found.status, found.seconds_since_ingestion) == ("STALE", 0)


def test_a_result_becomes_stale_when_time_passes(kb):
    assert _ask(kb).stale_parameters == []
    assert _ask(kb, now=NOW + timedelta(days=1)).stale_parameters == list(PARAMETERS)


def test_without_its_own_time_a_reading_uses_the_message_time_and_says_so(kb):
    row = reading(SOIL, NOW)
    del row["measured_at"]
    found = _ask(kb, [row]).sensor_quality[0]
    assert (found.status, _codes(found), found.seconds_since_measurement) == ("VALID", ["MESSAGE_TIME_USED"], 0)


def test_a_small_clock_error_is_accepted_and_a_large_one_is_not(kb):
    assert _one(kb, measured_at=at(NOW, -1))[0].status == "VALID"
    assert _one(kb, measured_at=at(NOW, -3))[0].status == "INVALID"


def test_a_measurement_later_than_its_message_is_suspicious(kb):
    found = _ask(kb, [reading(SOIL, NOW, 1)], timestamp=at(NOW, 30)).sensor_quality[0]
    assert (found.status, _codes(found)) == ("SUSPICIOUS", ["CLOCKS_DISAGREE"])


def test_problems_with_the_message_times_are_warnings(kb):
    codes = lambda **t: [w.code for w in _ask(kb, **t).warnings]  # noqa: E731
    assert "MESSAGE_TIME_IN_FUTURE" in codes(timestamp=at(NOW, -60))
    result = _ask(kb, received_at=at(NOW, -60))
    assert "RECEIVED_TIME_IN_FUTURE" in [w.code for w in result.warnings]
    assert {q.seconds_since_ingestion for q in result.sensor_quality} == {None}
    assert "RECEIVED_BEFORE_SENT" in codes(received_at=at(NOW, 60))


def test_other_time_zones_are_read_correctly(kb):
    assert _one(kb, measured_at="2026-12-26T11:29:00+05:30")[0].seconds_since_measurement == 60


# --- 3. Several readings of one sensor


def test_only_the_newest_reading_is_used_and_a_late_one_is_marked(kb):
    result = _ask(kb, scenario="out_of_order")
    late = result.sensor_quality[-1]
    assert (_codes(late), late.is_current, late.usable_for_interpretation) == (["OUT_OF_ORDER"], False, False)
    assert [i.observed_value for i in result.environmental_interpretation if i.parameters == [SOIL]] == [36.0]


def test_an_older_good_reading_never_replaces_a_bad_new_one(kb):
    result = _ask(kb, [reading(SOIL, NOW, 5), reading(SOIL, NOW, 1, value=None)])
    assert [q.is_current for q in result.sensor_quality] == [False, True]
    assert (result.missing_parameters.count(SOIL), result.interpretation_possible) == (1, False)


def test_an_exact_copy_is_ignored(kb):
    result = _ask(kb, scenario="duplicate")
    assert (_codes(result.sensor_quality[-1]), result.sensor_quality[-1].is_current) == (["DUPLICATE_READING"], False)
    assert (result.data_quality_status, result.interpretation_possible) == ("COMPLETE", True)


def test_different_values_for_one_moment_make_both_suspicious(kb):
    result = _ask(kb, scenario="conflicting")
    assert [q.status for q in result.sensor_quality if q.parameter == SOIL] == ["SUSPICIOUS"] * 2
    assert result.suspicious_parameters == [SOIL]


def test_two_sensors_are_judged_alone_and_never_averaged(kb):
    result = _ask(kb, [reading(SOIL, NOW), reading(SOIL, NOW, sensor_id="B", value=20)])
    said = [i for i in result.environmental_interpretation if i.parameters == [SOIL]]
    assert [(i.sensor_id, i.observed_value, i.status) for i in said] == [
        ("SYNTHETIC-soil_temperature", 36.0, "DESCRIBED"), ("B", 20.0, "INSUFFICIENT_EVIDENCE")]
    assert "SEVERAL_SENSORS" in [w.code for w in result.warnings]


def test_a_reading_with_an_unreadable_time_stays_in_view(kb):
    result = _ask(kb, [reading(SOIL, NOW), reading(SOIL, NOW, measured_at="?")])
    assert (result.invalid_parameters, result.data_quality_status, result.interpretation_possible) == ([SOIL], "PARTIAL", True)


# --- 4. Quality of the whole message


@pytest.mark.parametrize("scenario,status,lists", [
    ("valid", "COMPLETE", {}),
    ("missing", "PARTIAL", {"missing": [SOIL, "leaf_wetness"]}),
    ("null_value", "PARTIAL", {"missing": [SOIL]}),
    ("stale", "PARTIAL", {"stale": [SOIL]}),
    ("invalid", "PARTIAL", {"invalid": ["relative_humidity"]}),
    ("sensor_error", "PARTIAL", {"invalid": [SOIL]}),
    ("uncalibrated", "PARTIAL", {"uncalibrated": [SOIL]}),
    ("raw_signal", "PARTIAL", {"uncalibrated": ["soil_moisture"]}),
    ("suspicious", "PARTIAL", {"suspicious": [SOIL]}),
    ("out_of_order", "COMPLETE", {}),
    ("duplicate", "COMPLETE", {}),
    ("conflicting", "PARTIAL", {"suspicious": [SOIL]}),
    ("other_sensors", "COMPLETE", {}),
])
def test_every_scenario_gives_the_right_summary(kb, scenario, status, lists):
    result = _ask(kb, scenario=scenario)
    assert result.data_quality_status == status
    for name in ("missing", "stale", "suspicious", "invalid", "uncalibrated"):
        assert getattr(result, f"{name}_parameters") == lists.get(name, []), name
    assert len(result.environmental_interpretation) == 6


def test_the_scenario_table_above_is_complete():
    marks = test_every_scenario_gives_the_right_summary.pytestmark
    assert {row[0] for row in marks[0].args[1]} == set(SCENARIOS)


def test_no_reading_at_all_is_a_safe_answer(kb):
    result = _ask(kb, [])
    assert (result.data_quality_status, result.interpretation_possible) == ("NOT_USABLE", False)
    assert result.interpretation_blockers == ["MISSING"]
    assert result.missing_parameters == list(PARAMETERS)
    assert result.evidence == []


def test_the_reasons_say_why_nothing_was_described(kb):
    result = _ask(kb, [reading(SOIL, NOW, value=20), reading("light_intensity", NOW)])
    assert result.interpretation_blockers == ["MISSING", "NO_RULE_FOR_THIS_MEASUREMENT", "VALUE_NOT_COVERED"]


def test_simulated_and_manual_data_are_always_labelled(kb):
    for origin, code in (("SIMULATED", "SIMULATED_DATA"), ("MANUAL", "MANUAL_DATA"), ("SENSOR", None)):
        result = _ask(kb, data_origin=origin)
        assert result.data_origin == origin
        assert {w.code for w in result.warnings} & {"SIMULATED_DATA", "MANUAL_DATA"} == ({code} if code else set())


# --- 5. Interpretation


@pytest.mark.parametrize("crop,parameter,inside,outside,rule", [
    ("cotton", "relative_humidity", (85, 88, 100), (84.99, 50), "ENV-COT-RH-HIGH"),
    ("cotton", SOIL, (35, 37, 39), (34.99, 39.01, 30, 28), "ENV-COT-SOILT-HIGH"),
    ("groundnut", SOIL, (30, 33, 35), (29.99, 35.01), "ENV-GNT-SOILT-HIGH"),
])
def test_rules_speak_only_inside_the_range_of_the_source(kb, crop, parameter, inside, outside, rule):
    for value in inside:
        said = _one(kb, parameter, crop=crop, value=value)[1]
        assert (said.status, said.rule_id, said.observed_value, said.crop) == ("DESCRIBED", rule, value, crop)
        assert said.evidence_claim_ids and said.source_ids and said.limitations and said.condition
        assert (said.verification_status, said.geographic_scope) == ("NOT_EXPERT_APPROVED", "INDIA_INCLUDING_GUJARAT")
    for value in outside:
        said = _one(kb, parameter, crop=crop, value=value)[1]
        assert (said.status, said.reasons, said.condition, said.rule_id) == ("INSUFFICIENT_EVIDENCE", ["VALUE_NOT_COVERED"], None, None)


@pytest.mark.parametrize("crop,parameter", [
    *((c, p) for c in ("cotton", "groundnut") for p in ("air_temperature", "soil_moisture", "light_intensity", "leaf_wetness")),
    ("groundnut", "relative_humidity"),
])
def test_where_no_evidence_exists_nothing_is_said(kb, crop, parameter):
    said = _one(kb, parameter, crop=crop)[1]
    assert (said.status, said.reasons, said.interpretation) == (
        "INSUFFICIENT_EVIDENCE", ["NO_RULE_FOR_THIS_MEASUREMENT"], rules.NOTHING_SAID)


def test_the_two_crops_do_not_share_rules(kb):
    assert _one(kb, SOIL, crop="cotton", value=32)[1].status == "INSUFFICIENT_EVIDENCE"
    assert _one(kb, SOIL, crop="groundnut", value=38)[1].status == "INSUFFICIENT_EVIDENCE"


def test_every_number_in_a_rule_is_in_the_statement_behind_it(kb):
    assert len({r.rule_id for r in rules.RULES}) == len(rules.RULES) == 3
    for rule in rules.RULES:
        assert rules.claims_of(kb, rule), rule.rule_id
        for entry_id, text in rule.statements:
            numbers = {float(n) for n in re.findall(r"\d+", text)}
            assert {n for n in (rule.lowest, rule.highest) if n is not None} <= numbers, rule.rule_id
        assert rule.unit == PARAMETERS[rule.parameter][rule.measurement_type].unit


def test_evidence_lists_every_claim_with_its_sources(kb):
    result = _ask(kb)
    named = {c for i in result.environmental_interpretation for c in i.evidence_claim_ids}
    assert {e.claim_id for e in result.evidence} == named and len(named) == 3
    for entry in result.evidence:
        assert entry.sources and all(s.source_id in kb.sources and s.url.startswith("http") for s in entry.sources)
    assert "EVIDENCE_IDS_ARE_NOT_FINDINGS" in [w.code for w in result.warnings]


def _damage(kb, change):
    copied = copy.deepcopy(kb)
    entry = copied.entries["COTTON_ROOT_ROT"]
    change(copied, entry, entry["favourable_conditions"]["points"][0])
    return copied


@pytest.mark.parametrize("change", [
    lambda kb, entry, point: point.update(text="Hot soil of about 34 to 39 C"),
    lambda kb, entry, point: point.update(review_note="Sources disagree.", review_reason="conflicting_sources"),
    lambda kb, entry, point: point.update(basis="unverified"),
    lambda kb, entry, point: point.update(sources=[]),
    lambda kb, entry, point: point.update(sources=["SRC_NOBODY"]),
    lambda kb, entry, point: point.update(sources=["SRC_T_ROOT"]),  # Tamil Nadu only
    lambda kb, entry, point: [kb.sources[s].update(read_level="abstract") for s in point["sources"]],
    lambda kb, entry, point: [kb.sources[s].update(evidence_quality="commercial_reference") for s in point["sources"]],
    lambda kb, entry, point: entry["favourable_conditions"]["points"].clear(),
    lambda kb, entry, point: kb.entries.pop("COTTON_ROOT_ROT"),
], ids=["changed", "conflict", "unverified", "no_source", "unknown_source", "other_state", "not_read", "commercial", "gone", "no_entry"])
def test_a_rule_stops_when_its_evidence_no_longer_holds(kb, change):
    result = _ask(_damage(kb, change), [reading(SOIL, NOW)])
    said = next(i for i in result.environmental_interpretation if i.parameters == [SOIL])
    assert (said.status, said.reasons, said.condition) == ("INSUFFICIENT_EVIDENCE", ["EVIDENCE_WITHDRAWN"], None)
    assert result.evidence == []


def test_a_rule_cannot_borrow_evidence_from_the_other_crop(kb):
    rule = next(r for r in rules.RULES if r.crop == "groundnut")
    assert rules.claims_of(kb, rule)
    assert rules.claims_of(kb, dataclasses.replace(rule, crop="cotton")) is None


def test_another_state_gets_no_description(kb):
    result = _ask(kb, location={"state": "Punjab"})
    assert (result.interpretation_possible, result.evidence, result.data_quality_status) == (False, [], "COMPLETE")
    assert "REGION_NOT_COVERED" in result.interpretation_blockers
    assert "REGION_NOT_COVERED" in [w.code for w in result.warnings]


def test_gujarat_is_accepted_and_a_missing_state_is_pointed_out(kb):
    for state in ("Gujarat", "GUJARAT "):
        assert _ask(kb, location={"state": state, "district": "Junagadh"}).interpretation_possible
    result = _ask(kb)
    assert result.interpretation_possible and "STATE_NOT_GIVEN" in [w.code for w in result.warnings]


def test_a_crop_stage_changes_nothing_but_is_kept(kb):
    plain, staged = _ask(kb), _ask(kb, crop_stage="flowering")
    assert staged.crop_stage == "flowering"
    assert staged.environmental_interpretation == plain.environmental_interpretation


# --- 6. Safety and separation from Phase 7


def test_no_text_names_a_disease_a_risk_or_a_treatment(kb):
    texts = [r.text for r in rules.RULES] + [t for r in rules.RULES for t in r.limitations] + [r.condition for r in rules.RULES]
    texts += [m for _, m in quality.ISSUES.values()] + [rules.NOTHING_SAID, rules.NO_USABLE_READING]
    names = {e[k].casefold() for e in kb.entries.values() for k in ("display_name", "scientific_name") if e[k]}
    bad = re.compile(r"disease|risk|outbreak|infect|pathogen|spray|pesticid|fungicid|insecticid|dose|treat|probab|likely|blight|rot\b|spot|"
                     r"nematode|favou?r|gujarat field", re.I)
    for text in texts:
        assert not bad.search(text), text
        assert not any(n in text.casefold() for n in names), text


def test_the_response_has_no_field_for_risk_diagnosis_or_advice():
    schema = json.dumps(EnvironmentalAssessmentResponse.model_json_schema())
    fields = {k for k in re.findall(r'"([a-z_]+)": \{', schema)}
    assert not [f for f in fields if re.search(r"risk|disease|diagnos|probab|alert|outbreak|recommend|treat|score|confidence", f)]


def test_the_module_needs_no_other_engine_and_no_model():
    allowed = ("app.core.config", "app.schemas.environment", "app.services.claims", "app.services.knowledge",
               "app.services.environmental_intelligence")
    files = glob.glob(os.path.join(_MODULE, "*.py"))
    assert len(files) == 4
    for path in files:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        used = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        used += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        for name in used:
            assert not name.startswith("app.") or name.startswith(allowed), (path, name)
            assert name.split(".")[0] not in ("torch", "requests", "httpx", "socket", "sqlite3"), (path, name)


def test_an_assessment_never_runs_a_model_or_the_recommendation_engine(client, monkeypatch):
    def forbidden(*_a, **_k):
        raise AssertionError("must not be called")
    monkeypatch.setattr("app.services.recommendation_engine.engine.recommend", forbidden)
    monkeypatch.setattr("app.api.recommendation_routes.recommend", forbidden)
    monkeypatch.setattr("app.services.model_manager.ModelManager.get_predictor", forbidden)
    assert client.post(URL, json=message()).status_code == 200


def test_expert_approval_is_never_claimed(kb):
    copied = copy.deepcopy(kb)
    for entry in copied.entries.values():  # even an approved entry does not approve the rule built on it
        entry["review_status"] = "EXPERT_APPROVED"
    for used in (kb, copied):
        result = _ask(used)
        assert result.approved_for_farmer_display is False
        assert {i.verification_status for i in result.environmental_interpretation if i.status == "DESCRIBED"} == {"NOT_EXPERT_APPROVED"}


def test_an_assessment_does_not_change_the_knowledge_base(kb):
    before = copy.deepcopy((kb.entries, kb.sources, kb.index))
    _ask(kb)
    assert before == (kb.entries, kb.sources, kb.index)


# --- 7. Identity


def test_the_same_message_gives_the_same_id_and_a_different_result_another(kb):
    first = _ask(kb)
    assert _ask(kb).model_dump() == first.model_dump()
    assert _ask(kb, now=NOW + timedelta(seconds=30)).assessment_id == first.assessment_id
    others = [_ask(kb, scenario="stale"), _ask(kb, crop="groundnut"), _ask(kb, device_id="other"), _ask(kb, now=NOW + timedelta(days=1)),
              _ask(None), _ask(kb, location={"state": "Gujarat"})]
    assert len({first.assessment_id, *(o.assessment_id for o in others)}) == len(others) + 1


# --- 8. HTTP


@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_scenario_works_over_http(client, scenario, crop):
    response = client.post(URL, json=message(scenario, crop=crop))
    assert response.status_code == 200
    body = EnvironmentalAssessmentResponse.model_validate(response.json())
    assert (body.engine_version, body.schema_version, body.knowledge_base_version) == ("1.0.0", "1.0", "1.3.0")


def _without(key):
    body = message()
    del body[key]
    return body


@pytest.mark.parametrize("body,field", [
    *((_without(k), k) for k in ("crop", "device_id", "farm_id", "timestamp", "readings", "schema_version", "data_origin")),
    (message(crop="wheat"), "crop"),
    (message(schema_version="2.0"), "schema_version"),
    (message(timestamp="not a time SECRET"), "timestamp"),
    (message(timestamp="2026-12-26T06:00:00"), "timestamp"),
    (message(timestamp="2026-12-26"), "timestamp"),
    (message(timestamp=1798264800), "timestamp"),
    (message(received_at="SECRET"), "received_at"),
    (message(device_id="a b SECRET"), "device_id"),
    (message(farm_id="x" * 65), "farm_id"),
    (message(data_origin="REAL"), "data_origin"),
    (message(location={"latitude": 21.5}), "latitude"),
    (message(location={"state": "<b>SECRET</b>"}), "state"),
    (message(password="SECRET"), "password"),
    (message(readings=[{"parameter": "air_temperature", "value": 1}]), "sensor_id"),
    (message(readings=[{"parameter": "A B", "sensor_id": "s"}]), "parameter"),
    (message(readings=[reading(SOIL, NOW, calibration_status="YES")]), "calibration_status"),
    (message(readings=[reading(SOIL, NOW)] * 101), "readings"),
])
def test_a_broken_message_is_refused_without_repeating_it(client, body, field):
    response = client.post(URL, json=body)
    assert response.status_code == 422
    answer = response.json()
    assert (answer["success"], answer["error_code"]) == (False, "INVALID_REQUEST")
    assert "sensor message" in answer["error"]
    assert field in [part for e in answer["detail"] for part in e["loc"]]
    assert "SECRET" not in response.text


@pytest.mark.parametrize("raw", [b"", b"{", b"[]", b"null", b'"x"'])
def test_a_body_that_is_not_a_message_is_refused(client, raw):
    assert client.post(URL, content=raw, headers={"content-type": "application/json"}).status_code == 422


@pytest.mark.parametrize("value", [
    "NaN", "Infinity", "-Infinity", "1e999", "1" + "0" * 400, '"\\ud800"', "[" * 50 + "]" * 50, '"<script>"',
])
def test_strange_values_give_a_clean_answer(client, value):
    raw = json.dumps(message("valid")).replace("36.0", value)
    response = client.post(URL, content=raw, headers={"content-type": "application/json"})
    assert response.status_code == 200
    body = json.loads(response.text, parse_constant=lambda c: pytest.fail(c))
    assert body["invalid_parameters"] == [SOIL] and "script" not in response.text


@pytest.mark.parametrize("stamp", ['"\\ud800"', "{}", "[1]", '"' + "9" * 5000 + '"', '"2026-02-30T00:00:00Z"', "true"])
def test_strange_reading_times_give_a_clean_answer(client, stamp):
    body = message()
    body["readings"] = [{**reading(SOIL, NOW), "measured_at": "MARK"}]
    response = client.post(URL, content=json.dumps(body).replace('"MARK"', stamp), headers={"content-type": "application/json"})
    assert response.status_code == 200
    assert response.json()["sensor_quality"][0]["issues"][0]["code"] == "INVALID_TIMESTAMP"


def test_without_the_knowledge_base_the_readings_are_still_checked(client):
    app.state.knowledge_base = None
    response = client.post(URL, json=message("stale"))
    body = response.json()
    assert (response.status_code, body["stale_parameters"], body["interpretation_possible"]) == (200, [SOIL], False)
    assert body["evidence"] == [] and body["knowledge_base_version"] is None
    assert "KNOWLEDGE_UNAVAILABLE" in [w["code"] for w in body["warnings"]]


def test_metrics_and_logs_hold_no_identifier(client, caplog):
    metrics.reset()
    with caplog.at_level("INFO"):
        client.post(URL, json=message("stale", device_id="DEVICE-77", farm_id="FARM-77"))
    assert metrics.value("ai_environmental_assessments_total", crop="cotton", status="PARTIAL") == 1
    assert "environmental_assessment_completed" in caplog.text
    assert "-77" not in caplog.text + metrics.render()


def test_the_endpoint_is_documented_and_the_older_ones_are_still_there(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "post" in paths[URL]
    assert {"/predict/cotton", "/predict/groundnut", "/v2/predict/{crop}", "/v1/recommendations", "/v1/knowledge", "/health"} <= set(paths)
    assert client.get(URL).status_code == 405


def test_unknown_fields_in_a_reading_are_refused():
    with pytest.raises(ValidationError):
        EnvironmentalAssessmentRequest(**message(readings=[{**reading(SOIL, NOW), "gps": "1,2"}]))
