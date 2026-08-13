"""Application service for plate OCR (optionally after plate detection)."""

from __future__ import annotations

import base64

import cv2
import numpy as np
from fastapi import HTTPException, status

from app.ai.errors import ModelNotAvailableError
from app.ai.manager import (
    license_plate_detector_manager,
    ocr_service_manager,
    vehicle_detector_manager,
)
from app.ai.ocr_service import OCRResult
from app.ai.types import PlateDetection
from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.models.parking_zone import ParkingZone
from app.services.parking_zone_service import ParkingZoneService

logger = get_logger(__name__)


class OCRApplicationService:
    """Run EasyOCR on plate crops from the latest camera frame."""

    def read_latest_frame(
        self,
        *,
        use_vehicle_rois: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = True,
    ) -> dict:
        frame = self._latest_frame()
        return self.read_frame(
            frame,
            use_vehicle_rois=use_vehicle_rois,
            zones=zones,
            enforce_zones=enforce_zones,
        )

    def read_frame(
        self,
        frame: np.ndarray,
        *,
        use_vehicle_rois: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = True,
    ) -> dict:
        try:
            ocr = ocr_service_manager.get_ready_service()
        except ModelNotAvailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        plates = self._find_plates(
            frame,
            use_vehicle_rois=use_vehicle_rois,
            zones=zones,
            enforce_zones=enforce_zones,
        )
        threshold = get_runtime_settings().get().ocr_confidence_threshold
        readings: list[dict] = []

        if not plates:
            # Fallback full-frame OCR only when zones are not blocking the path.
            if enforce_zones and zones:
                logger.info("No in-zone plates found — skipping full-frame OCR fallback")
            else:
                result = ocr.read_plate(frame)
                readings.append(self._reading_payload(result, plate=None, crop_b64=None))
        else:
            h, w = frame.shape[:2]
            for plate in plates:
                x1, y1, x2, y2 = plate.bbox
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                crop = frame[y1:y2, x1:x2]
                if crop.size == 0:
                    continue
                result = ocr.read_plate(crop)
                crop_b64 = None
                ok, encoded = cv2.imencode(".jpg", crop)
                if ok:
                    crop_b64 = base64.b64encode(encoded.tobytes()).decode("ascii")
                readings.append(self._reading_payload(result, plate=plate, crop_b64=crop_b64))

        accepted = [
            item
            for item in readings
            if item["normalized_text"] and item["ocr_confidence"] >= threshold
        ]
        best = None
        pool = accepted or [r for r in readings if r["normalized_text"]] or readings
        if pool:
            best = max(pool, key=lambda item: item["ocr_confidence"])

        return {
            "count": len(readings),
            "readings": readings,
            "best": best,
            "ocr_threshold": threshold,
            "frame_width": int(frame.shape[1]),
            "frame_height": int(frame.shape[0]),
            "model_ready": True,
        }

    def read_image(self, image: np.ndarray) -> dict:
        """OCR a single plate crop image (no plate detector)."""
        try:
            ocr = ocr_service_manager.get_ready_service()
        except ModelNotAvailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        result = ocr.read_plate(image)
        reading = self._reading_payload(result, plate=None, crop_b64=None)
        return {
            "count": 1,
            "readings": [reading],
            "best": reading if reading["normalized_text"] else None,
            "ocr_threshold": get_runtime_settings().get().ocr_confidence_threshold,
            "frame_width": int(image.shape[1]),
            "frame_height": int(image.shape[0]),
            "model_ready": True,
        }

    def _find_plates(
        self,
        frame: np.ndarray,
        *,
        use_vehicle_rois: bool,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = True,
    ) -> list[PlateDetection]:
        try:
            plate_detector = license_plate_detector_manager.get_ready_detector()
        except ModelNotAvailableError:
            logger.warning("Plate detector unavailable — OCR will use full frame")
            return []

        if use_vehicle_rois:
            try:
                vehicles = vehicle_detector_manager.get_ready_detector().detect(frame)
            except ModelNotAvailableError:
                vehicles = []
            if vehicles:
                if enforce_zones and zones is not None:
                    vehicles, _ = ParkingZoneService().filter_vehicles_in_zones(vehicles, zones)
                plates: list[PlateDetection] = []
                for vehicle in vehicles:
                    plates.extend(plate_detector.detect_in_roi(frame, vehicle.bbox))
                return plates
        return plate_detector.detect(frame)

    def _latest_frame(self) -> np.ndarray:
        camera = camera_manager.camera
        if camera is None or not camera.is_available():
            camera_manager.test_connection()
            camera = camera_manager.camera
        if camera is None or not camera.is_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Camera unavailable — cannot run OCR",
            )
        frame = camera.get_frame()
        if frame is None:
            frame = camera.get_latest_frame()
        if frame is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No camera frame available for OCR",
            )
        return frame

    @staticmethod
    def _reading_payload(
        result: OCRResult,
        *,
        plate: PlateDetection | None,
        crop_b64: str | None,
    ) -> dict:
        payload = {
            "plate_text": result.plate_text,
            "normalized_text": result.normalized_text,
            "ocr_confidence": result.confidence,
            "raw_text": result.raw_text,
            "plate_confidence": plate.confidence if plate else None,
            "bbox": None,
            "plate_image_base64": crop_b64,
        }
        if plate is not None:
            x1, y1, x2, y2 = plate.bbox
            payload["bbox"] = {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
        return payload
