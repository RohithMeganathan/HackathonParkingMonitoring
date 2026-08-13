"""API router aggregation."""

from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.alerts import router as alerts_router
from app.api.auth import router as auth_router
from app.api.authorization import router as authorization_router
from app.api.camera import router as camera_router
from app.api.dashboard import router as dashboard_router
from app.api.evidence import router as evidence_router
from app.api.health import router as health_router
from app.api.live import router as live_router
from app.api.parking_zones import router as parking_zones_router
from app.api.settings import router as settings_router
from app.api.vehicles import router as vehicles_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(settings_router)
api_router.include_router(live_router)
api_router.include_router(vehicles_router)
api_router.include_router(authorization_router)
api_router.include_router(camera_router)
api_router.include_router(parking_zones_router)
api_router.include_router(evidence_router)
api_router.include_router(alerts_router)
api_router.include_router(ai_router)
