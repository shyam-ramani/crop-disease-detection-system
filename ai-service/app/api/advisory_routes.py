"""POST /v1/agricultural-advisories. Off by default. Only the backend can call it, with a signed request. It stores nothing.

It runs no model and cannot change a prediction.
"""

import logging
import traceback
from typing import Any, Callable

from fastapi import APIRouter, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app.api.knowledge_routes import require_knowledge_base
from app.core.config import settings
from app.core.errors import ServiceError
from app.core.logging import log_event
from app.core.metrics import metrics
from app.schemas.advisory import AdvisoryRequest, AdvisoryResponse
from app.services.agentic_advisory.configuration import MAX_BODY_BYTES
from app.services.agentic_advisory.prediction_context import headers_problem, owned_by_requester, signature_matches

logger = logging.getLogger("ai_service.advisory")
_HEADERS = {
    "X-Advisory-Timestamp": "Unix time in seconds.",
    "X-Advisory-Nonce": "A new random value for each call: 16 to 64 letters, digits, _ or -. Each value is accepted once.",
    "X-Advisory-Signature": "HMAC-SHA256 in hex of the timestamp, a dot, the nonce, a dot, and the exact bytes of the body."}


class AdvisoryError(ServiceError):
    """Codes of this address only. They are listed in its own contract, not in the one agreed for predictions."""

    def __init__(self, status_code: int, error_code: str, detail: str) -> None:
        super().__init__(status_code, error_code, detail)
        if status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            self.headers = {"Retry-After": "60"}


async def _signed_body(request: Request) -> bytes:
    """The body, once it is proven that the backend sent it. Until then nothing is parsed, and at most 64 KB are read."""
    if not settings.enable_agentic_advisory:
        raise AdvisoryError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Not Found")
    service = getattr(request.app.state, "advisory_service", None)
    if service is None or not service.config.ready:
        raise AdvisoryError(status.HTTP_503_SERVICE_UNAVAILABLE, "ADVISORY_NOT_CONFIGURED", "The advisory is not set up.")
    refused = AdvisoryError(status.HTTP_401_UNAUTHORIZED, "NOT_AUTHENTICATED", "The request is not signed correctly.")
    timestamp, nonce, signature = (request.headers.get(name) for name in _HEADERS)
    if headers_problem(timestamp, nonce, signature):
        raise refused
    body = b""
    async for part in request.stream():
        body += part
        if len(body) > MAX_BODY_BYTES:
            raise AdvisoryError(status.HTTP_413_CONTENT_TOO_LARGE, "REQUEST_TOO_LARGE", "The request is too large.")
    if not signature_matches(service.config.shared_key, timestamp, nonce, signature, body):
        raise refused
    if not service.first_use(nonce):  # only after the signature, so that a stranger cannot use up values
        raise AdvisoryError(status.HTTP_409_CONFLICT, "REQUEST_REPLAYED", "This signed request was already used. Sign a new one.")
    return body


class _SignedRoute(APIRoute):
    """Checks the signature before FastAPI parses the body. A dependency would run after that."""

    def get_route_handler(self) -> Callable[[Request], Any]:
        handle = super().get_route_handler()

        async def checked(request: Request) -> Any:
            body = await _signed_body(request)

            async def receive() -> dict:
                return {"type": "http.request", "body": body, "more_body": False}

            try:
                return await handle(Request(request.scope, receive))
            except (HTTPException, RequestValidationError):
                raise
            except Exception as exc:
                # The text of an error can hold values of the farm, so only its kind and place are logged.
                place = traceback.extract_tb(exc.__traceback__)[-1]
                logger.error("advisory_failed type=%s at=%s:%s", type(exc).__name__, place.name, place.lineno)
                raise AdvisoryError(status.HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Internal server error.") from None

        return checked


advisory_router = APIRouter(prefix="/v1/agricultural-advisories", tags=["agricultural-advisories"], route_class=_SignedRoute)


@advisory_router.post("", response_model=AdvisoryResponse, openapi_extra={"parameters": [
    {"name": name, "in": "header", "required": True, "schema": {"type": "string"}, "description": text} for name, text in _HEADERS.items()]})
async def create_advisory(body: AdvisoryRequest, request: Request) -> AdvisoryResponse:
    service = request.app.state.advisory_service
    if not owned_by_requester(body):
        # The same answer for every case, so that it does not tell whether a record exists.
        raise AdvisoryError(status.HTTP_403_FORBIDDEN, "ADVISORY_NOT_ALLOWED", "This prediction or farm does not belong to the signed-in farmer.")
    if not service.allow(body.requester.farmer_id):
        raise AdvisoryError(status.HTTP_429_TOO_MANY_REQUESTS, "RATE_LIMITED", "Too many requests. Try again in a minute.")
    knowledge = require_knowledge_base(request)
    result, repeated = await run_in_threadpool(service.advise_once, knowledge, body, await request.body())
    metrics.count("ai_advisories_total", crop=result.crop, status=result.status)
    # No farmer, no farm and no place in the log.
    log_event(logger, logging.INFO, "advisory_completed", advisory_id=result.advisory_id, prediction_id=result.prediction_id, crop=result.crop,
              model_version=result.model_version, status=result.status, reasons=result.reasons, tools=[f"{s.tool}:{s.status}" for s in result.tool_steps],
              planner=result.planner, repeated=repeated)
    return result
