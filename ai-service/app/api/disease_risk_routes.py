"""POST /v1/disease-risk-assessments. Compares readings with documented conditions. No diagnosis, no risk level, no advice."""

import logging

from fastapi import APIRouter, Request, status

from app.api.knowledge_routes import require_knowledge_base
from app.core.errors import ServiceError
from app.core.logging import log_event
from app.core.metrics import metrics
from app.schemas.disease_risk import DiseaseRiskRequest, DiseaseRiskResponse
from app.services.disease_risk.engine import assess_risk
from app.services.environmental_intelligence.engine import assess

disease_risk_router = APIRouter(prefix="/v1/disease-risk-assessments", tags=["disease risk"])
logger = logging.getLogger("ai_service.disease_risk")


@disease_risk_router.post("", response_model=DiseaseRiskResponse)
def create_disease_risk_assessment(body: DiseaseRiskRequest, request: Request) -> DiseaseRiskResponse:
    kb = require_knowledge_base(request)
    environment = assess(kb, body.environmental_message)
    if body.environmental_assessment_id not in (None, environment.assessment_id):
        raise ServiceError(status.HTTP_409_CONFLICT, "ENVIRONMENTAL_ASSESSMENT_MISMATCH",
                           "The message no longer gives this environmental assessment. Leave the id out, or ask for a new one.")
    result = assess_risk(kb, environment, body.disease_ids)
    metrics.count("ai_disease_risk_assessments_total", crop=result.crop, status=result.assessment_status)
    log_event(logger, logging.INFO, "disease_risk_assessment_completed", assessment_id=result.assessment_id,
              environmental_assessment_id=result.environmental_assessment_id, crop=result.crop, origin=result.data_origin,
              status=result.assessment_status, diseases=len(result.diseases))
    return result
