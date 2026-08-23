"""Create detection records with evidence stored in media_files."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.detection import Detection
from app.repositories.detection_repository import DetectionRepository
from app.services.evidence_service import EvidenceMediaIds, EvidenceService
from app.utils.plate import normalize_plate_from_ocr, normalize_plate_number

logger = get_logger(__name__)


class DetectionService:
    """Persist detections and associated evidence media IDs."""

    def __init__(self, db: Session) -> None:
        self.repo = DetectionRepository(db)
        self.evidence = EvidenceService(db)

    def save_unauthorized_detection(
        self,
        frame: np.ndarray,
        *,
        plate_number: str,
        vehicle_confidence: float = 0.0,
        ocr_confidence: float = 0.0,
        vehicle_bbox: tuple[int, int, int, int] | None = None,
        plate_bbox: tuple[int, int, int, int] | None = None,
        zone_id: int | None = None,
        status: str = "unauthorized",
        when: datetime | None = None,
    ) -> tuple[Detection, EvidenceMediaIds]:
        """Save evidence to media_files and create a Detection row."""
        moment = when or datetime.now(timezone.utc)
        normalized = normalize_plate_from_ocr(plate_number) or normalize_plate_number(plate_number) or "UNKNOWN"
        media_ids = self.evidence.save_evidence(
            frame,
            plate_number=normalized,
            vehicle_bbox=vehicle_bbox,
            plate_bbox=plate_bbox,
            when=moment,
        )
        detection = Detection(
            plate_number=normalized,
            vehicle_confidence=float(vehicle_confidence),
            ocr_confidence=float(ocr_confidence),
            image_media_id=media_ids.frame_media_id,
            vehicle_media_id=media_ids.vehicle_media_id,
            plate_media_id=media_ids.plate_media_id,
            zone_id=zone_id,
            status=status,
            detection_time=moment,
        )
        created = self.repo.create(detection)
        logger.info(
            "Detection stored id=%s plate=%s status=%s frame_media_id=%s",
            created.id,
            created.plate_number,
            created.status,
            created.image_media_id,
        )
        return created, media_ids

    def get(self, detection_id: int) -> Detection | None:
        return self.repo.get_by_id(detection_id)

    def list_recent(self, limit: int = 50) -> list[Detection]:
        return self.repo.list_recent(limit=limit)
