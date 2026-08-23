"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.evidence_media import router as evidence_media_router
from app.api.health import router as health_router
from app.api.router import api_router
from app.ai.manager import (
    license_plate_detector_manager,
    ocr_service_manager,
    vehicle_detector_manager,
)
from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.database.session import init_db

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize resources on startup; clean up on shutdown."""
    current_settings = get_settings()
    logger.info(
        "Starting %s (env=%s, version=%s)",
        current_settings.app_name,
        current_settings.app_env,
        __version__,
    )
    try:
        init_db()
    except Exception:
        logger.exception("Database initialization failed")
        raise

    # Camera / model failures must not prevent the API from serving requests.
    from app.core.runtime_settings import get_runtime_settings

    get_runtime_settings().reset_from_env()
    camera_manager.start(current_settings)
    vehicle_detector_manager.start(current_settings)
    license_plate_detector_manager.start(current_settings)
    ocr_service_manager.start(current_settings)
    get_runtime_settings().apply_to_detectors()

    from app.services.live_monitor_worker import live_monitor_worker

    if current_settings.live_monitoring_enabled:
        live_monitor_worker.start()

    yield

    await live_monitor_worker.stop()
    ocr_service_manager.stop()
    license_plate_detector_manager.stop()
    vehicle_detector_manager.stop()
    camera_manager.stop()
    logger.info("Shutting down %s", current_settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root health for probes; versioned API under configured prefix.
app.include_router(health_router)
app.include_router(api_router, prefix=settings.api_prefix)
app.include_router(evidence_media_router, prefix=settings.api_prefix)

# WebSocket live feed (mobile expects /ws/live, not under /api).
from app.websocket.live import router as ws_router  # noqa: E402

app.include_router(ws_router)


@app.get("/")
def root() -> dict[str, str]:
    """Simple root marker."""
    return {
        "name": settings.app_name,
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
        "api": settings.api_prefix,
        "ws": "/ws/live",
    }
