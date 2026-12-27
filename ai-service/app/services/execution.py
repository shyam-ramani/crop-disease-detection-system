"""Run blocking inference off the event loop with a time limit and safe, distinct errors."""

import threading
import time
from typing import Any, Callable

import anyio
from fastapi import status
from PIL import Image
from pydantic import ValidationError

from app.core.errors import ServiceError
from app.utils.artifacts import is_out_of_memory


class InvalidModelOutput(ValueError):
    """The model returned something that must not be reported as a prediction."""


class _Busy(Exception):
    pass


def to_service_error(exc: BaseException) -> ServiceError:
    """Map a failure to a public error. The caller logs the original exception."""
    if isinstance(exc, ServiceError):
        return exc
    if isinstance(exc, (TimeoutError, _Busy)):
        return ServiceError(
            status.HTTP_504_GATEWAY_TIMEOUT, "INFERENCE_TIMEOUT", "The prediction took too long. Please try again.")
    if is_out_of_memory(exc):
        return ServiceError(
            status.HTTP_503_SERVICE_UNAVAILABLE, "INSUFFICIENT_MEMORY",
            "The service is temporarily out of memory. Please try again later.")
    if isinstance(exc, (InvalidModelOutput, ValidationError)):
        return ServiceError(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "INVALID_MODEL_OUTPUT",
            "The model returned an invalid result, so no prediction was made.")
    return ServiceError(
        status.HTTP_500_INTERNAL_SERVER_ERROR, "INFERENCE_FAILED",
        "Inference failed due to an internal processing error.")


async def run_inference(lock: threading.Lock, image: Image.Image, timeout_s: float, func: Callable[[], Any]) -> Any:
    """Run func() alone under lock. Requests that are still queued at the deadline never start.

    A running PyTorch call cannot be interrupted: the client gets its answer on time, and the
    abandoned call finishes in the background before the next one starts.
    """
    deadline = time.monotonic() + timeout_s

    def work() -> Any:
        try:
            if not lock.acquire(timeout=max(0.0, deadline - time.monotonic())):
                raise _Busy()
            try:
                return func()
            finally:
                lock.release()
        finally:
            image.close()

    with anyio.fail_after(timeout_s):
        return await anyio.to_thread.run_sync(work, abandon_on_cancel=True)
