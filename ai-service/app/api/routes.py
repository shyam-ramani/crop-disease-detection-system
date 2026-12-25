"""API routes for health, model metadata, and Cotton/Groundnut prediction."""

import time
from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.schemas.prediction import HealthResponse, ModelsListResponse, PredictionResponse
from app.utils.image_validation import validate_and_load_rgb

router = APIRouter()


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
    return JSONResponse(
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )


@router.get("/models", response_model=ModelsListResponse)
def get_models(request: Request) -> ModelsListResponse:
    manager = request.app.state.model_manager
    return ModelsListResponse(models=manager.list_models_metadata())


async def _predict_for_crop(crop: str, request: Request, file: UploadFile) -> PredictionResponse:
    manager = request.app.state.model_manager
    predictor = manager.get_predictor(crop)
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Model for crop '{crop}' is currently unavailable.",
        )

    rgb_image, _ = await validate_and_load_rgb(file, settings.max_upload_bytes)
    t0 = time.perf_counter()
    try:
        result = predictor.predict(rgb_image, top_k=3, use_temperature=True)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Inference failed due to an internal processing error.",
        )
    finally:
        rgb_image.close()
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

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
    )


@router.post("/predict/cotton", response_model=PredictionResponse)
async def predict_cotton(request: Request, file: UploadFile = File(...)) -> PredictionResponse:
    return await _predict_for_crop("cotton", request, file)


@router.post("/predict/groundnut", response_model=PredictionResponse)
async def predict_groundnut(request: Request, file: UploadFile = File(...)) -> PredictionResponse:
    return await _predict_for_crop("groundnut", request, file)
