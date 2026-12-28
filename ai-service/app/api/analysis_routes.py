"""POST /v1/image-analyses and /v1/observation-comparisons. Off by default. They change nothing in /predict and store nothing."""

import json
import logging
import threading
import time
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from pydantic import ValidationError

from app.api.predict_support import load_image, new_prediction_id, record, run_logged
from app.core.config import settings
from app.core.errors import ServiceError
from app.core.logging import log_event
from app.core.metrics import metrics
from app.schemas.image_analysis import ImageAnalysisResponse
from app.schemas.observation import Observation, ObservationComparisonResponse
from app.services.image_analysis.orchestrator import PIPELINE_VERSION, analyse
from app.services.image_analysis.progression import compare

logger = logging.getLogger("ai_service.analysis")
MAX_JSON_LENGTH = 100_000
# One at a time, and never in the way of the queue of /predict.
_lock = threading.Lock()


def _require_enabled() -> None:
    if not settings.enable_advanced_analysis:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Not Found")


analysis_router = APIRouter(prefix="/v1", tags=["advanced-analysis"], dependencies=[Depends(_require_enabled)])


def _quality_config(request: Request) -> Any:
    cfg = getattr(request.app.state, "quality_config", None)
    if cfg is None:
        raise ServiceError(status.HTTP_503_SERVICE_UNAVAILABLE, "MODEL_UNAVAILABLE", "The photo check is currently unavailable.")
    return cfg


def _json(text: str) -> Any:
    """None if the text is no usable JSON object."""
    try:
        value = json.loads(text) if len(text) <= MAX_JSON_LENGTH else None
    except (ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


@analysis_router.post("/image-analyses", response_model=ImageAnalysisResponse)
async def create_image_analysis(
    request: Request,
    file: UploadFile = File(...),
    crop: str = Form(..., description="cotton or groundnut, as chosen by the user."),
    environmental_message: Optional[str] = Form(None, description="JSON text, the same message as for /v1/environmental-assessments."),
    include_pictures: bool = Form(False, description="Adds small pictures of the heat map and of the corrected copy."),
) -> ImageAnalysisResponse:
    crop = crop.strip().lower()
    if crop not in ("cotton", "groundnut"):
        raise ServiceError(status.HTTP_404_NOT_FOUND, "UNSUPPORTED_CROP", "Unsupported crop. Supported crops: cotton, groundnut.")
    manager = request.app.state.model_manager
    predictor, models = manager.get_predictor(crop), getattr(request.app.state, "analysis_models", None)
    if predictor is None or models is None:
        raise ServiceError(status.HTTP_503_SERVICE_UNAVAILABLE, "MODEL_UNAVAILABLE", f"Model for crop '{crop}' is currently unavailable.")
    cfg = _quality_config(request)
    image, facts = await load_image(file)
    # An unreadable message becomes {}, which the environment step reports as INVALID. The photo is still analysed.
    environment = None if environmental_message is None else _json(environmental_message) or {}
    trace = {"prediction_id": new_prediction_id(), "pipeline": "analysis", "crop": crop, "model_version": PIPELINE_VERSION,
             "device": manager.device, **facts}
    deadline = time.monotonic() + settings.inference_timeout_seconds
    knowledge = getattr(request.app.state, "knowledge_base", None)
    result = await run_logged(logger, trace, _lock, image, lambda: analyse(
        predictor, manager.model_version(crop), models, cfg, knowledge, image, crop, environment, include_pictures, deadline,
        trace["prediction_id"]))
    record(logger, trace, result.final_status, result.inference_time_ms, category=result.disease_analysis.unknown.category,
           reasons=result.decision_reasons, analysis_id=result.analysis_id)
    for step in result.trace:
        metrics.observe("ai_analysis_step_seconds", step.duration_ms / 1000, step=step.step)
        if step.status in ("FAILED", "NOT_AVAILABLE"):
            metrics.count("ai_analysis_steps_missing_total", step=step.step, status=step.status)
    return result


def _observation(text: str) -> Observation:
    value = _json(text)
    try:
        return Observation(**(value or {}))
    except (ValidationError, TypeError) as exc:
        fields = sorted({str(e["loc"][0]) for e in exc.errors() if e["loc"]}) if value and isinstance(exc, ValidationError) else []
        known = [f for f in fields if f in Observation.model_fields]  # never repeat what was sent
        raise ServiceError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "INVALID_REQUEST",
            f"An observation is not valid. Check: {', '.join(known) or 'the JSON text and its field names'}.") from None


@analysis_router.post("/observation-comparisons", response_model=ObservationComparisonResponse)
async def create_observation_comparison(
    request: Request,
    current: UploadFile = File(...),
    current_observation: str = Form(..., description="JSON text."),
    previous: Optional[UploadFile] = File(None),
    previous_observation: Optional[str] = Form(None, description="JSON text."),
) -> ObservationComparisonResponse:
    cfg = _quality_config(request)
    if (previous is None) != (previous_observation is None):
        raise ServiceError(status.HTTP_422_UNPROCESSABLE_CONTENT, "INVALID_REQUEST",
                           "Send the earlier photo together with its observation, or neither of them.")
    now_seen = _observation(current_observation)
    seen_before = None if previous_observation is None else _observation(previous_observation)
    image, facts = await load_image(current)
    before = (await load_image(previous))[0] if previous is not None else None
    trace = {"pipeline": "comparison", "crop": now_seen.crop, **facts}
    result = await run_logged(logger, trace, _lock, image, lambda: compare(now_seen, image, seen_before, before, cfg))
    metrics.count("ai_observation_comparisons_total", crop=now_seen.crop, status=result.comparison_status)
    log_event(logger, logging.INFO, "observation_comparison_completed", comparison_id=result.comparison_id,
              status=result.comparison_status, change=result.change_status, reasons=result.reasons, duration_ms=result.duration_ms)
    return result
