"""API routes for health, model metadata, and Cotton/Groundnut prediction."""

import logging
import threading
import time
from typing import Any, Dict, List, Tuple

import anyio
from fastapi import APIRouter, File, Request, UploadFile, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.errors import ServiceError
from app.schemas.prediction import HealthResponse, ModelsListResponse, PredictionResponse
from app.services.quality import quality_warnings
from app.utils.image_validation import validate_and_load_rgb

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


@router.get("/models", response_model=ModelsListResponse)
def get_models(request: Request) -> ModelsListResponse:
    manager = request.app.state.model_manager
    return ModelsListResponse(models=manager.list_models_metadata())


def _run_inference(
    predictor: Any, rgb_image: Any, crop: str, quality_cfg: Dict[str, Any] | None
) -> Tuple[Dict[str, Any], List[str], float]:
    with _inference_lock:
        t0 = time.perf_counter()
        result = predictor.predict(rgb_image, top_k=3, use_temperature=True)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return result, (quality_warnings(rgb_image, crop, quality_cfg) if quality_cfg else []), elapsed_ms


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

    rgb_image, _ = await validate_and_load_rgb(file, settings.max_upload_bytes)
    quality_cfg = getattr(request.app.state, "quality_config", None)
    try:
        # Off the event loop, so /health and /ready still answer during inference.
        result, warnings, elapsed_ms = await anyio.to_thread.run_sync(
            _run_inference, predictor, rgb_image, crop, quality_cfg
        )
    except Exception:
        logger.exception("v1_inference_failed crop=%s", crop)
        raise ServiceError(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INFERENCE_FAILED",
            "Inference failed due to an internal processing error.",
        )
    finally:
        rgb_image.close()

    needs_review = bool(result["low_confidence"] or warnings)
    logger.info(
        "v1_predict crop=%s predicted=%s confidence=%.4f low_confidence=%s quality_warnings=%s "
        "expert_review=%s time_ms=%.2f",
        crop, result["predicted_class"], result["confidence"], result["low_confidence"],
        ",".join(warnings) or "none", needs_review, elapsed_ms,
    )

    arch = predictor.config.get("arch", "efficientnet_b0")
    return PredictionResponse(
        success=True,
        crop=crop,
        predicted_class=result["predicted_class"],
        confidence=result["confidence"],
        low_confidence=result["low_confidence"],
        top_3=result["top_3"],
        model_name=f"{crop}_{arch}",
        inference_time_ms=elapsed_ms,
        raw_confidence=result.get("raw_confidence"),
        model_version=manager.model_version(crop),
        quality_warnings=warnings,
        requires_expert_review=needs_review,
    )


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
