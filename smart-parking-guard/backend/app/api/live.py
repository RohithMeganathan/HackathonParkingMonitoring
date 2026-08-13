"""Live monitoring status and on-demand process endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.live import LiveProcessResponse, LiveStatusResponse
from app.services.live_monitor_worker import live_monitor_worker
from app.services.live_monitoring_service import LiveMonitoringService

router = APIRouter(prefix="/live", tags=["live"])


@router.get("/status", response_model=LiveStatusResponse)
def live_status() -> LiveStatusResponse:
    return LiveStatusResponse.model_validate(live_monitor_worker.status())


@router.post("/process", response_model=LiveProcessResponse)
def process_live_frame(db: Session = Depends(get_db)) -> LiveProcessResponse:
    """
    Run one live-monitoring cycle immediately (demo / debugging).

    Uses real YOLO + plate + OCR inference — never fabricates detections.
    """
    result = LiveMonitoringService(db).process_latest_frame()
    return LiveProcessResponse(
        ok=result.ok,
        message=result.message,
        plate_number=result.plate_number,
        authorized=result.authorized,
        alert_created=result.alert_created,
        vehicles_found=result.vehicles_found,
        image_url=result.image_url,
    )
