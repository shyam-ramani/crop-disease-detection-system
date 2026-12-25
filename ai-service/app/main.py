"""FastAPI application entrypoint for Smart Crop Health AI Service."""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.api.v2_routes import v2_router
from app.core.config import settings
from app.services.model_manager import ModelManager
from app.services.reliability_manager import ReliabilityManager

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ai_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager = ModelManager(device_pref=settings.device, model_version=settings.model_version)
    manager.load_all()
    app.state.model_manager = manager

    rel_manager = None
    if settings.enable_v2_reliability_pipeline:
        rel_manager = ReliabilityManager(
            artifacts_dir=settings.reliability_artifacts_dir,
            gate_config_relpath=settings.reliability_gate_config_relpath,
            device_pref=settings.device,
        )
        rel_manager.load_all()
    app.state.reliability_manager = rel_manager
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


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    logger.info("%s %s -> %d (%.2f ms)", request.method, request.url.path, response.status_code, ms)
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.error("Unhandled error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error."},
    )


app.include_router(router)
app.include_router(v2_router)
