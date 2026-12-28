"""Isolated experimental API routes for Tomato Leaf Disease prediction.

Does NOT modify Cotton/Groundnut V1 routes, /health, /ready, or /models.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, File, Request, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.predict_support import load_image, new_prediction_id, record, run_logged
from app.core.errors import ServiceError
from app.services.quality import quality_warnings
from app.services.tomato_service import TomatoPredictor

tomato_router = APIRouter()
logger = logging.getLogger("ai_service.tomato")
_tomato_lock = threading.Lock()

TomatoStatus = Literal[
    "PREDICTED_PROVISIONAL",
    "REQUIRES_EXPERT_REVIEW",
    "UNCERTAIN",
    "UNSUPPORTED_OR_UNKNOWN",
]


class TomatoTopPrediction(BaseModel):
    class_name: str = Field(..., alias="class", min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0, allow_inf_nan=False)
    model_config = {"populate_by_name": True}


class TomatoPredictionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    prediction_id: str
    success: Literal[True] = True
    crop: Literal["tomato"] = "tomato"
    predicted_class: str
    displayable_class: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0, allow_inf_nan=False)
    raw_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    confidence_margin: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    prediction_status: TomatoStatus
    class_tier: str
    low_confidence: bool
    requires_expert_review: bool = True
    treatment_recommendation_allowed: Literal[False] = False
    experimental: Literal[True] = True
    ood_detection_validated: Literal[False] = False
    crop_identity_checked: Literal[False] = False
    decision_reasons: List[str] = Field(default_factory=list)
    quality_warnings: List[str] = Field(default_factory=list)
    advisory_message: str
    disclaimer: str
    confidence_note: str
    temperature: float
    top_3: List[TomatoTopPrediction]
    model_name: str
    model_version: str
    inference_time_ms: float = Field(..., ge=0.0, allow_inf_nan=False)


@tomato_router.get("/experimental/models/tomato")
def get_tomato_model(request: Request) -> Dict[str, Any]:
    predictor: Optional[TomatoPredictor] = getattr(request.app.state, "tomato_predictor", None)
    if predictor is None:
        return {"crop": "tomato", "status": "experimental", "ready": False, "production_selectable": False}
    return predictor.metadata()


@tomato_router.post("/experimental/predict/tomato", response_model=TomatoPredictionResponse)
async def predict_tomato(request: Request, file: UploadFile = File(...)) -> TomatoPredictionResponse:
    predictor: Optional[TomatoPredictor] = getattr(request.app.state, "tomato_predictor", None)
    if predictor is None or not predictor.ready:
        raise ServiceError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "TOMATO_MODEL_UNAVAILABLE",
            "Experimental Tomato model is currently unavailable.",
        )

    image, image_facts = await load_image(file)
    prediction_id = new_prediction_id()
    trace = {
        "prediction_id": prediction_id,
        "pipeline": "tomato_experimental",
        "crop": "tomato",
        "model_version": predictor.registry.get("model_version", "0.1.0-experimental"),
        "device": str(predictor.device),
        **image_facts,
    }
    quality_cfg = getattr(request.app.state, "quality_config", None)

    def _run() -> TomatoPredictionResponse:
        warnings = (
            quality_warnings(image, "tomato", quality_cfg)
            if quality_cfg and "tomato" in (quality_cfg.get("blur_min_by_crop") or {})
            else []
        )
        res = predictor.predict(image, top_k=3, quality_warnings=warnings)
        return TomatoPredictionResponse(prediction_id=prediction_id, **res)

    response = await run_logged(logger, trace, _tomato_lock, image, _run)
    record(
        logger,
        trace,
        response.prediction_status,
        response.inference_time_ms,
        predicted=response.predicted_class,
        calibrated_confidence=response.confidence,
        margin=response.confidence_margin,
        reasons=response.decision_reasons,
    )
    return response
