"""AI detection endpoints (vehicles, plates, OCR)."""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

import cv2
import numpy as np

from app.ai.manager import (
    license_plate_detector_manager,
    ocr_service_manager,
    vehicle_detector_manager,
)
from app.database.session import get_db
from app.schemas.detection_ai import (
    OCRReadResponse,
    OCRStatus,
    PlateDetectResponse,
    PlateDetectorStatus,
    VehicleDetectResponse,
    VehicleDetectorStatus,
)
from app.services.license_plate_detection_service import LicensePlateDetectionService
from app.services.ocr_app_service import OCRApplicationService
from app.services.parking_zone_service import ParkingZoneService
from app.services.vehicle_detection_service import VehicleDetectionService

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/vehicles/status", response_model=VehicleDetectorStatus)
def vehicle_detector_status() -> VehicleDetectorStatus:
    return VehicleDetectorStatus.model_validate(vehicle_detector_manager.status())


@router.post("/vehicles/detect", response_model=VehicleDetectResponse)
def detect_vehicles(
    include_annotated: bool = Query(default=True, alias="includeAnnotated"),
) -> VehicleDetectResponse:
    """
    Run YOLO vehicle detection on the latest camera frame.

    Uses real Ultralytics inference — never returns fabricated boxes.
    """
    service = VehicleDetectionService()
    result = service.detect_latest_frame(include_annotated=include_annotated)
    return VehicleDetectResponse.model_validate(result)


@router.get("/plates/status", response_model=PlateDetectorStatus)
def plate_detector_status() -> PlateDetectorStatus:
    return PlateDetectorStatus.model_validate(license_plate_detector_manager.status())


@router.post("/plates/detect", response_model=PlateDetectResponse)
def detect_plates(
    include_annotated: bool = Query(default=True, alias="includeAnnotated"),
    use_vehicle_rois: bool = Query(
        default=True,
        alias="useVehicleRois",
        description="If true, detect vehicles first and search plates inside vehicle boxes",
    ),
    enforce_zones: bool = Query(
        default=True,
        alias="enforceZones",
        description="If true, only process vehicles whose center is inside an active reserved zone",
    ),
    db: Session = Depends(get_db),
) -> PlateDetectResponse:
    """
    Run dedicated license-plate YOLO detection on the latest camera frame.

    When enforceZones=true and active parking zones exist, only vehicles inside
    those polygons are plate-processed.
    """
    zones = ParkingZoneService(db).list_active() if enforce_zones else []
    service = LicensePlateDetectionService()
    result = service.detect_latest_frame(
        use_vehicle_rois=use_vehicle_rois,
        include_annotated=include_annotated,
        zones=zones if enforce_zones else None,
        enforce_zones=enforce_zones,
    )
    return PlateDetectResponse.model_validate(result)


@router.get("/ocr/status", response_model=OCRStatus)
def ocr_status() -> OCRStatus:
    return OCRStatus.model_validate(ocr_service_manager.status())


@router.post("/ocr/read", response_model=OCRReadResponse)
def ocr_read_latest(
    use_vehicle_rois: bool = Query(default=True, alias="useVehicleRois"),
    enforce_zones: bool = Query(default=True, alias="enforceZones"),
    db: Session = Depends(get_db),
) -> OCRReadResponse:
    """
    Detect plates on the latest camera frame (when possible) and run EasyOCR.

    Respects reserved parking zones when enforceZones=true.
    """
    zones = ParkingZoneService(db).list_active() if enforce_zones else []
    service = OCRApplicationService()
    result = service.read_latest_frame(
        use_vehicle_rois=use_vehicle_rois,
        zones=zones if enforce_zones else None,
        enforce_zones=enforce_zones,
    )
    return OCRReadResponse.model_validate(result)


@router.post("/ocr/read-image", response_model=OCRReadResponse)
async def ocr_read_uploaded_image(file: UploadFile = File(...)) -> OCRReadResponse:
    """Run EasyOCR on an uploaded plate crop / image."""
    data = await file.read()
    array = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Could not decode uploaded image")

    service = OCRApplicationService()
    result = service.read_image(image)
    return OCRReadResponse.model_validate(result)
