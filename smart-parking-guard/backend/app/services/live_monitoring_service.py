"""End-to-end live frame processing for the Live Monitoring screen."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.ai.errors import ModelNotAvailableError
from app.ai.manager import vehicle_detector_manager
from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.evidence_service import EvidenceService
from app.services.ocr_app_service import OCRApplicationService
from app.services.parking_zone_service import ParkingZoneService
from app.services.unauthorized_pipeline_service import UnauthorizedPipelineService
from app.utils.geometry import pixel_bbox_to_normalized, polygon_to_normalized
from app.websocket.hub import (
    build_camera_status_event,
    build_vehicle_event,
    live_hub,
)

logger = get_logger(__name__)

LIVE_FRAME_RELATIVE = "live/latest_frame.jpg"


@dataclass(slots=True)
class LiveProcessResult:
    ok: bool
    message: str
    plate_number: str | None = None
    authorized: bool | None = None
    alert_created: bool = False
    vehicles_found: int = 0
    image_url: str | None = None


class LiveMonitoringService:
    """
    Camera → YOLO → zone → plate → OCR → authorization → evidence/alert → WebSocket.

    Used by the background live worker and `POST /api/live/process`.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.zones = ParkingZoneService(db)
        self.ocr = OCRApplicationService()
        self.pipeline = UnauthorizedPipelineService(db)
        self.evidence = EvidenceService()

    def process_latest_frame(self) -> LiveProcessResult:
        frame = self._latest_frame()
        if frame is None:
            self._broadcast_camera_status()
            return LiveProcessResult(ok=False, message="No camera frame available")

        return self.process_frame(frame)

    def process_frame(self, frame: np.ndarray) -> LiveProcessResult:
        settings = get_settings()
        h, w = frame.shape[:2]
        zones = self.zones.list_active()
        enforce_zones = bool(zones)

        vehicles = self._detect_vehicles(frame)
        zone_match = None
        primary_vehicle = None
        if vehicles:
            if enforce_zones:
                in_zone, _memberships = self.zones.filter_vehicles_in_zones(vehicles, zones)
                if in_zone:
                    primary_vehicle = in_zone[0]
                    zone_match = self.zones.find_zone_for_vehicle(primary_vehicle.center, zones)
            else:
                primary_vehicle = max(vehicles, key=lambda v: v.confidence)
                zone_match = zones[0] if zones else None

        zone_name = getattr(zone_match, "name", None) or "Reserved Parking"
        zone_id = getattr(zone_match, "id", None)
        zone_polygon = polygon_to_normalized(
            getattr(zone_match, "coordinates", None) if zone_match else None,
            frame_width=w,
            frame_height=h,
        )
        if not zone_polygon and zones:
            zone_polygon = polygon_to_normalized(
                zones[0].coordinates,
                frame_width=w,
                frame_height=h,
            )

        vehicle_bbox = primary_vehicle.bbox if primary_vehicle else None
        vehicle_confidence = float(primary_vehicle.confidence) if primary_vehicle else 0.0
        vehicle_type = primary_vehicle.class_name if primary_vehicle else None

        plate_bbox = None
        plate_number = None
        ocr_confidence = 0.0

        try:
            ocr_payload = self.ocr.read_frame(
                frame,
                use_vehicle_rois=True,
                zones=zones if enforce_zones else None,
                enforce_zones=enforce_zones,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Live OCR failed: %s", exc)
            ocr_payload = {"best": None, "readings": []}

        best = ocr_payload.get("best") if isinstance(ocr_payload, dict) else None
        if best and best.get("normalized_text"):
            plate_number = best["normalized_text"]
            ocr_confidence = float(best.get("ocr_confidence") or 0.0)
            if best.get("bbox"):
                b = best["bbox"]
                plate_bbox = (int(b["x1"]), int(b["y1"]), int(b["x2"]), int(b["y2"]))

        # If zone enforcement excluded everything, still publish camera heartbeat.
        if enforce_zones and zones and primary_vehicle is None and not plate_number:
            image_url = self._save_live_frame(frame)
            self._broadcast_camera_status()
            return LiveProcessResult(
                ok=True,
                message="No vehicle inside reserved zone",
                vehicles_found=len(vehicles),
                image_url=image_url,
            )

        image_url = self._save_live_frame(frame)
        bounding_box = {
            "vehicle": pixel_bbox_to_normalized(
                vehicle_bbox, frame_width=w, frame_height=h
            ),
            "plate": pixel_bbox_to_normalized(plate_bbox, frame_width=w, frame_height=h),
        }

        if not plate_number:
            # Still notify live UI with vehicle box if present.
            if primary_vehicle is not None:
                live_hub.broadcast_threadsafe(
                    build_vehicle_event(
                        "vehicle_detected",
                        plate_number="UNKNOWN",
                        confidence=vehicle_confidence,
                        vehicle_confidence=vehicle_confidence,
                        zone=zone_name,
                        vehicle_type=vehicle_type,
                        image_url=image_url,
                        bounding_box=bounding_box,
                        zone_polygon=zone_polygon,
                        frame_width=w,
                        frame_height=h,
                    )
                )
            self._broadcast_camera_status()
            return LiveProcessResult(
                ok=True,
                message="Vehicle seen but plate not readable",
                vehicles_found=len(vehicles),
                image_url=image_url,
            )

        # Full authorization + evidence + alert + WS path.
        result = self.pipeline.process_frame(
            frame,
            plate_number=plate_number,
            vehicle_confidence=vehicle_confidence,
            ocr_confidence=ocr_confidence,
            vehicle_bbox=vehicle_bbox,
            plate_bbox=plate_bbox,
            zone_id=zone_id,
            zone_name=zone_name,
            image_url=image_url,
            bounding_box=bounding_box,
            zone_polygon=zone_polygon,
            frame_width=w,
            frame_height=h,
            vehicle_type=vehicle_type,
        )
        self._broadcast_camera_status()
        return LiveProcessResult(
            ok=True,
            message=result.message,
            plate_number=result.plate_number,
            authorized=result.authorized,
            alert_created=result.alert_created,
            vehicles_found=len(vehicles),
            image_url=image_url,
        )

    def _detect_vehicles(self, frame: np.ndarray) -> list:
        try:
            detector = vehicle_detector_manager.get_ready_detector()
            return detector.detect(frame)
        except ModelNotAvailableError as exc:
            logger.warning("Live vehicle detector unavailable: %s", exc)
            return []
        except Exception:  # noqa: BLE001
            logger.exception("Live vehicle detection failed")
            return []

    def _save_live_frame(self, frame: np.ndarray) -> str:
        """Overwrite a stable live snapshot path for the mobile Image view."""
        path = self.evidence.storage_root / LIVE_FRAME_RELATIVE
        path.parent.mkdir(parents=True, exist_ok=True)
        ok = cv2.imwrite(str(path), frame)
        if not ok:
            logger.error("Failed to write live frame %s", path)
            return LIVE_FRAME_RELATIVE
        # Cache-buster so React Native Image reloads.
        stamp = int(datetime.now(timezone.utc).timestamp())
        return f"{LIVE_FRAME_RELATIVE}?t={stamp}"

    def _latest_frame(self) -> np.ndarray | None:
        camera = camera_manager.camera
        if camera is None or not camera.is_available():
            camera_manager.test_connection()
            camera = camera_manager.camera
        if camera is None or not camera.is_available():
            return None
        frame = camera.get_frame()
        if frame is None:
            frame = camera.get_latest_frame()
        return frame

    def _broadcast_camera_status(self) -> None:
        camera = camera_manager.camera
        status = "offline"
        camera_id = "primary-camera"
        if camera is not None:
            info = camera.get_status_info()
            status = str(info.get("status") or ("online" if camera.is_available() else "offline"))
            camera_id = str(info.get("id") or camera_id)
        live_hub.broadcast_threadsafe(
            build_camera_status_event(camera_id=camera_id, status=status)
        )
