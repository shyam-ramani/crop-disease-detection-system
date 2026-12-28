"""API routes for health, model metadata, and Cotton/Groundnut prediction."""

import logging
import threading
import time
from typing import Any, Dict

from fastapi import APIRouter, File, Request, UploadFile, status
from fastapi.responses import JSONResponse, PlainTextResponse

from app.api.predict_support import load_image, new_prediction_id, record, run_logged
from app.core.config import settings
from app.core.decision import decide, quality_problem
from app.core.errors import ServiceError
from app.core.label_safety import safety_fields
from app.core.metrics import metrics
from app.schemas.prediction import HealthResponse, ModelsListResponse, PredictionResponse
from app.services import crop_identity_shadow
from app.services.execution import InvalidModelOutput
from app.services.quality import quality_warnings

router = APIRouter()
logger = logging.getLogger("ai_service.v1")

# One V1 inference at a time: PyTorch already uses every core for a single image.
_inference_lock = threading.Lock()


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    manager = request.app.state.model_manager
    crops = manager.available_crops()
    loaded_map = {c: (manager.get_predictor(c) is not None) for c in ("cotton", "groundnut")}
    v2_enabled = bool(settings.enable_v2_reliability_pipeline)
    rm = getattr(request.app.state, "reliability_manager", None)
    v2_ready = bool(v2_enabled and rm is not None and rm.ready)
    if all(loaded_map.values()):
        svc_status = "degraded" if (v2_enabled and not v2_ready) else "healthy"
    else:
        svc_status = "degraded" if crops else "unhealthy"
    return HealthResponse(
        status=svc_status,
        models_loaded=loaded_map,
        available_crops=crops,
        device=manager.device,
        v2_pipeline_ready=v2_ready,
    )


@router.get("/ready")
def get_ready(request: Request):
    manager = getattr(request.app.state, "model_manager", None)
    loaded_map = (
        {c: (manager.get_predictor(c) is not None) for c in ("cotton", "groundnut")}
        if manager is not None
        else {"cotton": False, "groundnut": False}
    )
    v2_enabled = bool(settings.enable_v2_reliability_pipeline)
    rm = getattr(request.app.state, "reliability_manager", None)
    v2_ready = bool(v2_enabled and rm is not None and rm.ready)
    is_ready = all(loaded_map.values()) and (not v2_enabled or v2_ready)
    payload = {
        "ready": is_ready,
        "status": "ready" if is_ready else "not_ready",
        "models_loaded": loaded_map,
        "v2_enabled": v2_enabled,
        "v2_pipeline_ready": v2_ready,
    }
    # Per-crop reasons are fixed safe strings; paths and exceptions stay in the logs.
    payload["errors"] = dict(getattr(manager, "errors", None) or {})
    if not is_ready:
        logger.warning("not_ready models_loaded=%s v2_enabled=%s v2_ready=%s", loaded_map, v2_enabled, v2_ready)
    return JSONResponse(
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )


@router.get("/metrics", response_class=PlainTextResponse)
def get_metrics() -> PlainTextResponse:
    """Counters and timings of this process in the Prometheus text format."""
    return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4; charset=utf-8")


@router.get("/models", response_model=ModelsListResponse)
def get_models(request: Request) -> ModelsListResponse:
    manager = request.app.state.model_manager
    return ModelsListResponse(models=manager.list_models_metadata())


def _build_response(
    predictor: Any, version: str, prediction_id: str, image: Any, crop: str, quality_cfg: Dict[str, Any] | None
) -> PredictionResponse:
    t0 = time.perf_counter()
    result = predictor.predict(image, top_k=3, use_temperature=True)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if any(t["class"] not in predictor.class_names for t in result["top_3"]):
        raise InvalidModelOutput("The predictor returned a class it was not trained on.")

    warnings = quality_warnings(image, crop, quality_cfg) if quality_cfg else []
    safety = safety_fields(crop, result["predicted_class"])
    if safety and warnings:
        safety["advisory_message"] += f" {quality_problem(warnings)}"
    decision = decide(result["top_3"], result["low_confidence"], warnings, bool(safety))
    return PredictionResponse(**{
        "prediction_id": prediction_id,
        "crop": crop,
        "predicted_class": result["predicted_class"],
        "confidence": result["confidence"],
        "top_3": result["top_3"],
        "model_name": f"{crop}_{predictor.config.get('arch', 'efficientnet_b0')}",
        "inference_time_ms": elapsed_ms,
        "raw_confidence": result.get("raw_confidence"),
        "model_version": version,
        "quality_warnings": warnings,
        **decision,
        **safety,
    })


async def _predict_for_crop(crop: str, request: Request, file: UploadFile) -> PredictionResponse:
    manager = request.app.state.model_manager
    predictor = manager.get_predictor(crop)
    if predictor is None:
        logger.warning("v1_model_unavailable crop=%s", crop)
        raise ServiceError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_UNAVAILABLE",
            f"Model for crop '{crop}' is currently unavailable.",
        )

    image, image_facts = await load_image(file)
    version, prediction_id = manager.model_version(crop), new_prediction_id()
    trace = {
        "prediction_id": prediction_id, "pipeline": "v1", "crop": crop, "model_version": version,
        "device": manager.device, **image_facts,
    }
    quality_cfg = getattr(request.app.state, "quality_config", None)
    shadow = getattr(request.app.state, "crop_identity_shadow", None)  # None unless switched on for research
    shadow_photo = await crop_identity_shadow.copy_photo(shadow, image)
    response = await run_logged(
        logger, trace, _inference_lock, image,
        lambda: _build_response(predictor, version, prediction_id, image, crop, quality_cfg),
    )
    record(
        logger, trace, response.prediction_status, response.inference_time_ms,
        predicted=response.predicted_class, calibrated_confidence=response.confidence,
        margin=response.confidence_margin, reasons=response.decision_reasons,
    )
    crop_identity_shadow.hand_over(shadow, shadow_photo, crop, crop_identity_shadow.V1Result(
        prediction_id, response.prediction_status, response.predicted_class, response.confidence))
    return response


@router.post("/predict/cotton", response_model=PredictionResponse)
async def predict_cotton(request: Request, file: UploadFile = File(...)) -> PredictionResponse:
    return await _predict_for_crop("cotton", request, file)


@router.post("/predict/groundnut", response_model=PredictionResponse)
async def predict_groundnut(request: Request, file: UploadFile = File(...)) -> PredictionResponse:
    return await _predict_for_crop("groundnut", request, file)


@router.post("/predict/{crop}", include_in_schema=False)
async def predict_unsupported_crop(crop: str) -> None:
    raise ServiceError(
        status.HTTP_404_NOT_FOUND,
        "UNSUPPORTED_CROP",
        "Unsupported crop. Supported crops: cotton, groundnut.",
    )
