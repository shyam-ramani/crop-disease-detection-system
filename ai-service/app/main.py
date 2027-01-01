"""FastAPI application entrypoint for Smart Crop Health AI Service."""

import logging
import re
import time
import uuid
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.advisory_routes import advisory_router
from app.api.analysis_routes import analysis_router
from app.api.disease_risk_routes import disease_risk_router
from app.api.environment_routes import environment_router
from app.api.knowledge_routes import knowledge_router
from app.api.recommendation_routes import recommendation_router
from app.api.routes import router
from app.api.tomato_routes import tomato_router
from app.api.v2_routes import v2_router
from app.core.config import settings
from app.core.errors import error_code_for
from app.core.logging import configure_logging, log_event, request_id_var
from app.core.metrics import metrics
from app.services import crop_identity_shadow
from app.services.agentic_advisory.configuration import AdvisoryConfig
from app.services.agentic_advisory.orchestrator import AdvisoryService
from app.services.image_analysis.models import AnalysisModels
from app.services.knowledge import KnowledgeBase
from app.services.model_manager import ModelManager
from app.services.quality import load_quality_config
from app.services.reliability_manager import ReliabilityManager
from app.services.tomato_service import TomatoPredictor

configure_logging(settings.log_level, settings.log_format)
logger = logging.getLogger("ai_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("service_starting device=%s v2_enabled=%s", settings.device, settings.enable_v2_reliability_pipeline)
    manager = ModelManager(settings.device, settings.models_dir, settings.model_registry_path)
    manager.load_all()
    app.state.model_manager = manager

    # Isolated experimental Tomato model (never blocks or alters Cotton/Groundnut readiness).
    tomato_predictor = TomatoPredictor(device_pref=settings.device)
    tomato_predictor.load()
    app.state.tomato_predictor = tomato_predictor

    # Only used for V1 advisory warnings, so V1 keeps working without it.
    try:
        app.state.quality_config = load_quality_config(settings.reliability_artifacts_dir)
    except (OSError, ValueError):
        app.state.quality_config = None
        logger.warning("quality_config_unavailable v1_quality_warnings=disabled")

    # Information only, so predictions keep working without it.
    try:
        app.state.knowledge_base = KnowledgeBase(settings.knowledge_base_dir)
    except (OSError, ValueError, KeyError, TypeError):
        app.state.knowledge_base = None
        logger.warning("knowledge_base_unavailable knowledge_endpoints=disabled")

    if settings.enable_advanced_analysis:
        app.state.analysis_models = AnalysisModels(
            settings.models_dir, settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, manager.device, manager.registry)

    if settings.enable_agentic_advisory:
        try:
            app.state.advisory_service = AdvisoryService.from_config(AdvisoryConfig.from_env())
        except ValueError:  # a wrong setting switches off the advisory, never the predictions
            app.state.advisory_service = None
            logger.warning("advisory_unavailable reason=invalid_setting")

    if settings.enable_crop_identity_shadow:
        app.state.crop_identity_shadow = crop_identity_shadow.start(
            settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath)

    rel_manager = None
    if settings.enable_v2_reliability_pipeline:
        rel_manager = ReliabilityManager(
            artifacts_dir=settings.reliability_artifacts_dir,
            gate_config_relpath=settings.reliability_gate_config_relpath,
            device_pref=settings.device,
        )
        rel_manager.load_all()
    app.state.reliability_manager = rel_manager
    logger.info(
        "service_started v1_crops=%s v2_ready=%s",
        ",".join(manager.available_crops()) or "none", bool(rel_manager and rel_manager.ready),
    )
    try:
        yield
    finally:
        if getattr(app.state, "reliability_manager", None) is not None:
            app.state.reliability_manager.unload()
            app.state.reliability_manager = None
        if getattr(app.state, "crop_identity_shadow", None) is not None:
            app.state.crop_identity_shadow.close()
            app.state.crop_identity_shadow = None


app = FastAPI(
    title=settings.app_name,
    version=settings.model_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


_REQUEST_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
# Room for the multipart headers around the file itself.
_MULTIPART_OVERHEAD_BYTES = 1024 * 1024


def _route_template(request: Request) -> str:
    """The route pattern, never the raw path, so metric labels stay few and hold no user input."""
    return getattr(request.scope.get("route"), "path", None) or "unmatched"


def _declared_too_large(request: Request) -> bool:
    length = request.headers.get("content-length", "")
    return length.isascii() and length.isdigit() and int(length) > settings.max_upload_bytes + _MULTIPART_OVERHEAD_BYTES


def _error_response(status_code: int, code: str, message: str, **extra) -> JSONResponse:
    metrics.count("ai_errors_total", error_code=code)
    return JSONResponse(
        status_code=status_code, content={"success": False, "error": message, "error_code": code, **extra})


@app.middleware("http")
async def log_requests(request: Request, call_next):
    # Only accept a caller's id if it is safe to write into a log line.
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if _REQUEST_ID_RE.fullmatch(incoming) else uuid.uuid4().hex
    request.state.request_id = request_id
    token = request_id_var.set(request_id)
    t0 = time.perf_counter()
    status_code = 500
    try:
        if _declared_too_large(request):
            # Refuse before the body is read: the form parser would first write all of it to disk.
            log_event(logger, logging.INFO, "request_rejected", status=413, error_code="FILE_TOO_LARGE")
            response = _error_response(413, "FILE_TOO_LARGE", "Request body is too large.")
        else:
            response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        ms = (time.perf_counter() - t0) * 1000.0
        route = _route_template(request)
        metrics.count("ai_requests_total", route=route, status=status_code)
        metrics.observe("ai_request_seconds", ms / 1000.0, route=route)
        # Percent-encode: a decoded path can carry control characters into the log.
        logger.info("%s %s -> %d (%.2f ms)", request.method, quote(request.url.path), status_code, ms)
        request_id_var.reset(token)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
    code = error_code_for(exc, exc.status_code)
    failed = exc.status_code >= 500
    log_event(logger, logging.WARNING if failed else logging.INFO, "request_failed" if failed else "request_rejected",
              status=exc.status_code, error_code=code)
    response = _error_response(exc.status_code, code, exc.detail)
    response.headers.update(getattr(exc, "headers", None) or {})
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Keep FastAPI's "detail" list but never echo the submitted value back.
    detail = [{"type": e["type"], "loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
    log_event(logger, logging.INFO, "request_rejected", status=422, error_code="INVALID_REQUEST")
    message = "Invalid request. Send the image as multipart/form-data in the 'file' field."
    if request.url.path.startswith(knowledge_router.prefix):  # these requests carry no image
        message = "Invalid request. Check the section name and the confidence value."
    elif request.url.path.startswith(recommendation_router.prefix):
        message = "Invalid request. Send the values of the prediction as JSON. See 'detail' for the field."
    elif request.url.path.startswith(disease_risk_router.prefix):
        message = "Invalid request. Send the sensor message in 'environmental_message' as JSON. See 'detail' for the field."
    elif request.url.path.startswith(environment_router.prefix):
        message = "Invalid request. Send the sensor message as JSON. See 'detail' for the field."
    elif request.url.path.startswith(advisory_router.prefix):
        message = "Invalid request. See 'detail' for the field."
    return _error_response(422, "INVALID_REQUEST", message, detail=detail)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "-")
    logger.error("unhandled_error original_request_id=%s", request_id, exc_info=exc)
    response = _error_response(500, "INTERNAL_ERROR", "Internal server error.")
    response.headers["X-Request-ID"] = request_id
    return response


# Register isolated experimental Tomato route BEFORE router's /predict/{crop} catch-all.
app.include_router(tomato_router)
app.include_router(router)
app.include_router(v2_router)
app.include_router(knowledge_router)
app.include_router(recommendation_router)
app.include_router(environment_router)
app.include_router(disease_risk_router)
# Not part of the agreed contract with the backend, so not in its schema: docs/advanced-ai/contracts has its own.
app.include_router(analysis_router, include_in_schema=False)
# Research only and called by the backend alone: docs/agentic-advisory/contracts.
app.include_router(advisory_router, include_in_schema=False)
