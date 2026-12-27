"""Disease risk assessment. Order: environmental assessment, place, evidence, comparison, safety check.

It compares readings with what sources say about a disease and shows what is missing for a conclusion. It gives no risk level and no
probability, runs no model, calls no recommendation engine and stores nothing.
"""

import json
import logging
import uuid
from typing import List, Optional

from app.core.logging import log_event
from app.schemas.disease_risk import DiseaseAssessment, DiseaseRiskResponse, DiseaseWithoutRule
from app.schemas.environment import EnvironmentalAssessmentResponse
from app.services.claims import proof
from app.services.disease_risk import messages, safety
from app.services.disease_risk.assessment import assess_disease, withheld
from app.services.disease_risk.rule_registry import NO_RULE, REGISTRY_VERSION, RULES
from app.services.knowledge import KnowledgeBase

ENGINE_VERSION = "1.0.0"
_NAMESPACE = uuid.UUID("b5b0c1de-6a57-4f0c-9d0b-3f1f0f7f5a77")  # fixed, so the same input gives the same id
# From the furthest result to the earliest stop.
_ORDER = ("ASSESSMENT_AVAILABLE", "REVIEW_REQUIRED", "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE", "INSUFFICIENT_DATA",
          "STALE_ENVIRONMENTAL_DATA", "INVALID_ENVIRONMENTAL_DATA", "GEOGRAPHIC_SCOPE_MISMATCH", "UNSUPPORTED_DISEASE")
# Warnings of the environmental assessment that also matter here. Its descriptions, such as "high humidity", are not used at all.
_KEEP = {"SIMULATED_DATA", "MANUAL_DATA", "MESSAGE_TIME_IN_FUTURE", "RECEIVED_TIME_IN_FUTURE", "RECEIVED_BEFORE_SENT", "SEVERAL_SENSORS"}
logger = logging.getLogger("ai_service.disease_risk")


def _overall(items: List[DiseaseAssessment]) -> str:
    return min((i.status for i in items), key=_ORDER.index)


def assess_risk(kb: KnowledgeBase, environment: EnvironmentalAssessmentResponse, disease_ids: Optional[List[str]] = None) -> DiseaseRiskResponse:
    """Give it the fresh result of the environmental engine, never one that came from outside."""
    region = kb.index["region"].split(",")[0]
    state = ((environment.location and environment.location.state) or "").strip()
    place_problem = "" if state.casefold() == region.casefold() else "REGION_NOT_COVERED" if state else "STATE_NOT_GIVEN"
    wanted = list(dict.fromkeys(disease_ids)) if disease_ids else [r.disease_id for r in RULES.values() if r.crop == environment.crop]

    items, claims = [], {}
    for disease_id in wanted:
        item, support = assess_disease(kb, environment, disease_id, place_problem)
        items.append(item)
        claims.update({c.claim_id: c for c in support})

    response = DiseaseRiskResponse(
        assessment_id="", environmental_assessment_id=environment.assessment_id, assessment_status=_overall(items),
        assessment_timestamp=environment.assessment_timestamp, statement=messages.STATEMENT, diseases=items,
        diseases_without_rule=[
            DiseaseWithoutRule(disease_id=i, evidence_class=NO_RULE[i][0], reason=NO_RULE[i][1])
            for i, e in kb.entries.items() if e["crop"] == environment.crop and i in NO_RULE],
        evidence=[proof(kb, c) for c in claims.values()], warnings=[w for w in environment.warnings if w.code in _KEEP],
        limitations=messages.LIMITATIONS, knowledge_base_version=kb.index["kb_version"],
        environmental_engine_version=environment.engine_version, rule_registry_version=REGISTRY_VERSION, engine_version=ENGINE_VERSION,
        **{name: getattr(environment, name) for name in (
            "device_id", "farm_id", "crop", "crop_stage", "location", "data_origin", "data_quality_status", "missing_parameters",
            "stale_parameters", "suspicious_parameters", "invalid_parameters", "uncalibrated_parameters")})
    broken = safety.problems(kb, environment, response, region)
    if broken:
        log_event(logger, logging.ERROR, "disease_risk_blocked", environmental_assessment_id=environment.assessment_id, problems=broken)
        response.diseases = [withheld(i) for i in wanted]
        response.evidence = []
        response.assessment_status = "REVIEW_REQUIRED"
    facts = response.model_dump(mode="json", exclude={"assessment_id", "assessment_timestamp"})
    response.assessment_id = uuid.uuid5(_NAMESPACE, json.dumps(facts, sort_keys=True)).hex
    return response
