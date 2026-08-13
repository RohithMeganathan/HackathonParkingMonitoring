"""Evidence file storage for unauthorized detections."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger
from app.utils.paths import resolve_project_path

logger = get_logger(__name__)

_SAFE_PLATE = re.compile(r"[^A-Z0-9]+")


@dataclass(slots=True)
class EvidencePaths:
    """Filesystem paths for a single evidence capture (not DB blobs)."""

    directory: str
    frame_path: str
    vehicle_image_path: str | None
    plate_image_path: str | None
    relative_frame_path: str
    relative_vehicle_image_path: str | None
    relative_plate_image_path: str | None


class EvidenceService:
    """
    Persist full-frame / vehicle / plate crops under:

    storage/evidence/YYYY/MM/DD/
    """

    def __init__(self, storage_dir: str | None = None) -> None:
        settings = get_settings()
        self.storage_root = resolve_project_path(
            storage_dir or settings.evidence_storage_dir
        )

    def evidence_day_dir(self, when: datetime | None = None) -> Path:
        moment = when or datetime.now(timezone.utc)
        path = (
            self.storage_root
            / f"{moment.year:04d}"
            / f"{moment.month:02d}"
            / f"{moment.day:02d}"
        )
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_evidence(
        self,
        frame: np.ndarray,
        *,
        plate_number: str = "UNKNOWN",
        vehicle_bbox: tuple[int, int, int, int] | None = None,
        plate_bbox: tuple[int, int, int, int] | None = None,
        when: datetime | None = None,
    ) -> EvidencePaths:
        """
        Save full frame plus optional vehicle/plate crops.

        Returns absolute and project-relative paths for DB storage.
        """
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            raise ValueError("frame must be a non-empty numpy array")

        moment = when or datetime.now(timezone.utc)
        day_dir = self.evidence_day_dir(moment)
        stamp = moment.strftime("%H%M%S")
        token = uuid4().hex[:8]
        plate_slug = _SAFE_PLATE.sub("", (plate_number or "UNKNOWN").upper()) or "UNKNOWN"
        prefix = f"{stamp}_{plate_slug}_{token}"

        frame_path = day_dir / f"{prefix}_frame.jpg"
        self._write_image(frame_path, frame)

        vehicle_path: Path | None = None
        if vehicle_bbox is not None:
            crop = self._crop(frame, vehicle_bbox)
            if crop is not None:
                vehicle_path = day_dir / f"{prefix}_vehicle.jpg"
                self._write_image(vehicle_path, crop)

        plate_path: Path | None = None
        if plate_bbox is not None:
            crop = self._crop(frame, plate_bbox)
            if crop is not None:
                plate_path = day_dir / f"{prefix}_plate.jpg"
                self._write_image(plate_path, crop)

        logger.info(
            "Evidence saved plate=%s frame=%s vehicle=%s plate_crop=%s",
            plate_slug,
            frame_path.name,
            vehicle_path.name if vehicle_path else None,
            plate_path.name if plate_path else None,
        )

        return EvidencePaths(
            directory=str(day_dir),
            frame_path=str(frame_path),
            vehicle_image_path=str(vehicle_path) if vehicle_path else None,
            plate_image_path=str(plate_path) if plate_path else None,
            relative_frame_path=self._relative(frame_path),
            relative_vehicle_image_path=self._relative(vehicle_path) if vehicle_path else None,
            relative_plate_image_path=self._relative(plate_path) if plate_path else None,
        )

    def resolve_evidence_path(self, stored_path: str) -> Path:
        """Resolve a DB-stored relative/absolute evidence path."""
        path = Path(stored_path)
        if path.is_absolute():
            return path
        # Prefer resolving against storage root parent (project) then backend.
        candidate = resolve_project_path(stored_path)
        if candidate.exists():
            return candidate
        return (self.storage_root / stored_path).resolve()

    def _relative(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(self.storage_root.resolve()))
        except ValueError:
            return str(path)

    @staticmethod
    def _crop(
        frame: np.ndarray,
        bbox: tuple[int, int, int, int],
        *,
        padding: float = 0.02,
    ) -> np.ndarray | None:
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = bbox
        bw, bh = max(1, x2 - x1), max(1, y2 - y1)
        pad_x, pad_y = int(bw * padding), int(bh * padding)
        rx1 = max(0, int(x1) - pad_x)
        ry1 = max(0, int(y1) - pad_y)
        rx2 = min(w, int(x2) + pad_x)
        ry2 = min(h, int(y2) + pad_y)
        if rx2 <= rx1 or ry2 <= ry1:
            return None
        return frame[ry1:ry2, rx1:rx2].copy()

    @staticmethod
    def _write_image(path: Path, image: np.ndarray) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        ok = cv2.imwrite(str(path), image)
        if not ok:
            raise OSError(f"Failed to write evidence image: {path}")
