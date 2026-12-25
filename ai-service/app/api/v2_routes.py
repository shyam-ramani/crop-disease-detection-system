"""Versioned /v2 reliability endpoints guarded by ENABLE_V2_RELIABILITY_PIPELINE."""

import logging

import anyio
from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status

from app.core.config import settings
from app.schemas.reliability import ReliabilityV2Response, V2HealthResponse
from app.utils.image_validation import validate_and_load_rgb

v2_router = APIRouter(prefix="/v2", tags=["v2-reliability"])
logger = logging.getLogger("ai_service.v2")


@v2_router.get("/health", response_model=V2HealthResponse)
def get_v2_health(request: Request) -> V2HealthResponse:
    enabled = bool(settings.enable_v2_reliability_pipeline)
    rm = getattr(request.app.state, "reliability_manager", None)
    ready = bool(enabled and rm is not None and rm.ready)
    device = rm.device if rm is not None else "cpu"
    versions = rm.model_versions() if (rm is not None and rm.ready) else {}
    return V2HealthResponse(
        enabled=enabled,
        ready=ready,
        device=device,
        model_versions=versions,
    )


@v2_router.post("/predict/{crop}", response_model=ReliabilityV2Response)
async def predict_v2(crop: str, request: Request, file: UploadFile = File(...)) -> ReliabilityV2Response:
    if not settings.enable_v2_reliability_pipeline:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="V2 reliability pipeline is disabled.",
        )

    normalized_crop = crop.strip().lower()
    if normalized_crop not in ("cotton", "groundnut"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unsupported crop endpoint. Supported crops: cotton, groundnut.",
        )

    rm = getattr(request.app.state, "reliability_manager", None)
    if rm is None or not rm.ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="V2 reliability pipeline is currently unavailable.",
        )

    rgb_image, _ = await validate_and_load_rgb(file, settings.max_upload_bytes)
    try:
        result = await anyio.to_thread.run_sync(rm.predict, rgb_image, normalized_crop)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="V2 reliability inference failed due to an internal processing error.",
        )
    finally:
        rgb_image.close()

    logger.info(
        "v2_predict crop=%s gate_status=%s detected_crop=%s expert_review=%s time_ms=%.2f",
        normalized_crop,
        result["gate_status"],
        result.get("detected_crop"),
        result["requires_expert_review"],
        result["inference_time_ms"],
    )
    return ReliabilityV2Response(**result)
