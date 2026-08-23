"""YOLO-based vehicle detector (Ultralytics)."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

from app.ai.errors import ModelNotAvailableError
from app.ai.types import VehicleDetection
from app.core.logging import get_logger
from app.utils.paths import resolve_project_path

logger = get_logger(__name__)

# COCO class ids used for parking vehicles.
COCO_VEHICLE_CLASS_IDS = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}
VEHICLE_CLASS_NAMES = tuple(COCO_VEHICLE_CLASS_IDS.values())

# YOLO `conf` for inference only — keep low for phone/webcam recall.
# Results are filtered afterward with `confidence_threshold`.
YOLO_INFERENCE_CONF = 0.20


class VehicleDetector:
    """
    Detect vehicles in a BGR frame using a pretrained Ultralytics YOLO model.

    Does not invent detections. If the model is missing/unloadable, raises
    ModelNotAvailableError with placement instructions.
    """

    def __init__(
        self,
        model_path: str,
        *,
        confidence_threshold: float = 0.45,
        device: str | None = None,
        auto_download: bool = True,
    ) -> None:
        self.model_path = resolve_project_path(model_path)
        self.confidence_threshold = confidence_threshold
        self.device = device
        self.auto_download = auto_download
        self._model = None
        self._load_error: str | None = None

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def load(self) -> None:
        """Load the YOLO model into memory."""
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            self._load_error = "ultralytics is not installed"
            raise ModelNotAvailableError(
                str(self.model_path),
                "ultralytics is not installed. Run: pip install ultralytics",
            ) from exc

        path = self.model_path
        if path.exists():
            try:
                self._model = YOLO(str(path))
                self._load_error = None
                logger.info(
                    "YOLO vehicle model loaded path=%s threshold=%.2f",
                    path,
                    self.confidence_threshold,
                )
                return
            except Exception as exc:  # noqa: BLE001
                self._load_error = str(exc)
                raise ModelNotAvailableError(
                    str(path),
                    f"Failed to load YOLO model at '{path}': {exc}",
                ) from exc

        if not self.auto_download:
            self._load_error = f"Model file not found: {path}"
            raise ModelNotAvailableError(str(path), self._missing_model_message(path))

        logger.warning(
            "YOLO model not found at %s — downloading yolo11n.pt",
            path,
        )
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            model = YOLO("yolo11n.pt")
            self._persist_weights(path)
            self._model = YOLO(str(path)) if path.exists() else model
            self._load_error = None
            logger.info("YOLO vehicle model ready path=%s exists=%s", path, path.exists())
        except Exception as exc:  # noqa: BLE001
            self._load_error = str(exc)
            raise ModelNotAvailableError(
                str(path),
                f"{self._missing_model_message(path)} Download failed: {exc}",
            ) from exc

    def detect(self, frame: np.ndarray) -> list[VehicleDetection]:
        """
        Run vehicle detection on a BGR image.

        Returns class, confidence, and bounding box for each vehicle above threshold.
        """
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            raise ValueError("frame must be a non-empty numpy array")

        if self._model is None:
            self.load()

        assert self._model is not None

        kwargs: dict = {
            "conf": YOLO_INFERENCE_CONF,
            "classes": list(COCO_VEHICLE_CLASS_IDS.keys()),
            "verbose": False,
            "imgsz": 640,
        }
        if self.device:
            kwargs["device"] = self.device

        results = self._model.predict(frame, **kwargs)
        detections: list[VehicleDetection] = []

        if not results:
            return detections

        boxes = getattr(results[0], "boxes", None)
        if boxes is None or len(boxes) == 0:
            h, w = frame.shape[:2]
            logger.info(
                "YOLO vehicle detection: 0 raw candidates (frame=%sx%s threshold=%.2f)",
                w,
                h,
                self.confidence_threshold,
            )
            return detections

        raw_scores: list[str] = []
        for box in boxes:
            cls_id = int(box.cls[0].item())
            class_name = COCO_VEHICLE_CLASS_IDS.get(cls_id)
            if class_name is None:
                continue
            confidence = float(box.conf[0].item())
            raw_scores.append(f"{class_name}:{confidence:.2f}")
            if confidence < self.confidence_threshold:
                continue
            x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
            detections.append(
                VehicleDetection(
                    class_name=class_name,
                    confidence=confidence,
                    bbox=(x1, y1, x2, y2),
                )
            )

        if not detections and raw_scores:
            logger.info(
                "YOLO vehicle detection: 0 vehicles above %.2f (raw: %s)",
                self.confidence_threshold,
                raw_scores,
            )
        else:
            logger.info(
                "YOLO vehicle detection: %s vehicle(s) %s",
                len(detections),
                [f"{d.class_name}:{d.confidence:.2f}" for d in detections],
            )
        return detections

    @staticmethod
    def _persist_weights(target: Path) -> None:
        """Copy downloaded yolo11n.pt into the configured models path when possible."""
        candidates = [
            Path.cwd() / "yolo11n.pt",
            Path("yolo11n.pt"),
        ]
        for candidate in candidates:
            if candidate.exists() and candidate.resolve() != target.resolve():
                shutil.copy2(candidate, target)
                logger.info("Copied YOLO weights to %s", target)
                return

    @staticmethod
    def _missing_model_message(path: Path) -> str:
        return (
            f"YOLO vehicle model not found at '{path}'. "
            "Download yolo11n.pt and place it at models/yolo11n.pt "
            "(or set YOLO_MODEL_PATH). "
            "Example: `yolo predict model=yolo11n.pt source=demo/images` "
            "then copy yolo11n.pt into models/. "
            "Fake detections are never generated."
        )
