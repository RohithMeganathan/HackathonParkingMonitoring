"""End-to-end live frame processing for the Live Monitoring screen."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sqlalchemy.orm import Session

from app.ai.errors import ModelNotAvailableError
from app.ai.manager import vehicle_detector_manager
from app.camera.manager import camera_manager
from app.core.logging import get_logger
from app.core.runtime_settings import get_runtime_settings
from app.services.evidence_service import EvidenceService
from app.services.ocr_app_service import OCRApplicationService
from app.services.unauthorized_pipeline_service import UnauthorizedPipelineService
from app.utils.geometry import pixel_bbox_to_normalized
from app.utils.plate import (
    is_plausible_plate_number,
    normalize_plate_from_ocr,
    normalize_plate_number,
    pick_plate_consensus,
)
from app.websocket.hub import (
    build_camera_status_event,
    build_frame_update_event,
    build_vehicle_event,
    live_hub,
)

logger = get_logger(__name__)

CAMERA_LABEL = "Live Camera"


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
    Camera → YOLO → plate → OCR → authorization → evidence/alert → WebSocket.

    Used by the background live worker and `POST /api/live/process`.
    """

    _plate_buffer: list[str] = []
    _PLATE_BUFFER_SIZE = 4
    _PLATE_CONSENSUS = 2
    _ALERT_MIN_OCR_CONFIDENCE = 0.65

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ocr = OCRApplicationService()
        self.pipeline = UnauthorizedPipelineService(db)
        self.evidence = EvidenceService(db)

    def process_latest_frame(self) -> LiveProcessResult:
        frame = self._latest_frame()
        if frame is None:
            self._broadcast_camera_status()
            return LiveProcessResult(ok=False, message="No camera frame available")

        return self.process_frame(frame)

    def process_frame(self, frame: np.ndarray) -> LiveProcessResult:
        h, w = frame.shape[:2]
        image_url = self._save_live_frame(frame)
        vehicle_threshold = get_runtime_settings().get().vehicle_confidence_threshold

        vehicles = self._detect_vehicles(frame)
        vehicles = [v for v in vehicles if float(v.confidence) >= vehicle_threshold]

        if not vehicles:
            self._plate_buffer.clear()
            self._broadcast_frame_update(image_url, w, h, vehicle_detected=False)
            self._broadcast_camera_status()
            return LiveProcessResult(
                ok=True,
                message="No vehicle detected",
                vehicles_found=0,
                image_url=image_url,
            )

        primary_vehicle = max(vehicles, key=lambda v: v.confidence)
        vehicle_bbox = primary_vehicle.bbox
        vehicle_confidence = float(primary_vehicle.confidence)
        vehicle_type = primary_vehicle.class_name

        plate_bbox = None
        plate_number = None
        ocr_confidence = 0.0

        try:
            ocr_payload = self.ocr.read_frame(
                frame,
                use_vehicle_rois=True,
                enforce_zones=False,
                vehicles=[primary_vehicle],
                allow_full_frame_fallback=False,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Live OCR failed: %s", exc)
            ocr_payload = {"best": None, "readings": []}

        best = ocr_payload.get("best") if isinstance(ocr_payload, dict) else None
        if best and (best.get("normalized_text") or best.get("plate_text")):
            raw_text = str(best.get("plate_text") or best.get("normalized_text") or "")
            candidate = normalize_plate_from_ocr(raw_text)
            if is_plausible_plate_number(candidate):
                plate_number = self._confirm_plate_reading(
                    candidate, ocr_confidence=float(best.get("ocr_confidence") or 0.0)
                )
                if plate_number:
                    ocr_confidence = float(best.get("ocr_confidence") or 0.0)
                    if best.get("bbox"):
                        b = best["bbox"]
                        plate_bbox = (int(b["x1"]), int(b["y1"]), int(b["x2"]), int(b["y2"]))
                else:
                    logger.info(
                        "Plate read %s — waiting for %s matching frames",
                        candidate,
                        self._PLATE_CONSENSUS,
                    )
            else:
                logger.info(
                    "Ignoring implausible OCR plate text=%r confidence=%.2f",
                    candidate,
                    float(best.get("ocr_confidence") or 0.0),
                )
                self._plate_buffer.clear()

        bounding_box = {
            "vehicle": pixel_bbox_to_normalized(
                vehicle_bbox, frame_width=w, frame_height=h
            ),
            "plate": pixel_bbox_to_normalized(plate_bbox, frame_width=w, frame_height=h),
        }

        if not plate_number:
            self._broadcast_frame_update(image_url, w, h, vehicle_detected=True)
            live_hub.broadcast_threadsafe(
                build_vehicle_event(
                    "vehicle_detected",
                    plate_number="UNKNOWN",
                    confidence=vehicle_confidence,
                    vehicle_confidence=vehicle_confidence,
                    zone=CAMERA_LABEL,
                    vehicle_type=vehicle_type,
                    image_url=image_url,
                    bounding_box=bounding_box,
                    frame_width=w,
                    frame_height=h,
                    authorized=None,
                )
            )
            self._broadcast_camera_status()
            return LiveProcessResult(
                ok=True,
                message="Vehicle seen but plate not readable",
                vehicles_found=len(vehicles),
                image_url=image_url,
            )

        if ocr_confidence < self._ALERT_MIN_OCR_CONFIDENCE:
            logger.info(
                "Plate %s OCR %.1f%% below alert minimum %.0f%% — skipping alert",
                plate_number,
                ocr_confidence * 100,
                self._ALERT_MIN_OCR_CONFIDENCE * 100,
            )
            self._broadcast_frame_update(image_url, w, h, vehicle_detected=True)
            live_hub.broadcast_threadsafe(
                build_vehicle_event(
                    "vehicle_detected",
                    plate_number=plate_number,
                    confidence=ocr_confidence,
                    vehicle_confidence=vehicle_confidence,
                    zone=CAMERA_LABEL,
                    vehicle_type=vehicle_type,
                    image_url=image_url,
                    bounding_box=bounding_box,
                    frame_width=w,
                    frame_height=h,
                    authorized=None,
                )
            )
            self._broadcast_camera_status()
            return LiveProcessResult(
                ok=True,
                message="Plate read but OCR confidence too low for alert",
                plate_number=plate_number,
                vehicles_found=len(vehicles),
                image_url=image_url,
            )

        self._broadcast_frame_update(image_url, w, h, vehicle_detected=True)
        result = self.pipeline.process_frame(
            frame,
            plate_number=plate_number,
            vehicle_confidence=vehicle_confidence,
            ocr_confidence=ocr_confidence,
            vehicle_bbox=vehicle_bbox,
            plate_bbox=plate_bbox,
            zone_name=CAMERA_LABEL,
            image_url=image_url,
            bounding_box=bounding_box,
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

    def _confirm_plate_reading(self, candidate: str, *, ocr_confidence: float = 0.0) -> str | None:
        """Require stable reads across multiple frames before alerting."""
        self._plate_buffer.append(candidate)
        if len(self._plate_buffer) > self._PLATE_BUFFER_SIZE:
            self._plate_buffer.pop(0)

        consensus = pick_plate_consensus(self._plate_buffer, min_count=self._PLATE_CONSENSUS)
        if consensus:
            logger.info(
                "Plate confirmed plate=%s conf=%.2f",
                consensus,
                ocr_confidence,
            )
            self._plate_buffer.clear()
            return consensus

        if is_plausible_plate_number(candidate):
            logger.info(
                "Plate read %s — waiting for %s stable reads (buffer=%s)",
                candidate,
                self._PLATE_CONSENSUS,
                self._plate_buffer,
            )
        return None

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
        """Upload a stable live snapshot blob for the mobile Image view."""
        return self.evidence.save_live_frame(frame)

    def _broadcast_frame_update(
        self,
        image_url: str,
        frame_width: int,
        frame_height: int,
        *,
        vehicle_detected: bool,
    ) -> None:
        live_hub.broadcast_threadsafe(
            build_frame_update_event(
                image_url=image_url,
                frame_width=frame_width,
                frame_height=frame_height,
                vehicle_detected=vehicle_detected,
            )
        )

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
