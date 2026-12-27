"""POST /v1/environmental-assessments. Describes air and soil. It never speaks about a disease and stores nothing."""

import logging

from fastapi import APIRouter, Request

from app.core.logging import log_event
from app.core.metrics import metrics
from app.schemas.environment import EnvironmentalAssessmentRequest, EnvironmentalAssessmentResponse
from app.services.environmental_intelligence.engine import assess

environment_router = APIRouter(prefix="/v1/environmental-assessments", tags=["environment"])
logger = logging.getLogger("ai_service.environment")


@environment_router.post("", response_model=EnvironmentalAssessmentResponse)
def create_environmental_assessment(body: EnvironmentalAssessmentRequest, request: Request) -> EnvironmentalAssessmentResponse:
    # Checking the readings needs no knowledge base, so a missing one only switches the descriptions off.
    result = assess(getattr(request.app.state, "knowledge_base", None), body)
    metrics.count("ai_environmental_assessments_total", crop=result.crop, status=result.data_quality_status)
    log_event(logger, logging.INFO, "environmental_assessment_completed", assessment_id=result.assessment_id, crop=result.crop,
              origin=result.data_origin, quality=result.data_quality_status, readings=len(result.sensor_readings),
              described=sum(i.status == "DESCRIBED" for i in result.environmental_interpretation))
    return result
