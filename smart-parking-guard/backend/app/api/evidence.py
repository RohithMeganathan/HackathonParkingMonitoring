"""Evidence capture and detection read APIs."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.camera.manager import camera_manager
from app.database.session import get_db
from app.schemas.detection import (
    DetectionResponse,
    EvidenceCaptureRequest,
    EvidenceCaptureResponse,
)
from app.services.detection_service import DetectionService

router = APIRouter(tags=["evidence"])


def _latest_frame():
    camera = camera_manager.camera
    if camera is None or not camera.is_available():
        camera_manager.test_connection()
        camera = camera_manager.camera
    if camera is None or not camera.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Camera unavailable — cannot capture evidence",
        )
    frame = camera.get_frame()
    if frame is None:
        frame = camera.get_latest_frame()
    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No camera frame available for evidence capture",
        )
    return frame


@router.post(
    "/evidence/capture",
    response_model=EvidenceCaptureResponse,
    status_code=status.HTTP_201_CREATED,
)
def capture_evidence(
    payload: EvidenceCaptureRequest,
    db: Session = Depends(get_db),
) -> EvidenceCaptureResponse:
    """
    Capture evidence from the latest camera frame and store a Detection row.

    Saves full frame + optional vehicle/plate crops into media_files (SQL BLOB).
    """
    frame = _latest_frame()
    service = DetectionService(db)
    detection, media_ids = service.save_unauthorized_detection(
        frame,
        plate_number=payload.plate_number,
        vehicle_confidence=payload.vehicle_confidence,
        ocr_confidence=payload.ocr_confidence,
        vehicle_bbox=payload.vehicle_bbox.as_tuple() if payload.vehicle_bbox else None,
        plate_bbox=payload.plate_bbox.as_tuple() if payload.plate_bbox else None,
        zone_id=payload.zone_id,
        status=payload.status,
    )
    return EvidenceCaptureResponse(
        detection=DetectionResponse.model_validate(detection),
        evidence_directory="media_files",
        frame_path=str(media_ids.frame_media_id),
        vehicle_image_path=str(media_ids.vehicle_media_id) if media_ids.vehicle_media_id else None,
        plate_image_path=str(media_ids.plate_media_id) if media_ids.plate_media_id else None,
    )


@router.get("/detections", response_model=list[DetectionResponse])
def list_detections(
    limit: int = 50,
    db: Session = Depends(get_db),
) -> list[DetectionResponse]:
    rows = DetectionService(db).list_recent(limit=min(max(limit, 1), 200))
    return [DetectionResponse.model_validate(row) for row in rows]


@router.get("/detections/{detection_id}", response_model=DetectionResponse)
def get_detection(
    detection_id: int,
    db: Session = Depends(get_db),
) -> DetectionResponse:
    row = DetectionService(db).get(detection_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detection not found")
    return DetectionResponse.model_validate(row)
