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

from app.api.routes import router
from app.api.v2_routes import v2_router
from app.core.config import settings
from app.core.errors import error_code_for
from app.core.logging import configure_logging, request_id_var
from app.services.model_manager import ModelManager
from app.services.quality import load_quality_config
from app.services.reliability_manager import ReliabilityManager

configure_logging(settings.log_level)
logger = logging.getLogger("ai_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("service_starting device=%s v2_enabled=%s", settings.device, settings.enable_v2_reliability_pipeline)
    manager = ModelManager(settings.device, settings.models_dir, settings.model_registry_path)
    manager.load_all()
    app.state.model_manager = manager

    # Only used for V1 advisory warnings, so V1 keeps working without it.
    try:
        app.state.quality_config = load_quality_config(settings.reliability_artifacts_dir)
    except (OSError, ValueError):
        app.state.quality_config = None
        logger.warning("quality_config_unavailable v1_quality_warnings=disabled")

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
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        ms = (time.perf_counter() - t0) * 1000.0
        # Percent-encode: a decoded path can carry control characters into the log.
        logger.info("%s %s -> %d (%.2f ms)", request.method, quote(request.url.path), status_code, ms)
        request_id_var.reset(token)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
    code = error_code_for(exc, exc.status_code)
    if exc.status_code < 500:
        logger.info("request_rejected status=%d error_code=%s", exc.status_code, code)
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.detail, "error_code": code},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    # Keep FastAPI's "detail" list but never echo the submitted value back.
    detail = [{"type": e["type"], "loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
    logger.info("request_rejected status=422 error_code=INVALID_REQUEST")
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Invalid request. Send the image as multipart/form-data in the 'file' field.",
            "error_code": "INVALID_REQUEST",
            "detail": detail,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "-")
    logger.error("unhandled_error original_request_id=%s", request_id, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error.", "error_code": "INTERNAL_ERROR"},
        headers={"X-Request-ID": request_id},
    )


app.include_router(router)
app.include_router(v2_router)
