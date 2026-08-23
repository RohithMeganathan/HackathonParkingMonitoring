"""Dedicated YOLO license-plate detector (separate from vehicle YOLO)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.ai.errors import ModelNotAvailableError
from app.ai.types import PlateDetection
from app.core.logging import get_logger
from app.utils.paths import resolve_project_path

logger = get_logger(__name__)

# Low conf for YOLO inference — plates on phone webcams are often small/low score.
PLATE_YOLO_INFERENCE_CONF = 0.15
PLATE_MIN_SIDE_PX = 400


class LicensePlateDetector:
    """
    Detect license plates using a pretrained YOLO plate model.

    Never invents detections. If LICENSE_PLATE_MODEL_PATH is missing, raises
    ModelNotAvailableError with placement instructions.
    """

    def __init__(
        self,
        model_path: str,
        *,
        confidence_threshold: float = 0.25,
        device: str | None = None,
    ) -> None:
        self.model_path = resolve_project_path(model_path)
        self.confidence_threshold = confidence_threshold
        self.device = device
        self._model = None
        self._load_error: str | None = None

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def load(self) -> None:
        """Load the license-plate YOLO weights."""
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            self._load_error = "ultralytics is not installed"
            raise ModelNotAvailableError(
                str(self.model_path),
                "ultralytics is not installed. Run: pip install ultralytics",
            ) from exc

        path = self.model_path
        if not path.exists():
            self._load_error = f"Model file not found: {path}"
            raise ModelNotAvailableError(str(path), self._missing_model_message(path))

        try:
            self._model = YOLO(str(path))
            self._load_error = None
            logger.info(
                "License-plate YOLO model loaded path=%s threshold=%.2f names=%s",
                path,
                self.confidence_threshold,
                getattr(self._model, "names", None),
            )
        except Exception as exc:  # noqa: BLE001
            self._load_error = str(exc)
            raise ModelNotAvailableError(
                str(path),
                f"Failed to load license-plate model at '{path}': {exc}. "
                f"{self._missing_model_message(path)}",
            ) from exc

    @staticmethod
    def _upscale_for_inference(frame: np.ndarray) -> tuple[np.ndarray, float]:
        h, w = frame.shape[:2]
        min_side = min(h, w)
        if min_side >= PLATE_MIN_SIDE_PX:
            return frame, 1.0
        scale = PLATE_MIN_SIDE_PX / max(min_side, 1)
        upscaled = cv2.resize(
            frame,
            (int(w * scale), int(h * scale)),
            interpolation=cv2.INTER_CUBIC,
        )
        return upscaled, scale

    def detect(self, frame: np.ndarray) -> list[PlateDetection]:
        """
        Detect license plates in a BGR image (full frame or vehicle crop).

        Returns confidence + bounding boxes. Empty list if none found.
        """
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            raise ValueError("frame must be a non-empty numpy array")

        if self._model is None:
            self.load()
        assert self._model is not None

        working, scale = self._upscale_for_inference(frame)
        kwargs: dict = {
            "conf": PLATE_YOLO_INFERENCE_CONF,
            "verbose": False,
            "imgsz": 640,
        }
        if self.device:
            kwargs["device"] = self.device

        results = self._model.predict(working, **kwargs)
        detections: list[PlateDetection] = []
        if not results:
            return detections

        boxes = getattr(results[0], "boxes", None)
        if boxes is None or len(boxes) == 0:
            h, w = frame.shape[:2]
            logger.info(
                "License-plate detection: 0 raw candidates (crop=%sx%s threshold=%.2f)",
                w,
                h,
                self.confidence_threshold,
            )
            return detections

        names = getattr(self._model, "names", {}) or {}
        raw_scores: list[str] = []
        for box in boxes:
            confidence = float(box.conf[0].item())
            cls_id = int(box.cls[0].item())
            class_name = str(names.get(cls_id, "license_plate"))
            x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())
            if scale != 1.0:
                x1, y1, x2, y2 = x1 / scale, y1 / scale, x2 / scale, y2 / scale
            raw_scores.append(f"{class_name}:{confidence:.2f}")
            if confidence < self.confidence_threshold:
                continue
            detections.append(
                PlateDetection(
                    confidence=confidence,
                    bbox=(int(x1), int(y1), int(x2), int(y2)),
                    class_name=class_name,
                )
            )

        if not detections and raw_scores:
            logger.info(
                "License-plate detection: 0 plates above %.2f (raw: %s)",
                self.confidence_threshold,
                raw_scores,
            )
        else:
            logger.info(
                "License-plate detection: %s plate(s) %s",
                len(detections),
                [f"{d.confidence:.2f}" for d in detections],
            )
        return detections

    def detect_in_roi(
        self,
        frame: np.ndarray,
        roi_bbox: tuple[int, int, int, int],
        *,
        padding: float = 0.05,
    ) -> list[PlateDetection]:
        """
        Run plate detection inside a vehicle ROI and map boxes back to full-frame coords.
        """
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = roi_bbox
        bw, bh = max(1, x2 - x1), max(1, y2 - y1)
        pad_x, pad_y = int(bw * padding), int(bh * padding)
        rx1 = max(0, x1 - pad_x)
        ry1 = max(0, y1 - pad_y)
        rx2 = min(w, x2 + pad_x)
        ry2 = min(h, y2 + pad_y)
        crop = frame[ry1:ry2, rx1:rx2]
        if crop.size == 0:
            return []

        local = self.detect(crop)
        mapped: list[PlateDetection] = []
        for det in local:
            lx1, ly1, lx2, ly2 = det.bbox
            mapped.append(
                PlateDetection(
                    confidence=det.confidence,
                    bbox=(lx1 + rx1, ly1 + ry1, lx2 + rx1, ly2 + ry1),
                    class_name=det.class_name,
                )
            )
        return mapped

    @staticmethod
    def _missing_model_message(path: Path) -> str:
        return (
            f"License-plate YOLO model not found at '{path}'. "
            "Place a pretrained plate-detection YOLO weights file at "
            "models/license_plate.pt (or set LICENSE_PLATE_MODEL_PATH). "
            "A compatible community model example: "
            "https://github.com/Muhammad-Zeerak-Khan/"
            "Automatic-License-Plate-Recognition-using-YOLOv8/raw/main/"
            "license_plate_detector.pt "
            "(save as models/license_plate.pt). "
            "Fake plate detections are never generated."
        )
