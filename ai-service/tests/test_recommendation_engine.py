"""Recommendation engine: eligibility, evidence, safety, and the /v1/recommendations contract.

No entry is expert-approved in the real knowledge base, so advice is only ever built from a test copy with a made-up approval.
"""

import copy
import json
import os
import re
import sys
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_label_safety import _predict_class

from app.core.config import Settings
from app.core.metrics import metrics
from app.main import app
from app.schemas.recommendation import RecommendationItem, RecommendationRequest, RecommendationResponse
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import builder, eligibility, engine, evidence, messages, safety

URL = "/v1/recommendations"
_DIR = Settings().knowledge_base_dir
_NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
BLIGHT = "COTTON_BACTERIAL_BLIGHT"


def _approve(entry):
    entry["expert_review"] = {"status": "approved", "reviewer": "EXP_REV_TEST", "reviewed_on": "2026-01-01"}
    entry["review_status"] = "EXPERT_APPROVED"


@pytest.fixture(scope="module")
def real_kb():
    return KnowledgeBase(_DIR)


@pytest.fixture(scope="module")
def _all_approved(real_kb):
    kb = copy.deepcopy(real_kb)
    for entry in kb.entries.values():
        _approve(entry)
    return kb


@pytest.fixture
def approved(_all_approved):
    """Test only: every entry approved. A private copy that a test may damage."""
    return copy.deepcopy(_all_approved)


def _ask(kb, crop="cotton", predicted_class="bacterial_blight", prediction_status="ACCEPTED", state="Gujarat", **more):
    request = RecommendationRequest(prediction_id="p-1", crop=crop, predicted_class=predicted_class,
                                    prediction_status=prediction_status, state=state, **more)
    return engine.recommend(kb, request, _NOW)


def _held_back(result, status, *reasons):
    assert result.recommendation_status == status
    assert set(reasons) <= set(result.reasons), result.reasons
    assert result.recommendations == [] and result.evidence == [] and result.display_name is None
    assert result.message and result.diagnosis_confirmed is False
    return result


def _classes(kb):
    return [(crop, name) for crop, names in kb.index["model_class_map"].items() for name in names]


# --- Eligibility -----------------------------------------------------------------------------------------------------

def test_real_knowledge_base_gives_no_advice_for_any_class_or_status(real_kb):
    for crop, name in _classes(real_kb):
        for status in ("ACCEPTED", "LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED", "UNKNOWN", None):
            result = _ask(real_kb, crop, name, status)
            assert result.recommendation_status != "AVAILABLE" and result.recommendations == [], (crop, name, status)
            assert result.reasons and result.message


def test_accepted_prediction_without_approval(real_kb):
    _held_back(_ask(real_kb), "NO_APPROVED_GUIDANCE", "NO_EXPERT_APPROVAL")


@pytest.mark.parametrize("status", ["LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED"])
def test_uncertain_prediction_never_gets_advice_even_if_approved(approved, status):
    result = _held_back(_ask(approved, prediction_status=status), "REVIEW_REQUIRED", f"PREDICTION_{status}")
    assert result.requires_expert_review and "Do not spray" in result.message


@pytest.mark.parametrize("gate", ["REJECTED_QUALITY", "REJECTED_LOW_GATE_MARGIN", "REJECTED_NON_PLANT",
                                  "REJECTED_UNSUPPORTED_CROP", "REJECTED_OOD"])
def test_rejected_photo(approved, gate):
    _held_back(_ask(approved, prediction_status="UNKNOWN", predicted_class=None, gate_status=gate), "NOT_ELIGIBLE", "PHOTO_REJECTED")
    # A label sent together with a rejection is ignored.
    _held_back(_ask(approved, prediction_status="ACCEPTED", gate_status=gate), "NOT_ELIGIBLE", "PHOTO_REJECTED")


def test_failed_prediction(approved):
    _held_back(_ask(approved, prediction_status=None, predicted_class=None, gate_status="INTERNAL_ERROR"), "NOT_ELIGIBLE", "PREDICTION_FAILED")
    _held_back(_ask(approved, gate_status="INTERNAL_ERROR"), "NOT_ELIGIBLE", "PREDICTION_FAILED")


def test_missing_and_unknown_status_fail_safely(approved):
    _held_back(_ask(approved, prediction_status=None), "NOT_ELIGIBLE", "PREDICTION_STATUS_MISSING")
    for status in ("REJECTED", "ERROR", "accepted", "SOMETHING_NEW", ""):  # the engine must not depend on the API's own check
        decision = eligibility.check(approved, "cotton", "bacterial_blight", status, state="Gujarat")
        assert not decision.eligible and decision.reasons == ["PREDICTION_STATUS_UNKNOWN"]


def test_low_confidence_flag_overrides_an_accepted_status(approved):
    _held_back(_ask(approved, low_confidence=True), "REVIEW_REQUIRED", "PREDICTION_LOW_CONFIDENCE")


def test_unknown_class_and_missing_entry(approved):
    assert _held_back(_ask(approved, predicted_class="no_such_class"), "NOT_ELIGIBLE", "UNKNOWN_CLASS").requires_expert_review
    _held_back(_ask(approved, predicted_class=None), "NOT_ELIGIBLE", "UNKNOWN_CLASS")
    _held_back(_ask(approved, crop="groundnut"), "NOT_ELIGIBLE", "UNKNOWN_CLASS")  # a cotton class
    del approved.entries[BLIGHT]
    _held_back(_ask(approved), "NOT_ELIGIBLE", "KNOWLEDGE_ENTRY_MISSING")


def test_healthy_result_is_not_called_healthy(approved):
    result = _held_back(_ask(approved, predicted_class="healthy"), "NOT_ELIGIBLE", "HEALTHY_CLASS")
    assert "does not prove" in result.message and result.requires_expert_review is False


@pytest.mark.parametrize("change,reason", [
    (lambda e: e["gaps"].append({"topic": "conditions", "status": "UNKNOWN", "note": "Not known"}), "KNOWLEDGE_INCOMPLETE"),
    (lambda e: e["geographic_evidence"].update(gujarat="wider_area_only"), "GUJARAT_NOT_ESTABLISHED"),
    (lambda e: e["geographic_evidence"].update(gujarat="old_record"), "GUJARAT_NOT_ESTABLISHED"),
    (lambda e: e["regional_guidance"]["points"][0].update(review_note="Sources differ here", review_reason="conflicting_sources"), "GUJARAT_EVIDENCE_CONFLICTS"),
    (lambda e: e["diagnosis"].update(confirmation="laboratory_required"), "LABORATORY_CONFIRMATION_REQUIRED"),
    (lambda e: e["expert_review"].update(status="pending"), "NO_EXPERT_APPROVAL"),
    (lambda e: e["expert_review"].update(reviewer=None), "NO_EXPERT_APPROVAL"),
    (lambda e: e["expert_review"].update(reviewed_on=None), "NO_EXPERT_APPROVAL"),
    (lambda e: e.update(review_status="RESEARCH_VERIFIED"), "NO_EXPERT_APPROVAL"),
])
def test_each_entry_check_holds_advice_back_alone(approved, change, reason):
    assert _ask(approved).recommendation_status == "AVAILABLE"
    change(approved.entries[BLIGHT])
    assert _held_back(_ask(approved), "NO_APPROVED_GUIDANCE").reasons == [reason]


def test_state(approved):
    assert _ask(approved, state=" gujarat ").recommendation_status == "AVAILABLE"
    _held_back(_ask(approved, state="Punjab"), "NO_APPROVED_GUIDANCE", "STATE_NOT_COVERED")
    for blank in (None, "  "):
        assert "STATE_NOT_GIVEN" in [w.code for w in _ask(approved, state=blank).warnings]


def test_knowledge_base_display_rule_is_never_looser_here(real_kb, approved):
    for kb in (real_kb, approved):
        for crop, name in _classes(kb):
            result = _ask(kb, crop, name)
            if result.recommendations:
                entry = kb.entries[result.evidence[0].knowledge_entry_id]
                view = kb.farmer_view(entry)
                assert view["eligible"]
                assert {i.action for i in result.recommendations} <= {*view["content"]["prevention"], *view["content"]["field_care"]}


# --- Recommendations -------------------------------------------------------------------------------------------------

def test_approved_entry_gives_traceable_advice(approved):
    result = _ask(approved, predicted_class="fusarium_wilt")
    assert result.recommendation_status == "AVAILABLE" and result.reasons == []
    assert len({i.recommendation_type for i in result.recommendations}) == 3  # several supported categories
    proof = {e.claim_id: e for e in result.evidence}
    entry = approved.entries["COTTON_FUSARIUM_WILT"]
    texts = {p["text"]: p["sources"] for f in (entry["prevention"], entry["management"]["cultural"]) for p in f["points"]}
    for item in result.recommendations:
        assert item.source_ids == texts[item.action]  # exact text, exact sources
        assert item.geographic_applicability in ("GUJARAT", "INDIA_INCLUDING_GUJARAT")
        for cid in item.evidence_claim_ids:
            assert cid.startswith("COTTON_FUSARIUM_WILT/") and proof[cid].knowledge_entry_id == "COTTON_FUSARIUM_WILT"
            assert {s.source_id for s in proof[cid].sources} == set(item.source_ids)
    assert result.requires_expert_review and result.diagnosis_confirmed is False
    assert "not a confirmed diagnosis" in result.message


def _points(kb, entry_id=BLIGHT):
    e = kb.entries[entry_id]
    return e["prevention"]["points"] + e["management"]["cultural"]["points"]


@pytest.mark.parametrize("change,problem", [
    (lambda p, kb: p.update(sources=[]), "NO_SOURCE"),
    (lambda p, kb: p.update(basis="project_guidance"), "NO_SOURCE"),
    (lambda p, kb: p["sources"].append("SRC_MISSING"), "UNKNOWN_SOURCE"),
    (lambda p, kb: p.update(review_note="An open question", review_reason="needs_confirmation"), "OPEN_QUESTION"),
    (lambda p, kb: p.update(review_note="Sources differ", review_reason="conflicting_sources"), "OPEN_QUESTION"),
    (lambda p, kb: [kb.sources[s].update(read_level="excerpt") for s in p["sources"]], "NOT_READ_IN_FULL"),
    (lambda p, kb: [kb.sources[s].update(evidence_quality="commercial_reference") for s in p["sources"]], "COMMERCIAL_SOURCE_ONLY"),
    (lambda p, kb: [kb.sources[s].update(evidence_region="other_country") for s in p["sources"]], "GUJARAT_UNCLEAR"),
    (lambda p, kb: [kb.sources[s].update(evidence_region="india_not_gujarat_specific") for s in p["sources"]], "GUJARAT_UNCLEAR"),
    (lambda p, kb: p.update(text=p["text"] + " now"), "NOT_CLASSIFIED"),
])
def test_a_weak_claim_supports_nothing(approved, change, problem):
    before = {i.action for i in _ask(approved).recommendations}
    point = _points(approved)[0]
    text = point["text"]
    assert text in before
    change(point, approved)
    claim = next(c for c in evidence.claims_for(approved, approved.entries[BLIGHT]) if c.text.startswith(text))
    assert claim.problem == problem
    assert not [i for i in _ask(approved).recommendations if i.action.startswith(text)]


def test_no_usable_claim_gives_no_advice(approved):
    for p in _points(approved):
        p["sources"] = []
    _held_back(_ask(approved), "NO_APPROVED_GUIDANCE", "NO_USABLE_CLAIMS")


def test_entry_with_only_foreign_or_unsourced_claims_gives_no_advice(approved):
    _held_back(_ask(approved, predicted_class="herbicide_growth_damage"), "NO_APPROVED_GUIDANCE", "NO_USABLE_CLAIMS")


def test_repeated_text_becomes_one_item_with_all_its_evidence(approved, monkeypatch):
    entry = approved.entries[BLIGHT]
    copied = copy.deepcopy(entry["prevention"]["points"][0])
    entry["management"]["cultural"]["points"].append(copied)
    first, second = (evidence.claim_id(BLIGHT, f, copied["text"]) for f in ("prevention", "cultural"))
    monkeypatch.setitem(evidence.CATEGORIES, second, evidence.CATEGORIES[first])
    items = [i for i in _ask(approved).recommendations if i.action == copied["text"]]
    assert len(items) == 1 and items[0].evidence_claim_ids == [first, second]


def test_output_is_deterministic(approved):
    assert _ask(approved) == _ask(approved)
    assert _ask(approved).recommendation_id != _ask(approved, predicted_class="fusarium_wilt").recommendation_id


def test_engine_changes_nothing_in_the_knowledge_base(approved):
    before = json.dumps([approved.entries, approved.sources, approved.index])
    for crop, name in _classes(approved):
        _ask(approved, crop, name)
    assert json.dumps([approved.entries, approved.sources, approved.index]) == before


def test_every_usable_claim_is_classified_with_its_current_text(real_kb):
    with open(os.path.join(os.path.dirname(evidence.__file__), "claim_categories.json"), encoding="utf-8") as f:
        table = json.load(f)
    assert table["kb_version"] == real_kb.index["kb_version"]
    current = {c.claim_id: c for e in real_kb.entries.values() for c in evidence.claims_for(real_kb, e)}
    assert not [c.claim_id for c in current.values() if c.problem == "NOT_CLASSIFIED"]
    by_text = {}
    for cid, row in table["claims"].items():
        assert current[cid].text == row["text"]
        assert (row["category"] is None) == ("withheld_because" in row)
        assert row["category"] is None or row["category"] in builder.ENABLED
        assert by_text.setdefault(row["text"], row["category"]) == row["category"], "same text, two categories"


def test_claim_ids_are_unique_and_strength_matches_the_validator(real_kb):
    sys.path.append(os.path.join(_DIR, "validation"))
    try:
        import validate_kb
    finally:
        sys.path.pop()
    seen = set()
    for entry in real_kb.entries.values():
        points = entry["prevention"]["points"] + entry["management"]["cultural"]["points"]
        for claim, point in zip(evidence.claims_for(real_kb, entry), points, strict=True):
            assert claim.claim_id not in seen and claim.strength == validate_kb.claim_strength(point, real_kb.sources)
            seen.add(claim.claim_id)


# --- Safety ----------------------------------------------------------------------------------------------------------

def _leaks(kb, text):
    products = safety.product_names(kb) - {"insecticides"}
    text = text.lower()
    return [p for p in products if re.search(rf"\b{re.escape(p)}\b", text)] + re.findall(r"\d\s*(?:g|ml|kg)\s*/\s*(?:l|ha|kg)\b|\d\s*ppm\b", text)


def test_no_chemical_dose_or_schedule_ever_leaves_the_engine(real_kb, approved):
    # Even with every entry approved and every stored product released, none may appear.
    for entry in approved.entries.values():
        for option in entry["management"]["chemical"]["options"]:
            option.update(show_to_farmer=True, registration_status="registered_crop_and_disease", label_checked_on="2026-12-01")
    assert len(safety.product_names(approved)) > 15
    available = 0
    for kb in (real_kb, approved):
        for crop, name in _classes(kb):
            result = _ask(kb, crop, name)
            available += result.recommendation_status == "AVAILABLE"
            assert not _leaks(kb, result.model_dump_json()), name
            for item in result.recommendations:
                assert item.recommendation_type not in ("CHEMICAL", "BIOLOGICAL")
                assert safety.text_problems(item.action, safety.product_names(kb)) == []
    assert available == 7  # so the checks above looked at real advice


@pytest.mark.parametrize("text,code", [
    ("Spray carbendazim on the leaves", "CHEMICAL_TEXT"), ("Use a fungicide", "CHEMICAL_TEXT"), ("Use neem oil", "CHEMICAL_TEXT"),
    ("Apply Trichoderma to the seed", "CHEMICAL_TEXT"), ("Use Metiram", "STORED_PRODUCT"), ("Mix 2 g in water", "DOSE"), ("Give 5% solution", "DOSE"),
    ("Do this again after 15 days", "SCHEDULE"), ("Repeat the treatment", "SCHEDULE"), ("This cures the disease", "PROMISE"),
    ("Guaranteed to work", "PROMISE"),
])
def test_unsafe_claim_text_blocks_all_advice(approved, monkeypatch, caplog, text, code):
    point = _points(approved)[0]
    point["text"] = text
    monkeypatch.setitem(evidence.CATEGORIES, evidence.claim_id(BLIGHT, "prevention", text), "CULTURAL_PRACTICE")  # wrongly classified
    _held_back(_ask(approved), "NO_APPROVED_GUIDANCE", "SAFETY_CHECK_FAILED")
    assert code in caplog.text and text not in caplog.text


def _built(kb):
    entry = kb.entries[BLIGHT]
    return entry, *builder.build(kb, entry, evidence.claims_for(kb, entry))


@pytest.mark.parametrize("change,expected", [
    ({"action": "Water the field well"}, "NOT_A_USABLE_CLAIM"),
    ({"evidence_claim_ids": ["COTTON_BACTERIAL_BLIGHT/prevention/00000000"]}, "UNKNOWN_CLAIM"),
    ({"source_ids": ["SRC_IBE36"]}, "SOURCES_DO_NOT_MATCH"),
    ({"recommendation_type": "CHEMICAL"}, "CATEGORY_NOT_ALLOWED"),
    ({"recommendation_type": "BIOLOGICAL"}, "CATEGORY_NOT_ALLOWED"),
    ({"geographic_applicability": "GUJARAT"}, "PLACE_NOT_ESTABLISHED"),
    ({"geographic_applicability": "INTERNATIONAL_ONLY"}, "PLACE_NOT_ESTABLISHED"),
    ({"reason": "Works like Mancozeb"}, "STORED_PRODUCT"),
])
def test_safety_check_does_not_trust_the_builder(approved, change, expected):
    entry, items, proof = _built(approved)
    assert safety.problems(approved, entry, items, proof) == []
    items[0] = items[0].model_copy(update=change)
    assert expected in safety.problems(approved, entry, items, proof)


def test_safety_check_repeats_the_approval_check(approved):
    entry, items, proof = _built(approved)
    entry["expert_review"]["reviewer"] = None
    assert "ENTRY_NO_EXPERT_APPROVAL" in safety.problems(approved, entry, items, proof)
    assert "EVIDENCE_DOES_NOT_MATCH" in safety.problems(approved, entry, items, proof[1:])


def test_advice_without_evidence_cannot_be_built(approved):
    item = _built(approved)[1][0].model_dump()
    for field in ("evidence_claim_ids", "source_ids"):
        with pytest.raises(ValidationError):
            RecommendationItem(**{**item, field: []})
    with pytest.raises(ValidationError):
        RecommendationItem(**{k: v for k, v in item.items() if k != "geographic_applicability"})


def test_fixed_texts_make_no_promise_and_name_no_product(real_kb):
    texts = [messages.AVAILABLE, messages.NO_GUIDANCE, messages.UNCERTAIN, messages.RETAKE, messages.FAILED, messages.HEALTHY, messages.OTHER_STATE,
             messages.UNKNOWN_CLASS, messages.LABEL_DISPUTED, *messages.WARNINGS.values(), *messages.TITLES.values(), *messages.REASONS.values(), *messages.SAFETY_NOTES]
    for text in texts:
        found = safety.text_problems(text, safety.product_names(real_kb))
        assert not found or (found == ["CHEMICAL_TEXT"] and "Do not spray" in text), text


# --- Special classes -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("use_approved", [False, True])
def test_leaf_variegation_carries_a_warning(real_kb, approved, use_approved):
    result = _held_back(_ask(approved if use_approved else real_kb, predicted_class="leaf_variegation"), "REVIEW_REQUIRED", "LABEL_IDENTITY_UNCONFIRMED")
    warning = {w.code: w.message for w in result.warnings}["LABEL_UNCONFIRMED"]
    assert "No expert has confirmed" in warning


@pytest.mark.parametrize("use_approved", [False, True])
def test_nutrition_deficiency_never_names_iron(real_kb, approved, use_approved):
    result = _held_back(_ask(approved if use_approved else real_kb, "groundnut", "nutrition_deficiency"), "REVIEW_REQUIRED", "CAUSE_NOT_ESTABLISHED")
    assert "does not show which nutrient" in {w.code: w.message for w in result.warnings}["NUTRIENT_NOT_KNOWN"]
    assert not re.search(r"\biron\b|chlorosis", result.model_dump_json(), re.I)


@pytest.mark.parametrize("use_approved", [False, True])
def test_rosette_is_a_disputed_groundnut_label(real_kb, approved, use_approved):
    kb = approved if use_approved else real_kb
    result = _held_back(_ask(kb, "groundnut", "rosette_virus"), "REVIEW_REQUIRED", "LABEL_DISPUTED")
    text = result.model_dump_json()
    assert "do not confirm this disease in India" in text and "aphid" not in text.lower() and "cotton" not in text.lower()
    _held_back(_ask(kb, "cotton", "rosette_virus"), "NOT_ELIGIBLE", "UNKNOWN_CLASS")  # there is no cotton rosette


def test_combined_leaf_spot_picks_neither_disease(approved):
    result = _held_back(_ask(approved, "groundnut", "leaf_spot_combined"), "REVIEW_REQUIRED", "MORE_THAN_ONE_DISEASE")
    assert "TWO_DISEASES_POSSIBLE" in [w.code for w in result.warnings]


def test_no_gujarat_claim_without_a_gujarat_record(real_kb):
    codes = {n: [w.code for w in _ask(real_kb, c, n).warnings] for c, n in _classes(real_kb)}
    assert {n for n, w in codes.items() if "GUJARAT_NOT_ESTABLISHED" in w} == {
        "curl_virus", "verticillium_wilt", "leaf_reddening", "leaf_hopper_jassids", "leaf_variegation"}
    assert "LABORATORY_TEST_NEEDED" in codes["curl_virus"]


# --- API -------------------------------------------------------------------------------------------------------------

BODY = {"prediction_id": "abc-123", "crop": "cotton", "predicted_class": "bacterial_blight", "prediction_status": "ACCEPTED"}


@pytest.fixture
def client(real_kb):
    app.state.knowledge_base = real_kb
    return TestClient(app, raise_server_exceptions=False)


def test_api_returns_the_safe_fallback(client):
    response = client.post(URL, json=BODY)
    body = response.json()
    assert response.status_code == 200 and RecommendationResponse(**body)
    assert body["recommendation_status"] == "NO_APPROVED_GUIDANCE" and body["recommendations"] == body["evidence"] == []
    assert body["reasons"] == ["NO_EXPERT_APPROVAL"] and body["prediction_id"] == "abc-123"
    assert body["knowledge_base_version"] == "1.3.0" and body["engine_version"] == engine.ENGINE_VERSION
    assert metrics.value("ai_recommendations_total", crop="cotton", status="NO_APPROVED_GUIDANCE") == 1
    assert "ai_recommendations_total" in client.get("/metrics").text


def test_api_returns_advice_for_a_test_approval(client, approved):
    app.state.knowledge_base = approved
    body = client.post(URL, json=BODY).json()
    assert body["recommendation_status"] == "AVAILABLE" and body["recommendations"][0]["evidence_claim_ids"]


@pytest.mark.parametrize("change", [
    {"crop": "wheat"}, {"crop": "Cotton"}, {"prediction_status": "REJECTED"}, {"prediction_status": "accepted"}, {"gate_status": "MAYBE"},
    {"predicted_class": "Bacterial Blight"}, {"prediction_id": ""}, {"prediction_id": "a\nb"}, {"prediction_id": "x" * 65},
    {"show_chemicals": True}, {"state": "x" * 65}, {"crop": None},
])
def test_api_refuses_a_bad_request_without_echoing_it(client, change):
    response = client.post(URL, json={**BODY, **change})
    body = response.json()
    assert response.status_code == 422 and body["error_code"] == "INVALID_REQUEST" and "image" not in body["error"]
    assert all(set(d) == {"type", "loc", "msg"} for d in body["detail"])


@pytest.mark.parametrize("field", ["prediction_id", "crop", "prediction_status"])
def test_api_needs_the_main_fields(client, field):
    assert client.post(URL, json={k: v for k, v in BODY.items() if k != field}).status_code == 422
    assert client.post(URL, content=b"not json").status_code == 422
    assert client.get(URL).status_code == 405


def test_unknown_class_is_a_safe_answer_not_an_error(client):
    response = client.post(URL, json={**BODY, "predicted_class": "new_disease"})
    assert response.status_code == 200 and response.json()["reasons"] == ["UNKNOWN_CLASS"]


def test_api_without_a_knowledge_base():
    app.state.knowledge_base = None
    response = TestClient(app).post(URL, json=BODY)
    assert response.status_code == 503 and response.json()["error_code"] == "KNOWLEDGE_UNAVAILABLE"


def test_unexpected_failure_is_logged_but_not_shown(client, monkeypatch):
    def fail(*_args):
        raise KeyError("secret detail")
    monkeypatch.setattr(eligibility, "entry_blockers", fail)
    response = client.post(URL, json=BODY)
    assert response.status_code == 500 and "secret" not in response.text and response.json()["error_code"] == "INTERNAL_ERROR"


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_real_prediction_response_fits_the_request(v2_client, real_kb, version):
    """Send the prediction's own values, as the backend would, for every class of both crops."""
    app.state.knowledge_base = real_kb
    for crop, name in _classes(real_kb):
        prediction, body = _predict_class(v2_client, version, crop, name)
        before = json.dumps(body)
        response = v2_client.post(URL, json={
            "prediction_id": body["prediction_id"], "crop": body["crop"], "prediction_status": body["prediction_status"],
            "predicted_class": prediction["predicted_class"], "low_confidence": prediction["low_confidence"],
            "gate_status": body.get("gate_status")})
        result = response.json()
        assert response.status_code == 200 and result["recommendations"] == [] and json.dumps(body) == before, name
        assert ("LABEL_DISPUTED" in result["reasons"]) == (name == "rosette_virus")
