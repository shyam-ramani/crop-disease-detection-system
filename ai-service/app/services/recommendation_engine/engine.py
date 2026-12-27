"""Recommendation engine. Order: eligibility, evidence, build, safety check. Any failure gives a safe message and no advice.

It never runs a model, never changes a prediction, and knows only what the knowledge base says.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from app.core.logging import log_event
from app.schemas.recommendation import AdviceWarning, RecommendationRequest, RecommendationResponse
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import builder, eligibility, evidence, messages, safety

ENGINE_VERSION = "1.0.0"
_NAMESPACE = uuid.UUID("6f1b2c1e-5d0c-4e0a-9f43-2f6d5b7a1c55")  # fixed, so the same input gives the same id
logger = logging.getLogger("ai_service.recommendations")


def recommend(kb: KnowledgeBase, request: RecommendationRequest, now: Optional[datetime] = None) -> RecommendationResponse:
    decision = eligibility.check(kb, **request.model_dump(exclude={"prediction_id"}))
    items, proof = [], []
    if decision.eligible:
        items, proof = builder.build(kb, decision.entry, evidence.claims_for(kb, decision.entry))
        broken = safety.problems(kb, decision.entry, items, proof)
        if broken:
            log_event(logger, logging.ERROR, "recommendation_blocked", prediction_id=request.prediction_id,
                      entry=decision.entry["disease_id"], problems=broken)
        if broken or not items:
            items, proof = [], []
            decision = eligibility.Decision("NO_APPROVED_GUIDANCE", messages.NO_GUIDANCE,
                                            ["SAFETY_CHECK_FAILED" if broken else "NO_USABLE_CLAIMS"], decision.warnings)

    version = kb.index["kb_version"]
    known = kb.index["model_class_map"][request.crop].get(request.predicted_class, {"status": None})
    key = "|".join([request.model_dump_json(), version, ENGINE_VERSION, decision.status, *decision.reasons,
                    *(c for i in items for c in i.evidence_claim_ids)])
    return RecommendationResponse(
        recommendation_id=uuid.uuid5(_NAMESPACE, key).hex, prediction_id=request.prediction_id, crop=request.crop,
        disease_or_class=request.predicted_class, display_name=decision.entry["display_name"] if items else None,
        recommendation_status=decision.status, reasons=decision.reasons, message=decision.message,
        recommendations=items, evidence=proof,
        warnings=[AdviceWarning(code=c, message=messages.WARNINGS[c]) for c in decision.warnings],
        requires_expert_review=request.predicted_class is not None and known["status"] != "healthy_class",
        generated_at=now or datetime.now(timezone.utc), knowledge_base_version=version, engine_version=ENGINE_VERSION)
