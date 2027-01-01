"""Is this request really from our backend, and may this prediction lead to advice at all?

This service stores no predictions. The backend reads the record from its database, checks who owns it, and signs the whole
request with a key that only the two servers have. A browser cannot make that signature.
"""

import hashlib
import hmac
import re
import time
from datetime import datetime, timedelta
from typing import Optional

from app.core.decision import ACCEPTED
from app.schemas.advisory import AdvisoryRequest
from app.services.agentic_advisory.configuration import PREDICTION_MAX_AGE_DAYS, SIGNATURE_MAX_AGE_SECONDS
from app.services.knowledge import CONFIDENCE_MIN, KnowledgeBase
from app.services.recommendation_engine import eligibility, messages
from app.services.recommendation_engine.eligibility import Decision

# The knowledge base says these things about itself. They stop approved advice, but an expert may still read a draft.
DRAFT_BLOCKERS = {"NO_EXPERT_APPROVAL", "KNOWLEDGE_INCOMPLETE", "GUJARAT_NOT_ESTABLISHED", "GUJARAT_EVIDENCE_CONFLICTS",
                  "LABORATORY_CONFIRMATION_REQUIRED"}
_NONCE = re.compile(r"[A-Za-z0-9_-]{16,64}")


def sign(key: str, timestamp: str, nonce: str, body: bytes) -> str:
    """Neither the timestamp nor the nonce can hold a dot, so the three parts cannot be shifted."""
    return hmac.new(key.encode(), f"{timestamp}.{nonce}.".encode() + body, hashlib.sha256).hexdigest()


def headers_problem(timestamp: Optional[str], nonce: Optional[str], signature: Optional[str]) -> bool:
    """What can be refused before the body is read."""
    if not timestamp or not nonce or not signature or not (timestamp.isascii() and timestamp.isdigit() and len(timestamp) <= 12):
        return True
    return not _NONCE.fullmatch(nonce) or abs(time.time() - int(timestamp)) > SIGNATURE_MAX_AGE_SECONDS


def signature_matches(key: str, timestamp: str, nonce: str, signature: str, body: bytes) -> bool:
    return hmac.compare_digest(sign(key, timestamp, nonce, body).encode(), signature.encode("utf-8", "replace"))


def owned_by_requester(request: AdvisoryRequest) -> bool:
    """The signed-in farmer must own both records, and the prediction must not belong to another farm. See check() for one without a farm."""
    farmer, prediction, farm = request.requester.farmer_id, request.prediction, request.farm_context
    return prediction.farmer_id == farmer and farm.farmer_id == farmer and prediction.farm_id in (None, farm.farm_id)


def check(kb: KnowledgeBase, request: AdvisoryRequest, now: datetime) -> Decision:
    """The rules of /v1/recommendations, plus the facts that only the stored record knows."""
    p = request.prediction
    failed = [code for code, bad in (
        ("PREDICTION_INVALIDATED", p.invalidated), ("PREDICTION_IS_SIMULATED", p.inference_source != "FASTAPI"),
        ("MODEL_VERSION_MISSING", p.model_version is None), ("CONFIDENCE_MISSING", p.confidence is None),
        # Without it nobody knows whether the soil test and the district belong to the plant on the photo.
        ("PREDICTION_FARM_MISSING", p.farm_id is None),
        ("PREDICTION_TOO_OLD", now - p.predicted_at > timedelta(days=PREDICTION_MAX_AGE_DAYS)),
        ("PREDICTION_DATE_IN_FUTURE", p.predicted_at - now > timedelta(seconds=SIGNATURE_MAX_AGE_SECONDS))) if bad]
    if failed:
        return Decision("NOT_ELIGIBLE", messages.FAILED, failed)
    uncertain = p.low_confidence or p.confidence < CONFIDENCE_MIN
    decision = eligibility.check(kb, p.crop, p.disease, p.status, p.gate_status, uncertain, request.farm_context.state)
    if p.requires_expert_review and p.status == ACCEPTED and decision.status in ("AVAILABLE", "NO_APPROVED_GUIDANCE"):
        return Decision("REVIEW_REQUIRED", messages.UNCERTAIN, ["PREDICTION_NEEDS_EXPERT_REVIEW"], decision.warnings)
    return decision


def draft_allowed(decision: Decision) -> bool:
    return decision.status == "NO_APPROVED_GUIDANCE" and set(decision.reasons) <= DRAFT_BLOCKERS
