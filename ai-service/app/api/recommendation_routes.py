"""POST /v1/recommendations. Separate from prediction: it runs no model and changes no result."""

import logging

from fastapi import APIRouter, Request

from app.api.knowledge_routes import require_knowledge_base
from app.core.logging import log_event
from app.core.metrics import metrics
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.services.recommendation_engine.engine import recommend

recommendation_router = APIRouter(prefix="/v1/recommendations", tags=["recommendations"])
logger = logging.getLogger("ai_service.recommendations")


@recommendation_router.post("", response_model=RecommendationResponse)
def create_recommendation(body: RecommendationRequest, request: Request) -> RecommendationResponse:
    result = recommend(require_knowledge_base(request), body)
    metrics.count("ai_recommendations_total", crop=result.crop, status=result.recommendation_status)
    log_event(logger, logging.INFO, "recommendation_completed", prediction_id=result.prediction_id, crop=result.crop,
              status=result.recommendation_status, reasons=result.reasons, items=len(result.recommendations))
    return result
