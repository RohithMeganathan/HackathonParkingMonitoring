"""Health check endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])
logger = get_logger(__name__)


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Return service and database health."""
    settings = get_settings()
    database_status = "ok"

    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Database health check failed")
        database_status = "error"

    overall = "ok" if database_status == "ok" else "degraded"

    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        environment=settings.app_env,
        version=__version__,
        database=database_status,
        timestamp=datetime.now(timezone.utc),
    )
