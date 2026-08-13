"""AI package exports."""

from app.ai.errors import ModelNotAvailableError
from app.ai.license_plate_detector import LicensePlateDetector
from app.ai.manager import (
    license_plate_detector_manager,
    ocr_service_manager,
    vehicle_detector_manager,
)
from app.ai.ocr_service import OCRResult, OCRService
from app.ai.types import PlateDetection, VehicleDetection
from app.ai.vehicle_detector import VEHICLE_CLASS_NAMES, VehicleDetector

__all__ = [
    "LicensePlateDetector",
    "ModelNotAvailableError",
    "OCRResult",
    "OCRService",
    "PlateDetection",
    "VEHICLE_CLASS_NAMES",
    "VehicleDetection",
    "VehicleDetector",
    "license_plate_detector_manager",
    "ocr_service_manager",
    "vehicle_detector_manager",
]
