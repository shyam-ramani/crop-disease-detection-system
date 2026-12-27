"""The display rule for the backend and the app, and all 38 knowledge entries while no expert has approved them."""

import copy
import json
from typing import get_args

import pytest
from contract import display_cases

from app.core.config import settings
from app.main import app
from app.schemas.prediction import PredictionResponse, PredictionStatus
from app.schemas.recommendation import RecommendationRequest
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import engine

CASES = display_cases.cases()
KB = KnowledgeBase(settings.knowledge_base_dir)
ENTRIES = sorted(KB.entries)


def _may_show(body):
    """The rule that Member 2 has to apply, word for word from the contract."""
    return body.get("prediction_status") == "ACCEPTED" and body.get("displayable_class") is not None and body.get("low_confidence") is False


def test_the_written_cases_are_the_real_ones():
    with open(display_cases.FILE, encoding="utf-8") as f:
        assert json.load(f) == display_cases.document(), "Run tests/contract/display_cases.py and tell Member 2."


def test_every_status_of_the_service_has_a_case():
    seen = {c["body"].get("prediction_status") for c in CASES if "body" in c}
    assert set(get_args(PredictionStatus)) <= seen


@pytest.mark.parametrize("case", [c for c in CASES if c["status"] == 200 and "predicted_class" in c.get("body", {})], ids=lambda c: c["name"])
def test_the_rule_gives_the_expected_result(case):
    if case["show"] != display_cases.ERROR:
        assert _may_show(case["body"]) is (case["show"] == display_cases.NAME)
    # These are answers that the service can really give, so they must fit its own schema.
    if case["name"] in ("accepted", "accepted_healthy", "low_confidence", "low_confidence_healthy", "two_classes_close", "poor_photo", "disputed_label"):
        answer = PredictionResponse.model_validate(case["body"])
        assert (answer.displayable_class is not None) is _may_show(case["body"])
        assert answer.crop_identity_checked is False and (answer.advisory_message or case["show"] == display_cases.NAME)


def test_there_are_38_entries_and_none_is_approved():
    assert len(ENTRIES) == 38
    assert [i for i in ENTRIES if KB.entries[i]["expert_review"]["status"] == "approved" or KB.entries[i]["review_status"] == "EXPERT_APPROVED"] == []


@pytest.mark.parametrize("disease_id", ENTRIES)
def test_no_entry_gives_advice_before_approval(v1_client, disease_id):
    """Also for the entries that no model class reaches: a made-up class points straight at the entry."""
    app.state.knowledge_base = KB
    view = v1_client.get(f"/v1/knowledge/diseases/{disease_id}/farmer?confidence=1").json()["farmer"]
    assert view["eligible"] is False and view["content"] is None

    entry = KB.entries[disease_id]
    kb = copy.copy(KB)
    kb.index = {**KB.index, "model_class_map": {entry["crop"]: {"made_up": {"status": "mapped", "disease_ids": [disease_id]}}}}
    answer = engine.recommend(kb, RecommendationRequest(prediction_id="p-1", crop=entry["crop"], predicted_class="made_up", prediction_status="ACCEPTED",
                                                        low_confidence=False, state="Gujarat"))
    assert answer.recommendation_status in ("NO_APPROVED_GUIDANCE", "REVIEW_REQUIRED") and "NO_EXPERT_APPROVAL" in answer.reasons
    assert answer.recommendations == [] and answer.evidence == [] and answer.diagnosis_confirmed is False
    texts = [p["text"] for kind in ("cultural", "biological", "organic") for p in entry["management"][kind]["points"]]
    assert not [t for t in texts if t in answer.model_dump_json()]
