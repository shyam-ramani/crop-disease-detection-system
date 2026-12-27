"""Disease risk assessments: evidence, sensors, logic, safety and the /v1/disease-risk-assessments contract.

ALL READINGS ARE MADE UP (tests/synthetic_telemetry.py). They test the software only. They are not farm data, not an outbreak and not
a validation for Gujarat. No real rule is complete or approved, so conclusions are only ever reached with a changed test copy of a rule.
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
from synthetic_telemetry import SCENARIOS, UNITS, at, message, reading

from app.core.config import Settings
from app.core.metrics import metrics
from app.main import app
from app.schemas.disease_risk import DiseaseRiskResponse
from app.schemas.environment import EnvironmentalAssessmentRequest
from app.services.claims import KNOWN_IN_GUJARAT, condition_claim
from app.services.disease_risk import assessment, engine, messages, rule_registry, safety
from app.services.disease_risk.rule_registry import NO_RULE, RULES, Condition
from app.services.environmental_intelligence.engine import assess
from app.services.environmental_intelligence.parameters import PARAMETERS
from app.services.knowledge import KnowledgeBase

URL = "/v1/disease-risk-assessments"
NOW = datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc)
GUJARAT = {"state": "Gujarat"}
BLIGHT, TARGET, ROOT_ROT, NEMATODES = (f"COTTON_{n}" for n in ("BACTERIAL_BLIGHT", "TARGET_SPOT", "ROOT_ROT", "ROOT_NEMATODES"))
COLLAR = "GROUNDNUT_COLLAR_ROT"
AIR, HUMIDITY, SOIL = "air_temperature", "relative_humidity", "soil_temperature"
IN, OUT, NOT = "INSIDE_DOCUMENTED_RANGE", "OUTSIDE_DOCUMENTED_RANGE", "NOT_COMPARED"


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase(Settings().knowledge_base_dir)


@pytest.fixture
def client(kb):
    app.state.knowledge_base = kb
    return TestClient(app, raise_server_exceptions=False)


def _environment(kb, readings=None, scenario="valid", now=NOW, **more):
    body = {"location": GUJARAT, **message(scenario, NOW), **more}
    if readings is not None:
        body["readings"] = readings
    return assess(kb, EnvironmentalAssessmentRequest(**body), now)


def _risk(kb, readings=None, ids=None, **more):
    return engine.assess_risk(kb, _environment(kb, readings, **more), ids)


def _values(**values):
    return [reading(p, NOW, value=v) for p, v in values.items()]


def _one(kb, disease_id, readings=None, **more):
    more.setdefault("crop", "groundnut" if disease_id.startswith("GROUNDNUT") else "cotton")
    return _risk(kb, readings, [disease_id], **more).diseases[0]


def _codes(item):
    return [r.code for r in item.reasons]


def _results(item):
    return {c.parameter: c.result for c in item.conditions}


# --- 1. The registry and its evidence


def test_every_entry_has_a_rule_or_a_reason(kb):
    assert set(RULES) | set(NO_RULE) == set(kb.entries) and not set(RULES) & set(NO_RULE)
    assert set(RULES) == {BLIGHT, TARGET, ROOT_ROT, NEMATODES, COLLAR}
    assert len({r.rule_id for r in RULES.values()}) == len(RULES)
    assert {k for k, _ in NO_RULE.values()} == set(rule_registry.STATUS_OF_CLASS)


def test_every_number_of_a_rule_stands_in_a_usable_statement_about_this_disease(kb):
    for disease_id, rule in RULES.items():
        claim = condition_claim(kb, rule.crop, disease_id, rule.statement)
        assert claim and claim.problem is None and claim.scope == "INDIA_INCLUDING_GUJARAT", disease_id
        assert kb.entries[disease_id]["geographic_evidence"]["gujarat"] in KNOWN_IN_GUJARAT
        numbers = {float(n) for n in re.findall(r"\d+", claim.text)}
        assert rule.conditions
        for c in rule.conditions:
            assert {n for n in (c.lowest, c.highest) if n is not None} <= numbers, disease_id
            assert PARAMETERS[c.parameter][c.measurement_type].unit == c.unit


def test_no_real_rule_is_complete_or_approved():
    for rule in RULES.values():
        assert rule.expert_approved is False
        assert "DURATION_NOT_STATED" in [code for code, _ in rule.open_conditions] and len(rule.open_conditions) == 2


def test_reasons_agree_with_the_knowledge_base(kb):
    """The classes were given by hand. These checks find the obvious mistakes."""
    for disease_id, (kind, _) in NO_RULE.items():
        entry = kb.entries[disease_id]
        points = entry["favourable_conditions"]["points"]
        claims = [condition_claim(kb, entry["crop"], disease_id, p["text"]) for p in points]
        if kind == "CONFLICTING_EVIDENCE":
            assert any(c.strength == "conflicting" for c in claims), disease_id
        elif kind == "UNVERIFIED":
            assert claims and all(c.problem == "NOT_READ_IN_FULL" for c in claims), disease_id
        elif kind == "NOT_DISEASE_SPECIFIC":
            assert entry["category"] in ("physiological", "pest", "abiotic", "nutrient", "unknown"), disease_id
        elif kind == "GEOGRAPHICALLY_LIMITED":
            unknown = entry["geographic_evidence"]["gujarat"] not in KNOWN_IN_GUJARAT
            assert unknown or all(c.scope != "INDIA_INCLUDING_GUJARAT" for c in claims if re.search(r"\d", c.text)), disease_id
        else:
            assert entry["category"] not in ("physiological", "pest", "abiotic", "nutrient", "unknown"), disease_id


def _damaged(kb, change):
    copied = copy.deepcopy(kb)
    entry = copied.entries[TARGET]
    change(copied, entry, entry["favourable_conditions"]["points"][0])
    return copied


@pytest.mark.parametrize("change,status,code", [
    (lambda kb, e, p: p.update(text="24 to 30 C"), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: e["favourable_conditions"]["points"].clear(), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: p.update(sources=[]), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: p.update(sources=["SRC_NOBODY"]), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: p.update(basis="unverified"), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: p.update(review_note="?", review_reason="not_local_evidence"), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: p.update(review_note="?", review_reason="conflicting_sources"), "CONFLICTING_EVIDENCE", "EVIDENCE_CONFLICT"),
    (lambda kb, e, p: p.update(sources=["SRC_EPPO_A"]), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),  # worldwide only
    (lambda kb, e, p: p.update(sources=["SRC_T_ROOT"]), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),  # Tamil Nadu only
    (lambda kb, e, p: kb.sources["SRC_CICR"].update(read_level="abstract"), "INSUFFICIENT_EVIDENCE", "EVIDENCE_WITHDRAWN"),
    (lambda kb, e, p: e["geographic_evidence"].update(gujarat="wider_area_only"), "GEOGRAPHIC_SCOPE_MISMATCH", "GUJARAT_NOT_ESTABLISHED"),
    (lambda kb, e, p: kb.entries.pop(TARGET), "UNSUPPORTED_DISEASE", "NOT_IN_KNOWLEDGE_BASE"),
], ids=["changed", "gone", "no_source", "unknown_source", "unverified", "open_question", "conflict", "international", "other_state",
        "not_read", "not_in_gujarat", "no_entry"])
def test_a_rule_stops_when_its_evidence_no_longer_holds(kb, change, status, code):
    result = _risk(_damaged(kb, change), ids=[TARGET])
    item = result.diseases[0]
    assert (item.status, _codes(item), item.conditions, result.evidence) == (status, [code], [], [])


def test_evidence_is_traceable_to_the_source(kb):
    result = _risk(kb)
    assert {e.claim_id for e in result.evidence} == {c for d in result.diseases for c in d.evidence_claim_ids} and len(result.evidence) == 4
    assert all(e.claim_id.startswith(e.knowledge_entry_id + "/favourable_conditions/") and e.sources for e in result.evidence)


# --- 2. Entries without a rule


@pytest.mark.parametrize("disease_id,status,kind", [
    ("GROUNDNUT_ROSETTE", "GEOGRAPHIC_SCOPE_MISMATCH", "GEOGRAPHICALLY_LIMITED"),
    ("COTTON_LEAF_VARIEGATION", "UNSUPPORTED_DISEASE", "NOT_DISEASE_SPECIFIC"),
    ("GROUNDNUT_IRON_CHLOROSIS", "UNSUPPORTED_DISEASE", "NOT_DISEASE_SPECIFIC"),
    ("GROUNDNUT_LATE_LEAF_SPOT", "CONFLICTING_EVIDENCE", "CONFLICTING_EVIDENCE"),
    ("GROUNDNUT_EARLY_LEAF_SPOT", "INSUFFICIENT_EVIDENCE", "INSUFFICIENT_EVIDENCE"),
    ("GROUNDNUT_AFLATOXIN_RISK", "INSUFFICIENT_EVIDENCE", "UNVERIFIED"),
    ("GROUNDNUT_WEB_BLOTCH", "GEOGRAPHIC_SCOPE_MISMATCH", "GEOGRAPHICALLY_LIMITED"),
])
def test_an_entry_without_a_rule_gives_a_safe_answer(kb, disease_id, status, kind):
    item = _one(kb, disease_id)
    assert (item.status, _codes(item), item.evidence_class, item.rule_id, item.conditions) == (status, [kind], kind, None, [])


@pytest.mark.parametrize("disease_id", [i for i in NO_RULE])
def test_no_entry_without_a_rule_is_ever_compared(kb, disease_id):
    item = _one(kb, disease_id)
    assert item.status != "ASSESSMENT_AVAILABLE" and not item.conditions and not item.evidence_claim_ids and item.reasons


def test_an_entry_that_nobody_classified_counts_as_insufficient(kb, monkeypatch):
    monkeypatch.delitem(NO_RULE, "COTTON_RUST")
    item = _one(kb, "COTTON_RUST")
    assert (item.status, item.evidence_class) == ("INSUFFICIENT_EVIDENCE", "INSUFFICIENT_EVIDENCE")


@pytest.mark.parametrize("disease_id", ["COTTON_NOTHING", "bacterial_blight", "leaf_spot_combined", "nutrition_deficiency", "healthy", COLLAR])
def test_unknown_names_model_labels_and_other_crops_are_unsupported(kb, disease_id):
    item = _risk(kb, ids=[disease_id], crop="cotton").diseases[0]
    assert (item.status, _codes(item), item.conditions) == ("UNSUPPORTED_DISEASE", ["NOT_IN_KNOWLEDGE_BASE"], [])


def test_the_default_is_every_disease_of_the_crop_with_a_rule(kb):
    for crop, expected in (("cotton", {BLIGHT, TARGET, ROOT_ROT, NEMATODES}), ("groundnut", {COLLAR})):
        result = _risk(kb, crop=crop)
        assert {d.disease_id for d in result.diseases} == expected
        listed = {d.disease_id for d in result.diseases_without_rule}
        assert listed | expected == {i for i, e in kb.entries.items() if e["crop"] == crop}
    assert len(_risk(kb, ids=[TARGET, TARGET]).diseases) == 1


# --- 3. Comparison


@pytest.mark.parametrize("disease_id,parameter,inside,outside", [
    (BLIGHT, HUMIDITY, (85, 100), (84.9,)),
    (TARGET, HUMIDITY, (85.1, 100), (85, 40)),
    (TARGET, AIR, (25, 30), (24.9, 30.1)),
    (ROOT_ROT, SOIL, (35, 39), (34.9, 39.1)),
    (NEMATODES, SOIL, (28, 32), (27.9, 32.1)),
    (COLLAR, SOIL, (30, 35), (29.9, 35.1)),
])
def test_the_edges_of_every_range(kb, disease_id, parameter, inside, outside):
    for values, expected in ((inside, IN), (outside, OUT)):
        for value in values:
            assert _results(_one(kb, disease_id, _values(**{parameter: value})))[parameter] == expected, value


def test_high_humidity_alone_is_no_risk(kb):
    result = _risk(kb, _values(relative_humidity=95))
    assert result.assessment_status == "INSUFFICIENT_EVIDENCE" and result.risk_category == "NOT_AVAILABLE"
    blight, target = result.diseases[0], result.diseases[1]
    assert (blight.status, blight.environmental_match) == ("INSUFFICIENT_EVIDENCE", None)
    assert (target.status, _results(target)) == ("INSUFFICIENT_DATA", {AIR: NOT, HUMIDITY: IN})


def test_high_soil_temperature_alone_is_no_risk(kb):
    for crop, disease_id, value in (("cotton", ROOT_ROT, 37), ("groundnut", COLLAR, 33)):
        item = _one(kb, disease_id, _values(soil_temperature=value), crop=crop)
        assert _results(item) == {SOIL: IN}
        assert item.status in ("CONFLICTING_EVIDENCE", "INSUFFICIENT_EVIDENCE") and item.environmental_match is None


def test_even_if_every_value_fits_there_is_no_conclusion(kb):
    item = _one(kb, TARGET, _values(air_temperature=28, relative_humidity=95, leaf_wetness=1.0))
    assert _results(item) == {AIR: IN, HUMIDITY: IN}
    assert (item.status, item.environmental_match) == ("INSUFFICIENT_EVIDENCE", None)
    assert _codes(item) == ["LEAF_WETNESS_HAS_NO_NUMBER", "DURATION_NOT_STATED"]


def test_values_outside_a_range_are_never_called_low_risk(kb):
    item = _one(kb, TARGET, _values(air_temperature=10, relative_humidity=10))
    assert _results(item) == {AIR: OUT, HUMIDITY: OUT}
    assert item.status == "INSUFFICIENT_EVIDENCE" and "does not mean that the risk is low" in item.explanation


def test_disputed_moisture_makes_root_rot_a_conflict(kb):
    item = _one(kb, ROOT_ROT)
    assert item.status == "CONFLICTING_EVIDENCE" and rule_registry.CONFLICT in _codes(item)


def test_soil_moisture_and_light_change_nothing(kb):
    plain = _one(kb, COLLAR, _values(soil_temperature=33))
    more = _one(kb, COLLAR, _values(soil_temperature=33, soil_moisture=5, light_intensity=90000, leaf_wetness=0))
    assert more == plain


# --- 4. Sensors


@pytest.mark.parametrize("change,status,code", [
    ({"value": None}, "INSUFFICIENT_DATA", "READING_MISSING"),
    ({"value": 71}, "INSUFFICIENT_DATA", "READING_SUSPICIOUS"),
    ({"calibration_status": "UNKNOWN"}, "INSUFFICIENT_DATA", "READING_UNCALIBRATED"),
    ({"value": 400}, "INVALID_ENVIRONMENTAL_DATA", "READING_INVALID"),
    ({"unit": "fahrenheit"}, "INVALID_ENVIRONMENTAL_DATA", "READING_INVALID"),
    ({"quality": {"error_flag": True}}, "INVALID_ENVIRONMENTAL_DATA", "READING_INVALID"),
    ({"measured_at": "nonsense"}, "INVALID_ENVIRONMENTAL_DATA", "READING_INVALID"),
    ({"measured_at": "2026-12-27T06:00:00Z"}, "INVALID_ENVIRONMENTAL_DATA", "READING_INVALID"),
    ({"measured_at": "2026-12-25T06:00:00Z"}, "STALE_ENVIRONMENTAL_DATA", "READING_STALE"),
])
def test_an_unusable_reading_is_never_compared(kb, change, status, code):
    item = _one(kb, COLLAR, [reading(SOIL, NOW, **{"value": 33, **change})])
    condition = item.conditions[0]
    assert (item.status, condition.result, condition.observed_values, condition.reading_indexes) == (status, NOT, [], [])
    assert code in _codes(item) and "SOIL_MOISTURE_HAS_NO_USABLE_NUMBER" in _codes(item)


def test_a_missing_parameter_is_named(kb):
    item = _one(kb, TARGET, _values(relative_humidity=90))
    assert (item.status, item.conditions[0].reasons) == ("INSUFFICIENT_DATA", ["READING_MISSING"])


def test_an_old_good_reading_does_not_replace_a_bad_new_one(kb):
    item = _one(kb, COLLAR, [reading(SOIL, NOW, 20, value=33), reading(SOIL, NOW, 1, value=None)])
    assert (item.status, item.conditions[0].observed_values) == ("INSUFFICIENT_DATA", [])


def test_only_the_current_reading_explains_the_problem(kb):
    item = _one(kb, COLLAR, [reading(SOIL, NOW, 24 * 60, value=33), reading(SOIL, NOW, 1, value=None)])
    assert (item.status, item.conditions[0].reasons) == ("INSUFFICIENT_DATA", ["READING_MISSING"])


def test_a_reading_of_another_kind_does_not_count(kb, monkeypatch):
    """Water by mass must never be compared with a number for water by volume. The test rule borrows a number; no such rule exists."""
    by_volume = Condition("soil_moisture", "VOLUMETRIC_WATER_CONTENT", "percent", 30, 35)
    monkeypatch.setitem(RULES, COLLAR, dataclasses.replace(RULES[COLLAR], conditions=(by_volume,)))
    row = reading("soil_moisture", NOW, value=33)
    assert _results(_one(kb, COLLAR, [row])) == {"soil_moisture": IN}
    item = _one(kb, COLLAR, [{**row, "measurement_type": "GRAVIMETRIC_WATER_CONTENT"}])
    assert (item.status, _results(item)) == ("INSUFFICIENT_DATA", {"soil_moisture": NOT})


def test_the_worst_data_problem_gives_the_status(kb):
    rows = [reading(AIR, NOW, 24 * 60, value=28), reading(HUMIDITY, NOW, value=400)]
    assert _one(kb, TARGET, rows).status == "INVALID_ENVIRONMENTAL_DATA"
    assert _one(kb, TARGET, rows[:1]).status == "STALE_ENVIRONMENTAL_DATA"


def test_sensors_that_disagree_are_not_averaged(kb):
    rows = [reading(SOIL, NOW, value=33), reading(SOIL, NOW, value=20, sensor_id="B")]
    item = _one(kb, COLLAR, rows)
    assert (item.status, item.conditions[0].result, item.conditions[0].reasons) == ("INSUFFICIENT_DATA", NOT, ["SENSORS_DISAGREE"])
    rows[1]["value"] = 31
    assert _one(kb, COLLAR, rows).conditions[0].observed_values == [33, 31]


def test_many_readings_with_gaps_never_become_a_duration(kb):
    """Humid for hours, with a gap or without: no source gives a duration, so nothing changes."""
    single = _one(kb, BLIGHT, [reading(HUMIDITY, NOW, 1, value=95)])
    for minutes in ([25, 20, 15, 10, 5, 1], [600, 590, 20, 1], [1440, 1]):
        item = _one(kb, BLIGHT, [reading(HUMIDITY, NOW, m, value=95) for m in minutes])
        assert "DURATION_NOT_STATED" in _codes(item)
        assert (item.status, _codes(item), item.environmental_match) == (single.status, _codes(single), None)
        assert item.conditions[0].observed_values == [95.0]


def test_the_origin_of_the_data_is_kept_and_cannot_be_mixed(kb, client):
    for origin in ("SIMULATED", "MANUAL", "SENSOR"):
        result = _risk(kb, data_origin=origin)
        assert result.data_origin == origin
        assert ("SIMULATED_DATA" in [w.code for w in result.warnings]) == (origin == "SIMULATED")
    mixed = message("valid", location=GUJARAT)
    mixed["readings"][0]["data_origin"] = "SENSOR"  # one message has one origin
    assert client.post(URL, json={"schema_version": "1.0", "environmental_message": mixed}).status_code == 422


def test_the_descriptions_of_phase_6_are_not_used(kb):
    environment = _environment(kb)
    plain = engine.assess_risk(kb, environment)
    changed = environment.model_copy(update={"environmental_interpretation": []})
    assert engine.assess_risk(kb, changed) == plain


def test_only_warnings_about_the_data_are_passed_on(kb):
    environment = _environment(kb, location=None)
    assert {"STATE_NOT_GIVEN", "EVIDENCE_IDS_ARE_NOT_FINDINGS"} <= {w.code for w in environment.warnings}
    assert [w.code for w in engine.assess_risk(kb, environment).warnings] == ["SIMULATED_DATA"]


# --- 5. Place


@pytest.mark.parametrize("location,code", [
    (None, "STATE_NOT_GIVEN"), ({"district": "Vadodara"}, "STATE_NOT_GIVEN"), ({"state": "Punjab"}, "REGION_NOT_COVERED"),
])
def test_without_gujarat_nothing_is_compared(kb, location, code):
    result = _risk(kb, location=location)
    assert result.assessment_status == "GEOGRAPHIC_SCOPE_MISMATCH" and result.evidence == []
    assert all(_codes(d) == [code] and not d.conditions for d in result.diseases)


def test_a_district_never_narrows_the_scope(kb):
    result = _risk(kb, location={"state": "gujarat", "district": "Vadodara"})
    assert {d.geographic_scope for d in result.diseases} == {"INDIA_INCLUDING_GUJARAT"}
    assert all("not measured for Gujarat or for any district" in d.limitations[0] for d in result.diseases)


# --- 6. What a complete rule would do. Only with a changed copy: no such rule exists.


def _complete(monkeypatch, disease_id=TARGET, **change):
    monkeypatch.setitem(RULES, disease_id, dataclasses.replace(RULES[disease_id], open_conditions=(), **change))


def test_a_complete_rule_without_approval_still_needs_a_review(kb, monkeypatch):
    _complete(monkeypatch)
    item = _one(kb, TARGET, _values(air_temperature=28, relative_humidity=95))
    assert (item.status, _codes(item), item.environmental_match) == ("REVIEW_REQUIRED", ["NOT_EXPERT_APPROVED"], None)


def test_only_a_complete_and_approved_rule_gives_a_result_and_never_a_risk_level(kb, monkeypatch):
    _complete(monkeypatch, expert_approved=True)
    for air, match in ((28, "ALL_DOCUMENTED_CONDITIONS_PRESENT"), (35, "NOT_ALL_DOCUMENTED_CONDITIONS_PRESENT")):
        result = _risk(kb, _values(air_temperature=air, relative_humidity=95), [TARGET])
        assert (result.assessment_status, result.diseases[0].environmental_match) == ("ASSESSMENT_AVAILABLE", match)
        assert (result.risk_category, result.diagnosis_confirmed) == ("NOT_AVAILABLE", False)
    assert _one(kb, TARGET, _values(relative_humidity=95)).status == "INSUFFICIENT_DATA"


def test_an_approved_rule_with_an_open_condition_gives_no_conclusion(kb, monkeypatch):
    monkeypatch.setitem(RULES, TARGET, dataclasses.replace(RULES[TARGET], expert_approved=True))
    item = _one(kb, TARGET, _values(air_temperature=28, relative_humidity=95))
    assert (item.status, item.environmental_match) == ("INSUFFICIENT_EVIDENCE", None)


# --- 7. The last safety check


def _blocked(kb, caplog, code):
    result = _risk(kb, ids=[TARGET])
    assert code in caplog.text
    assert (result.assessment_status, _codes(result.diseases[0])) == ("REVIEW_REQUIRED", ["SAFETY_CHECK_FAILED"])
    assert not result.diseases[0].conditions and result.evidence == []


def test_an_invented_number_is_blocked(kb, monkeypatch, caplog):
    invented = Condition(AIR, "AIR_TEMPERATURE", "celsius", 22, 30)
    monkeypatch.setitem(RULES, TARGET, dataclasses.replace(RULES[TARGET], conditions=(invented,)))
    _blocked(kb, caplog, "NUMBER_NOT_IN_EVIDENCE")


@pytest.mark.parametrize("text,code", [
    ("Spray a fungicide.", "ADVICE_TEXT"), ("Use 2 g of copper.", "ADVICE_TEXT"), ("There is a high risk today.", "RISK_TEXT"),
    ("The disease will occur.", "RISK_TEXT"), ("An outbreak is near.", "RISK_TEXT"),
])
def test_advice_and_risk_claims_are_blocked(kb, monkeypatch, caplog, text, code):
    monkeypatch.setitem(RULES, TARGET, dataclasses.replace(RULES[TARGET], limitations=(text,)))
    _blocked(kb, caplog, code)


def _tampered(kb, change, **more):
    """A finished result that was changed afterwards must not pass the check."""
    environment = _environment(kb, _values(air_temperature=28, relative_humidity=95), **more)
    response = engine.assess_risk(kb, environment, [TARGET])
    assert safety.problems(kb, environment, response, "Gujarat") == []
    change(response, response.diseases[0], environment)
    return safety.problems(kb, environment, response, "Gujarat")


@pytest.mark.parametrize("change,code", [
    (lambda r, d, e: setattr(d, "status", "ASSESSMENT_AVAILABLE"), "CONCLUSION_NOT_ALLOWED"),
    (lambda r, d, e: setattr(d, "environmental_match", "ALL_DOCUMENTED_CONDITIONS_PRESENT"), "CONCLUSION_NOT_ALLOWED"),
    (lambda r, d, e: r.evidence.clear(), "EVIDENCE_DOES_NOT_MATCH"),
    (lambda r, d, e: d.evidence_claim_ids.append("X/y/z"), "EVIDENCE_DOES_NOT_MATCH"),
    (lambda r, d, e: d.source_ids.append("SRC_NOBODY"), "EVIDENCE_DOES_NOT_MATCH"),
    (lambda r, d, e: d.conditions[0].observed_values.__setitem__(0, 99), "READING_DOES_NOT_MATCH"),
    (lambda r, d, e: d.conditions[0].reading_indexes.__setitem__(0, 1), "READING_DOES_NOT_MATCH"),
    (lambda r, d, e: setattr(e.sensor_quality[0], "usable_for_interpretation", False), "READING_NOT_USABLE"),
    (lambda r, d, e: setattr(e.location, "state", "Punjab"), "PLACE_NOT_ESTABLISHED"),
    (lambda r, d, e: setattr(d, "disease_id", "COTTON_RUST"), "EVIDENCE_NOT_USABLE"),
])
def test_the_safety_check_finds_a_changed_result(kb, change, code):
    assert code in _tampered(kb, change)


def test_the_safety_check_refuses_a_conclusion_from_an_incomplete_rule(kb, monkeypatch):
    monkeypatch.setitem(RULES, TARGET, dataclasses.replace(RULES[TARGET], expert_approved=True))

    def conclude(response, item, environment):
        item.status, item.environmental_match = "ASSESSMENT_AVAILABLE", "ALL_DOCUMENTED_CONDITIONS_PRESENT"
    assert _tampered(kb, conclude) == ["CONCLUSION_NOT_ALLOWED"]


# --- 8. Texts, separation and identity


def test_no_text_promises_threatens_or_advises():
    texts = [messages.STATEMENT, *messages.EXPLANATIONS.values(), *messages.REASONS.values(), *messages.LIMITATIONS]
    texts += [t for r in RULES.values() for t in (*r.limitations, *(m for _, m in r.open_conditions))] + [w for _, w in NO_RULE.values()]
    bad = re.compile(r"spray|icide|dose|treat|\bsafe\b|outbreak|alarm|high risk|(is|are) at risk|\d+ ?% (chance|risk)", re.I)
    assert not [t for t in texts if bad.search(t)]
    assert not [t for t in texts if safety._ADVICE.search(t) or safety._CLAIM.search(t)]  # else a good result would be withheld
    assert set(messages.EXPLANATIONS) == set(engine._ORDER)
    for status in ("INSUFFICIENT_EVIDENCE", "INSUFFICIENT_DATA", "STALE_ENVIRONMENTAL_DATA", "INVALID_ENVIRONMENTAL_DATA"):
        assert "does not mean that the risk is low" in messages.EXPLANATIONS[status]


def test_the_schema_has_no_level_and_no_probability():
    schema = DiseaseRiskResponse.model_json_schema()
    assert schema["properties"]["risk_category"]["const"] == "NOT_AVAILABLE"
    assert schema["properties"]["diagnosis_confirmed"]["const"] is False
    assert schema["properties"]["approved_for_farmer_display"]["const"] is False
    text = json.dumps(schema)
    assert not re.search(r'"(LOW|MEDIUM|HIGH)"', text)
    fields = {k for part in (schema, *schema["$defs"].values()) for k in part.get("properties", {})}
    assert not [f for f in fields if re.search(r"probab|score|percent|chance|treat|recommend|dose|alert", f)]


def test_the_module_needs_no_model_and_no_recommendation_engine():
    files = glob.glob(os.path.join(os.path.dirname(engine.__file__), "*.py")) + ["app/api/disease_risk_routes.py"]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert len(files) == 6
    for path in files:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            names = [n.module or "" for n in ast.walk(ast.parse(f.read())) if isinstance(n, ast.ImportFrom)]
        assert not [n for n in names if re.search(r"recommendation|model_manager|reliability|torch|requests|httpx", n)], path
    for path in glob.glob(os.path.join(root, "app/services/environmental_intelligence/*.py")):  # and nothing depends back on phase 7
        with open(path, encoding="utf-8") as f:
            assert "import" not in [w for line in f if "disease_risk" in line for w in line.split()], path


def test_no_recommendation_and_no_model_is_ever_called(client, monkeypatch):
    def forbidden(*_a, **_k):
        raise AssertionError("must not be called")
    monkeypatch.setattr("app.services.recommendation_engine.engine.recommend", forbidden)
    monkeypatch.setattr("app.api.recommendation_routes.recommend", forbidden)
    monkeypatch.setattr("app.services.model_manager.ModelManager.get_predictor", forbidden)
    assert _post(client).status_code == 200


def test_the_knowledge_base_is_not_changed(kb):
    before = copy.deepcopy((kb.entries, kb.sources, kb.index))
    _risk(kb, ids=list(kb.entries)[:40])
    assert before == (kb.entries, kb.sources, kb.index)


def test_the_same_message_gives_the_same_id(kb):
    first = _risk(kb)
    assert _risk(kb) == first
    assert _risk(kb, now=NOW + timedelta(seconds=30)).assessment_id == first.assessment_id
    others = [_risk(kb, scenario="stale"), _risk(kb, crop="groundnut"), _risk(kb, location=None), _risk(kb, ids=[TARGET])]
    assert len({first.assessment_id, *(o.assessment_id for o in others)}) == 5


# --- 9. HTTP


def _post(client, scenario="valid", more=None, **change):
    body = message(scenario, **{"location": GUJARAT, **change})
    return client.post(URL, json={"schema_version": "1.0", "environmental_message": body, **(more or {})})


@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_synthetic_scenario_works_and_reaches_no_conclusion(client, scenario, crop):
    response = _post(client, scenario, crop=crop)
    assert response.status_code == 200
    body = DiseaseRiskResponse.model_validate(response.json())
    assert (body.engine_version, body.rule_registry_version, body.knowledge_base_version) == ("1.0.0", "1.0.0", "1.3.0")
    assert (body.risk_category, body.diagnosis_confirmed, body.data_origin) == ("NOT_AVAILABLE", False, "SIMULATED")
    assert "not a disease diagnosis" in body.statement
    assert {d.status for d in body.diseases}.isdisjoint({"ASSESSMENT_AVAILABLE", "REVIEW_REQUIRED"})


def test_the_environmental_id_must_fit_the_message(client):
    body = message(location=GUJARAT)
    environmental = client.post("/v1/environmental-assessments", json=body).json()["assessment_id"]
    ask = lambda i: client.post(URL, json={"schema_version": "1.0", "environmental_message": body, "environmental_assessment_id": i})  # noqa: E731
    fits = ask(environmental)
    assert (fits.status_code, fits.json()["environmental_assessment_id"]) == (200, environmental)
    other = ask("0" * 32)
    assert (other.status_code, other.json()["error_code"]) == (409, "ENVIRONMENTAL_ASSESSMENT_MISMATCH")


@pytest.mark.parametrize("body,field", [
    ({}, "environmental_message"),
    ({"schema_version": "1.0"}, "environmental_message"),
    ({"schema_version": "9", "environmental_message": message()}, "schema_version"),
    ({"schema_version": "1.0", "environmental_message": message(crop="wheat")}, "crop"),
    ({"schema_version": "1.0", "environmental_message": message(timestamp="SECRET")}, "timestamp"),
    ({"schema_version": "1.0", "environmental_message": message(), "environmental_assessment_id": "SECRET"}, "environmental_assessment_id"),
    ({"schema_version": "1.0", "environmental_message": message(), "disease_ids": []}, "disease_ids"),
    ({"schema_version": "1.0", "environmental_message": message(), "disease_ids": ["<SECRET>"]}, "disease_ids"),
    ({"schema_version": "1.0", "environmental_message": message(), "disease_ids": ["A"] * 41}, "disease_ids"),
    ({"schema_version": "1.0", "environmental_message": message(), "disease_present": True}, "disease_present"),
])
def test_a_broken_request_is_refused_without_repeating_it(client, body, field):
    response = client.post(URL, json=body)
    answer = response.json()
    assert (response.status_code, answer["error_code"]) == (422, "INVALID_REQUEST")
    assert "environmental_message" in answer["error"] and field in [p for e in answer["detail"] for p in e["loc"]]
    assert "SECRET" not in response.text


def test_a_finished_environmental_assessment_is_not_accepted(client):
    """Otherwise anybody could hand in a reading that is marked as valid."""
    finished = client.post("/v1/environmental-assessments", json=message()).json()
    for name in ("environmental_message", "environmental_assessment"):
        assert client.post(URL, json={"schema_version": "1.0", name: finished}).status_code == 422


def test_without_the_knowledge_base_the_answer_is_503(client):
    app.state.knowledge_base = None
    response = _post(client)
    assert (response.status_code, response.json()["error_code"]) == (503, "KNOWLEDGE_UNAVAILABLE")


def test_unsupported_names_over_http(client):
    response = _post(client, more={"disease_ids": ["COTTON_NOTHING"]})
    assert (response.status_code, response.json()["assessment_status"]) == (200, "UNSUPPORTED_DISEASE")


def test_metrics_and_logs_hold_no_identifier(client, caplog):
    with caplog.at_level("INFO"):
        _post(client, device_id="DEVICE-77", farm_id="FARM-77", more={"disease_ids": ["COTTON_NAME77"]})
    assert metrics.value("ai_disease_risk_assessments_total", crop="cotton", status="UNSUPPORTED_DISEASE") == 1
    assert "disease_risk_assessment_completed" in caplog.text
    assert "77" not in re.sub(r"assessment_id=\w+|request_id=\w+|\d+\.\d+", "", caplog.text + metrics.render())


def test_the_endpoint_is_documented_and_the_others_remain(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {URL, "/v1/environmental-assessments", "/v1/recommendations", "/v1/knowledge", "/predict/cotton", "/v2/predict/{crop}"} <= set(paths)
    assert client.get(URL).status_code == 405


def test_the_synthetic_messages_are_clearly_marked():
    for scenario in SCENARIOS:
        body = message(scenario, NOW)
        assert body["data_origin"] == "SIMULATED" and "SYNTHETIC" in body["device_id"] and "SYNTHETIC" in body["farm_id"]
        assert "location" not in body
    assert set(UNITS) == set(PARAMETERS) and at(NOW) == "2026-12-26T06:00:00Z"
    assert assessment.withheld("X").status == "REVIEW_REQUIRED"
