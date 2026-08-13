"""AI detector lifecycle helpers."""

from __future__ import annotations

from app.ai.errors import ModelNotAvailableError
from app.ai.license_plate_detector import LicensePlateDetector
from app.ai.ocr_service import OCRService
from app.ai.vehicle_detector import VehicleDetector
from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class VehicleDetectorManager:
    """Owns a process-wide VehicleDetector instance."""

    def __init__(self) -> None:
        self._detector: VehicleDetector | None = None
        self._error: str | None = None

    @property
    def detector(self) -> VehicleDetector | None:
        return self._detector

    @property
    def error(self) -> str | None:
        return self._error

    def start(self, settings: Settings | None = None) -> None:
        settings = settings or get_settings()
        detector = VehicleDetector(
            model_path=settings.yolo_model_path,
            confidence_threshold=settings.vehicle_confidence_threshold,
        )
        try:
            detector.load()
            self._detector = detector
            self._error = None
            logger.info("VehicleDetector ready")
        except ModelNotAvailableError as exc:
            self._detector = detector
            self._error = str(exc)
            logger.error("VehicleDetector not ready: %s", exc)

    def stop(self) -> None:
        self._detector = None
        self._error = None

    def get_ready_detector(self) -> VehicleDetector:
        if self._detector is None:
            self.start()
        if self._detector is None:
            raise ModelNotAvailableError(
                get_settings().yolo_model_path,
                self._error or "Vehicle detector unavailable",
            )
        if not self._detector.is_ready:
            self._detector.load()
        return self._detector

    def status(self) -> dict:
        ready = bool(self._detector and self._detector.is_ready)
        return {
            "ready": ready,
            "model_path": str(self._detector.model_path)
            if self._detector
            else get_settings().yolo_model_path,
            "confidence_threshold": (
                self._detector.confidence_threshold
                if self._detector
                else get_settings().vehicle_confidence_threshold
            ),
            "error": self._error or (self._detector.load_error if self._detector else None),
            "vehicle_classes": ["car", "motorcycle", "bus", "truck"],
        }


class LicensePlateDetectorManager:
    """Owns a process-wide LicensePlateDetector instance."""

    def __init__(self) -> None:
        self._detector: LicensePlateDetector | None = None
        self._error: str | None = None

    @property
    def detector(self) -> LicensePlateDetector | None:
        return self._detector

    @property
    def error(self) -> str | None:
        return self._error

    def start(self, settings: Settings | None = None) -> None:
        settings = settings or get_settings()
        detector = LicensePlateDetector(
            model_path=settings.license_plate_model_path,
            confidence_threshold=settings.license_plate_confidence_threshold,
        )
        try:
            detector.load()
            self._detector = detector
            self._error = None
            logger.info("LicensePlateDetector ready")
        except ModelNotAvailableError as exc:
            self._detector = detector
            self._error = str(exc)
            logger.error("LicensePlateDetector not ready: %s", exc)

    def stop(self) -> None:
        self._detector = None
        self._error = None

    def get_ready_detector(self) -> LicensePlateDetector:
        if self._detector is None:
            self.start()
        if self._detector is None:
            raise ModelNotAvailableError(
                get_settings().license_plate_model_path,
                self._error or "License plate detector unavailable",
            )
        if not self._detector.is_ready:
            # Surface the stored missing-model message instead of inventing results.
            if self._error:
                raise ModelNotAvailableError(
                    get_settings().license_plate_model_path,
                    self._error,
                )
            self._detector.load()
        return self._detector

    def status(self) -> dict:
        ready = bool(self._detector and self._detector.is_ready)
        return {
            "ready": ready,
            "model_path": str(self._detector.model_path)
            if self._detector
            else get_settings().license_plate_model_path,
            "confidence_threshold": (
                self._detector.confidence_threshold
                if self._detector
                else get_settings().license_plate_confidence_threshold
            ),
            "error": self._error or (self._detector.load_error if self._detector else None),
            "class_name": "license_plate",
        }


vehicle_detector_manager = VehicleDetectorManager()
license_plate_detector_manager = LicensePlateDetectorManager()


class OCRServiceManager:
    """Owns a process-wide OCRService instance."""

    def __init__(self) -> None:
        self._service: OCRService | None = None
        self._error: str | None = None

    @property
    def service(self) -> OCRService | None:
        return self._service

    @property
    def error(self) -> str | None:
        return self._error

    def start(self, settings: Settings | None = None) -> None:
        settings = settings or get_settings()
        # Lazy-load EasyOCR on first use — model download can take a while.
        self._service = OCRService(
            languages=["en"],
            confidence_threshold=settings.ocr_confidence_threshold,
            gpu=False,
        )
        self._error = None
        logger.info("OCRService registered (EasyOCR loads on first read)")

    def stop(self) -> None:
        self._service = None
        self._error = None

    def get_ready_service(self) -> OCRService:
        if self._service is None:
            self.start()
        if self._service is None:
            raise ModelNotAvailableError("easyocr", self._error or "OCR service unavailable")
        if not self._service.is_ready:
            if self._error:
                raise ModelNotAvailableError("easyocr", self._error)
            self._service.load()
        return self._service

    def status(self) -> dict:
        ready = bool(self._service and self._service.is_ready)
        return {
            "ready": ready,
            "engine": "easyocr",
            "languages": ["en"],
            "confidence_threshold": (
                self._service.confidence_threshold
                if self._service
                else get_settings().ocr_confidence_threshold
            ),
            "error": self._error or (self._service.load_error if self._service else None),
            "lazy": True,
        }


ocr_service_manager = OCRServiceManager()
