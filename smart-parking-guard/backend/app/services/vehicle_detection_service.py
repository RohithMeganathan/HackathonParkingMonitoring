"""Service that runs vehicle detection on camera frames."""

from __future__ import annotations

import base64

import cv2
import numpy as np
from fastapi import HTTPException, status

from app.ai.errors import ModelNotAvailableError
from app.ai.manager import vehicle_detector_manager
from app.ai.types import VehicleDetection
from app.camera.manager import camera_manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class VehicleDetectionService:
    """Application service for on-demand vehicle detection."""

    def detect_latest_frame(self, *, include_annotated: bool = True) -> dict:
        camera = camera_manager.camera
        if camera is None or not camera.is_available():
            # Attempt a reconnect/test path before failing.
            camera_manager.test_connection()
            camera = camera_manager.camera

        if camera is None or not camera.is_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Camera unavailable — cannot run vehicle detection",
            )

        frame = camera.get_frame()
        if frame is None:
            frame = camera.get_latest_frame()
        if frame is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No camera frame available for detection",
            )

        return self.detect_frame(frame, include_annotated=include_annotated)

    def detect_frame(self, frame: np.ndarray, *, include_annotated: bool = True) -> dict:
        try:
            detector = vehicle_detector_manager.get_ready_detector()
            detections = detector.detect(frame)
        except ModelNotAvailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        payload: dict = {
            "count": len(detections),
            "detections": [self._to_api(d) for d in detections],
            "frame_width": int(frame.shape[1]),
            "frame_height": int(frame.shape[0]),
            "model_ready": True,
        }

        if include_annotated:
            annotated = self._annotate(frame, detections)
            ok, encoded = cv2.imencode(".jpg", annotated)
            if ok:
                payload["annotated_image_base64"] = base64.b64encode(encoded.tobytes()).decode(
                    "ascii"
                )

        return payload

    @staticmethod
    def _to_api(detection: VehicleDetection) -> dict:
        x1, y1, x2, y2 = detection.bbox
        cx, cy = detection.center
        return {
            "class_name": detection.class_name,
            "confidence": detection.confidence,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "center": {"x": cx, "y": cy},
        }

    @staticmethod
    def _annotate(frame: np.ndarray, detections: list[VehicleDetection]) -> np.ndarray:
        annotated = frame.copy()
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 255), 2)
            label = f"{det.class_name} {det.confidence:.2f}"
            cv2.putText(
                annotated,
                label,
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 200, 255),
                2,
            )
        return annotated
