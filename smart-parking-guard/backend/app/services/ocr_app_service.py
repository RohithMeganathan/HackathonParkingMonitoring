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
from app.ai.types import PlateDetection, VehicleDetection
from app.camera.manager import camera_manager
from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.models.parking_zone import ParkingZone
from app.services.parking_zone_service import ParkingZoneService

logger = get_logger(__name__)

HEURISTIC_PLATE_CLASS = "heuristic_plate"


class OCRApplicationService:
    """Run EasyOCR on plate crops from the latest camera frame."""

    def read_latest_frame(
        self,
        *,
        use_vehicle_rois: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = False,
        vehicles: list[VehicleDetection] | None = None,
        allow_full_frame_fallback: bool = True,
    ) -> dict:
        frame = self._latest_frame()
        return self.read_frame(
            frame,
            use_vehicle_rois=use_vehicle_rois,
            zones=zones,
            enforce_zones=enforce_zones,
            vehicles=vehicles,
            allow_full_frame_fallback=allow_full_frame_fallback,
        )

    def read_frame(
        self,
        frame: np.ndarray,
        *,
        use_vehicle_rois: bool = True,
        zones: list[ParkingZone] | None = None,
        enforce_zones: bool = False,
        vehicles: list[VehicleDetection] | None = None,
        allow_full_frame_fallback: bool = True,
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
            vehicles=vehicles,
        )
        runtime = get_runtime_settings().get()
        ocr_threshold = runtime.ocr_confidence_threshold
        plate_threshold = runtime.license_plate_confidence_threshold
        readings: list[dict] = []

        if not plates:
            if allow_full_frame_fallback:
                if enforce_zones and zones:
                    logger.info("No in-zone plates found — skipping full-frame OCR fallback")
                else:
                    result = ocr.read_plate(frame)
                    readings.append(self._reading_payload(result, plate=None, crop_b64=None))
            elif use_vehicle_rois and vehicles:
                logger.info(
                    "Plate YOLO found nothing — trying OCR on lower vehicle band (%s vehicle(s))",
                    len(vehicles),
                )
                plates = self._heuristic_plate_regions(frame, vehicles)

        if plates:
            h, w = frame.shape[:2]
            for plate in plates:
                is_heuristic = plate.class_name == HEURISTIC_PLATE_CLASS
                if not is_heuristic and plate.confidence < plate_threshold:
                    continue
                x1, y1, x2, y2 = plate.bbox
                pad_x = max(6, int((x2 - x1) * 0.12))
                pad_y = max(4, int((y2 - y1) * 0.20))
                x1, y1 = max(0, x1 - pad_x), max(0, y1 - pad_y)
                x2, y2 = min(w, x2 + pad_x), min(h, y2 + pad_y)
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
            if item["normalized_text"] and item["ocr_confidence"] >= ocr_threshold
        ]
        best = max(accepted, key=lambda item: item["ocr_confidence"]) if accepted else None

        return {
            "count": len(readings),
            "readings": readings,
            "best": best,
            "ocr_threshold": ocr_threshold,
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
        threshold = get_runtime_settings().get().ocr_confidence_threshold
        best = reading if reading["normalized_text"] and reading["ocr_confidence"] >= threshold else None
        return {
            "count": 1,
            "readings": [reading],
            "best": best,
            "ocr_threshold": threshold,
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
        vehicles: list[VehicleDetection] | None = None,
    ) -> list[PlateDetection]:
        try:
            plate_detector = license_plate_detector_manager.get_ready_detector()
        except ModelNotAvailableError:
            logger.warning("Plate detector unavailable — skipping plate detection")
            return []

        if not use_vehicle_rois:
            return plate_detector.detect(frame)

        all_vehicles: list[VehicleDetection]
        eligible: list[VehicleDetection]

        if vehicles is not None:
            all_vehicles = vehicles
            eligible = vehicles
        else:
            try:
                all_vehicles = vehicle_detector_manager.get_ready_detector().detect(frame)
            except ModelNotAvailableError:
                all_vehicles = []

            if enforce_zones and zones is not None:
                eligible, _ = ParkingZoneService().filter_vehicles_in_zones(all_vehicles, zones)
            else:
                eligible = all_vehicles

        if eligible:
            plates: list[PlateDetection] = []
            for vehicle in eligible:
                plates.extend(plate_detector.detect_in_roi(frame, vehicle.bbox, padding=0.18))
            return plates

        if not all_vehicles and (not enforce_zones or not zones):
            return plate_detector.detect(frame)

        return []

    @staticmethod
    def _heuristic_plate_regions(
        frame: np.ndarray,
        vehicles: list[VehicleDetection],
    ) -> list[PlateDetection]:
        """
        When plate YOLO misses, OCR the lower band of each vehicle box.

        Plates on cars/bikes are usually in the bottom third of the vehicle ROI.
        """
        h, w = frame.shape[:2]
        regions: list[PlateDetection] = []
        for vehicle in vehicles:
            x1, y1, x2, y2 = vehicle.bbox
            bw, bh = max(1, x2 - x1), max(1, y2 - y1)
            band_top = 0.50 if vehicle.class_name == "motorcycle" else 0.55
            py1 = y1 + int(bh * band_top)
            py2 = y2
            px1 = max(0, x1 + int(bw * 0.08))
            px2 = min(w, x2 - int(bw * 0.08))
            if py2 - py1 < 12 or px2 - px1 < 24:
                continue
            regions.append(
                PlateDetection(
                    confidence=0.0,
                    bbox=(px1, py1, px2, py2),
                    class_name=HEURISTIC_PLATE_CLASS,
                )
            )
        return regions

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
