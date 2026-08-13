"""Alert list / acknowledge / resolve / unauthorized process APIs."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.camera.manager import camera_manager
from app.database.session import get_db
from app.schemas.alert import (
    AlertAcknowledgeRequest,
    AlertResolveRequest,
    AlertResponse,
    ProcessUnauthorizedRequest,
    ProcessUnauthorizedResponse,
)
from app.services.alert_service import AlertService
from app.services.unauthorized_pipeline_service import UnauthorizedPipelineService
from app.utils.media import evidence_media_url

router = APIRouter(tags=["alerts"])


def _alert_response(service: AlertService, alert, request: Request) -> AlertResponse:
    payload = service.to_api_dict(alert)
    payload["image_url"] = evidence_media_url(request, payload.get("image_path"))
    payload["plate_image_url"] = evidence_media_url(request, payload.get("plate_image_url"))
    return AlertResponse.model_validate(payload)


def _latest_frame():
    camera = camera_manager.camera
    if camera is None or not camera.is_available():
        camera_manager.test_connection()
        camera = camera_manager.camera
    if camera is None or not camera.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Camera unavailable",
        )
    frame = camera.get_frame()
    if frame is None:
        frame = camera.get_latest_frame()
    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No camera frame available",
        )
    return frame


def _bbox_tuple(value: dict | None) -> tuple[int, int, int, int] | None:
    if not value:
        return None
    try:
        return (int(value["x1"]), int(value["y1"]), int(value["x2"]), int(value["y2"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid bbox: {exc}") from exc


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    request: Request,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AlertResponse]:
    service = AlertService(db)
    rows = service.list_alerts(status=status_filter, limit=limit)
    return [_alert_response(service, row, request) for row in rows]


@router.get("/alerts/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, request: Request, db: Session = Depends(get_db)) -> AlertResponse:
    service = AlertService(db)
    alert = service.get(alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return _alert_response(service, alert, request)


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert(
    alert_id: int,
    request: Request,
    payload: AlertAcknowledgeRequest | None = None,
    db: Session = Depends(get_db),
) -> AlertResponse:
    service = AlertService(db)
    try:
        alert = service.acknowledge(
            alert_id,
            acknowledged_by=(payload.acknowledged_by if payload else "security"),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _alert_response(service, alert, request)


@router.post("/alerts/{alert_id}/resolve", response_model=AlertResponse)
def resolve_alert(
    alert_id: int,
    request: Request,
    payload: AlertResolveRequest | None = None,
    db: Session = Depends(get_db),
) -> AlertResponse:
    service = AlertService(db)
    try:
        alert = service.resolve(
            alert_id,
            resolved_by=(payload.resolved_by if payload else None),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _alert_response(service, alert, request)


@router.post(
    "/alerts/process-unauthorized",
    response_model=ProcessUnauthorizedResponse,
    status_code=status.HTTP_201_CREATED,
)
def process_unauthorized(
    payload: ProcessUnauthorizedRequest,
    db: Session = Depends(get_db),
) -> ProcessUnauthorizedResponse:
    """
    Run authorization + evidence + detection + cooldown-aware alert creation
    against the latest camera frame.
    """
    frame = _latest_frame()
    result = UnauthorizedPipelineService(db).process_frame(
        frame,
        plate_number=payload.plate_number,
        vehicle_confidence=payload.vehicle_confidence,
        ocr_confidence=payload.ocr_confidence,
        vehicle_bbox=_bbox_tuple(payload.vehicle_bbox),
        plate_bbox=_bbox_tuple(payload.plate_bbox),
        zone_id=payload.zone_id,
        force_alert=payload.force_alert,
    )
    return ProcessUnauthorizedResponse(
        plate_number=result.plate_number,
        authorized=result.authorized,
        alert_created=result.alert_created,
        cooldown_remaining_seconds=result.cooldown_remaining_seconds,
        message=result.message,
        detection_id=result.detection.id if result.detection else None,
        alert_id=result.alert.id if result.alert else None,
        image_path=result.evidence.relative_frame_path if result.evidence else None,
    )
