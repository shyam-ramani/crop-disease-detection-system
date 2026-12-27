"""Versioned /v2 reliability endpoints guarded by ENABLE_V2_RELIABILITY_PIPELINE."""

import logging
import threading
from typing import Any

from fastapi import APIRouter, File, Request, UploadFile, status

from app.api.predict_support import load_image, new_prediction_id, record, run_logged
from app.core.config import settings
from app.core.decision import UNKNOWN, decide
from app.core.errors import ServiceError
from app.core.label_safety import safety_fields
from app.core.metrics import metrics
from app.schemas.reliability import ReliabilityV2Response, V2HealthResponse

v2_router = APIRouter(prefix="/v2", tags=["v2-reliability"])
logger = logging.getLogger("ai_service.v2")

# One V2 pipeline run at a time, so a queued request can give up at its deadline.
_inference_lock = threading.Lock()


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


def _build_response(rm: Any, prediction_id: str, image: Any, crop: str) -> ReliabilityV2Response:
    result = {**rm.predict(image, crop), "prediction_id": prediction_id}
    disease = result.get("disease_prediction")
    if not disease:
        # No stage found a disease this service knows. A rejection never says the plant is healthy.
        failed = result["gate_status"] == "INTERNAL_ERROR"
        return ReliabilityV2Response(**{
            **result, "prediction_status": None if failed else UNKNOWN, "decision_reasons": [result["gate_status"]]})

    safety = safety_fields(crop, disease["predicted_class"])
    decision = decide(disease["top_3"], disease["low_confidence"], unverified_label=bool(safety))
    advisory = decision.pop("advisory_message")
    return ReliabilityV2Response(**{
        **result, **decision,
        "disease_prediction": {**disease, "low_confidence": decision["low_confidence"],
                               "advisory_message": advisory, **safety},
    })


@v2_router.post("/predict/{crop}", response_model=ReliabilityV2Response)
async def predict_v2(crop: str, request: Request, file: UploadFile = File(...)) -> ReliabilityV2Response:
    if not settings.enable_v2_reliability_pipeline:
        raise ServiceError(
            status.HTTP_404_NOT_FOUND,
            "V2_DISABLED",
            "V2 reliability pipeline is disabled.",
        )

    normalized_crop = crop.strip().lower()
    if normalized_crop not in ("cotton", "groundnut"):
        raise ServiceError(
            status.HTTP_404_NOT_FOUND,
            "UNSUPPORTED_CROP",
            "Unsupported crop endpoint. Supported crops: cotton, groundnut.",
        )

    rm = getattr(request.app.state, "reliability_manager", None)
    if rm is None or not rm.ready:
        raise ServiceError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_UNAVAILABLE",
            "V2 reliability pipeline is currently unavailable.",
        )

    image, image_facts = await load_image(file)
    prediction_id = new_prediction_id()
    versions = rm.model_versions(normalized_crop)
    trace = {
        "prediction_id": prediction_id, "pipeline": "v2", "crop": normalized_crop, "model_version": versions["disease"],
        "device": rm.device, **image_facts,
    }
    response = await run_logged(
        logger, trace, _inference_lock, image, lambda: _build_response(rm, prediction_id, image, normalized_crop)
    )
    disease = response.disease_prediction
    # An accepted photo is counted by its decision, a rejected one by the stage that rejected it.
    outcome = response.prediction_status if disease else response.gate_status
    if outcome == "INTERNAL_ERROR":
        metrics.count("ai_errors_total", error_code="V2_STAGE_FAILED")
    record(
        logger, trace, outcome, response.inference_time_ms, gate_status=response.gate_status,
        detected_crop=response.detected_crop, gate_confidence=response.gate_confidence,
        predicted=disease.predicted_class if disease else None,
        calibrated_confidence=disease.confidence if disease else None,
        margin=response.confidence_margin, reasons=response.decision_reasons,
    )
    return response
