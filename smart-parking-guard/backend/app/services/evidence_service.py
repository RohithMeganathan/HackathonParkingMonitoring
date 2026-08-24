"""Evidence storage in SQL media_files table (BLOB columns)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.services.media_service import MediaService

logger = get_logger(__name__)

_SAFE_PLATE = re.compile(r"[^A-Z0-9]+")
PLATE_EVIDENCE_MIN_WIDTH = 520
PLATE_CROP_PADDING = 0.22
EVIDENCE_JPEG_QUALITY = 92


@dataclass(slots=True)
class EvidenceMediaIds:
    """Media file IDs for a single evidence capture."""

    frame_media_id: int
    vehicle_media_id: int | None
    plate_media_id: int | None


class EvidenceService:
    """Persist full-frame / vehicle / plate crops in media_files (category=evidence)."""

    def __init__(self, db: Session) -> None:
        self.media = MediaService(db)

    def save_evidence(
        self,
        frame: np.ndarray,
        *,
        plate_number: str = "UNKNOWN",
        vehicle_bbox: tuple[int, int, int, int] | None = None,
        plate_bbox: tuple[int, int, int, int] | None = None,
        when: datetime | None = None,
    ) -> EvidenceMediaIds:
        """Save evidence images to media_files and return their IDs."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            raise ValueError("frame must be a non-empty numpy array")

        moment = when or datetime.now(timezone.utc)
        stamp = moment.strftime("%H%M%S")
        token = uuid4().hex[:8]
        plate_slug = _SAFE_PLATE.sub("", (plate_number or "UNKNOWN").upper()) or "UNKNOWN"
        prefix = f"{stamp}_{plate_slug}_{token}"

        frame_media = self._save_image(
            frame,
            file_name=f"{prefix}_frame.jpg",
        )

        vehicle_media_id: int | None = None
        if vehicle_bbox is not None:
            crop = self._crop(frame, vehicle_bbox)
            if crop is not None:
                vehicle_media = self._save_image(crop, file_name=f"{prefix}_vehicle.jpg")
                vehicle_media_id = vehicle_media.id

        plate_media_id: int | None = None
        if plate_bbox is not None:
            crop = self._crop_plate_evidence(frame, plate_bbox)
            if crop is not None:
                plate_media = self._save_image(crop, file_name=f"{prefix}_plate.jpg")
                plate_media_id = plate_media.id

        logger.info(
            "Evidence saved plate=%s frame_id=%s vehicle_id=%s plate_id=%s",
            plate_slug,
            frame_media.id,
            vehicle_media_id,
            plate_media_id,
        )

        return EvidenceMediaIds(
            frame_media_id=frame_media.id,
            vehicle_media_id=vehicle_media_id,
            plate_media_id=plate_media_id,
        )

    def save_live_frame(self, frame: np.ndarray) -> str:
        """Upsert the live snapshot in media_files (category=live)."""
        data = self._encode_jpeg(frame)
        media = self.media.upsert_live_image(data)
        stamp = int(datetime.now(timezone.utc).timestamp())
        return f"{media.id}?t={stamp}"

    def get_media_bytes(self, media_id: int) -> tuple[bytes, str] | None:
        media = self.media.get(media_id)
        if media is None:
            return None
        return media.data, media.content_type

    def _save_image(self, image: np.ndarray, *, file_name: str):
        return self.media.save_image(
            self._encode_jpeg(image),
            category="evidence",
            file_name=file_name,
        )

    @staticmethod
    def _encode_jpeg(image: np.ndarray) -> bytes:
        ok, encoded = cv2.imencode(
            ".jpg",
            image,
            [int(cv2.IMWRITE_JPEG_QUALITY), EVIDENCE_JPEG_QUALITY],
        )
        if not ok:
            raise OSError("Failed to encode evidence image")
        return encoded.tobytes()

    @staticmethod
    def _crop_plate_evidence(
        frame: np.ndarray,
        bbox: tuple[int, int, int, int],
    ) -> np.ndarray | None:
        """Crop plate region with generous padding and upscale for readable evidence."""
        crop = EvidenceService._crop(frame, bbox, padding=PLATE_CROP_PADDING)
        if crop is None:
            return None
        h, w = crop.shape[:2]
        if w < PLATE_EVIDENCE_MIN_WIDTH:
            scale = PLATE_EVIDENCE_MIN_WIDTH / max(w, 1)
            crop = cv2.resize(
                crop,
                (int(w * scale), int(h * scale)),
                interpolation=cv2.INTER_CUBIC,
            )
        return crop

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
