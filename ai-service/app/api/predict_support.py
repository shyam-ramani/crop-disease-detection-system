"""Steps shared by the V1 and V2 prediction routes: time limit, failure mapping, logs and metrics."""

import logging
import threading
import uuid
from typing import Any, Callable, Dict, Tuple

from fastapi import UploadFile
from PIL import Image

from app.core.config import settings
from app.core.logging import log_event
from app.core.metrics import metrics
from app.services.execution import run_inference, to_service_error
from app.utils.image_validation import validate_and_load_rgb


def new_prediction_id() -> str:
    return uuid.uuid4().hex


async def load_image(file: UploadFile) -> Tuple[Image.Image, Dict[str, Any]]:
    """Validate the upload. Also returns facts that are safe to log: no file name, no EXIF, no bytes."""
    image, fmt = await validate_and_load_rgb(file, settings.max_upload_bytes)
    return image, {"image_format": fmt, "image_width": image.width, "image_height": image.height}


async def run_logged(
    logger: logging.Logger, trace: Dict[str, Any], lock: threading.Lock, image: Image.Image, func: Callable[[], Any]
) -> Any:
    """Run func with the time limit. func must build the final response, so a bad one also fails here."""
    try:
        return await run_inference(lock, image, settings.inference_timeout_seconds, func)
    except Exception as exc:
        error = to_service_error(exc)
        # Two lines: the event is always short and searchable, the traceback stays in the server log.
        log_event(logger, logging.ERROR, "prediction_failed", **trace, error_code=error.error_code)
        logger.error("prediction_failed_detail", exc_info=exc)
        raise error from None


def record(logger: logging.Logger, trace: Dict[str, Any], outcome: str, inference_ms: float, **fields: Any) -> None:
    metrics.count("ai_predictions_total", pipeline=trace["pipeline"], crop=trace["crop"], outcome=outcome,
                  model_version=trace["model_version"])
    metrics.observe("ai_inference_seconds", inference_ms / 1000.0, pipeline=trace["pipeline"], crop=trace["crop"])
    log_event(logger, logging.INFO, "prediction_completed", **trace, outcome=outcome, **fields, inference_ms=inference_ms)
