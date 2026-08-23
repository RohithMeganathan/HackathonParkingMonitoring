"""End-to-end unauthorized detection → evidence → alert pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.detection import Detection
from app.services.alert_service import AlertService
from app.services.authorization_service import AuthorizationService
from app.services.detection_service import DetectionService
from app.services.evidence_service import EvidenceMediaIds
from app.utils.plate import normalize_plate_from_ocr, normalize_plate_number
from app.websocket.hub import build_alert_updated_event, build_vehicle_event, live_hub

logger = get_logger(__name__)


@dataclass(slots=True)
class UnauthorizedProcessResult:
    plate_number: str
    authorized: bool
    detection: Detection | None
    alert: Alert | None
    alert_created: bool
    cooldown_remaining_seconds: float
    evidence: EvidenceMediaIds | None
    message: str


class UnauthorizedPipelineService:
    """
    Phase 8–11 orchestration:

    authorize → (if unauthorized) evidence + detection → alert (cooldown-aware)
    → WebSocket broadcast (unauthorized immediately when alert created)
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.auth = AuthorizationService(db)
        self.detections = DetectionService(db)
        self.alerts = AlertService(db)

    def process_frame(
        self,
        frame: np.ndarray,
        *,
        plate_number: str,
        vehicle_confidence: float = 0.0,
        ocr_confidence: float = 0.0,
        vehicle_bbox: tuple[int, int, int, int] | None = None,
        plate_bbox: tuple[int, int, int, int] | None = None,
        zone_id: int | None = None,
        zone_name: str = "Live Camera",
        force_alert: bool = False,
        when: datetime | None = None,
        image_url: str | None = None,
        bounding_box: dict | None = None,
        zone_polygon: list | None = None,
        frame_width: int | None = None,
        frame_height: int | None = None,
        vehicle_type: str | None = None,
    ) -> UnauthorizedProcessResult:
        moment = when or datetime.now(timezone.utc)
        auth = self.auth.check_vehicle(plate_number)
        normalized = auth.plate_number or normalize_plate_from_ocr(plate_number) or normalize_plate_number(plate_number) or "UNKNOWN"
        ts = moment.isoformat()
        resolved_type = vehicle_type or (
            auth.vehicle.vehicle_type if auth.vehicle else None
        )

        event_kwargs = dict(
            plate_number=normalized,
            confidence=float(ocr_confidence or vehicle_confidence),
            vehicle_confidence=float(vehicle_confidence),
            zone=zone_name,
            owner_name=auth.vehicle.owner_name if auth.vehicle else None,
            vehicle_type=resolved_type,
            timestamp=ts,
            image_url=image_url,
            bounding_box=bounding_box,
            zone_polygon=zone_polygon,
            frame_width=frame_width,
            frame_height=frame_height,
        )

        # Always emit a vehicle_detected event for live monitoring.
        live_hub.broadcast_threadsafe(
            build_vehicle_event("vehicle_detected", authorized=auth.authorized, **event_kwargs)
        )

        if auth.authorized:
            live_hub.broadcast_threadsafe(
                build_vehicle_event("authorized_vehicle", authorized=True, **event_kwargs)
            )
            logger.info("Pipeline skip alert — plate=%s authorized", normalized)
            return UnauthorizedProcessResult(
                plate_number=normalized,
                authorized=True,
                detection=None,
                alert=None,
                alert_created=False,
                cooldown_remaining_seconds=0.0,
                evidence=None,
                message="Vehicle authorized — no alert",
            )

        detection, evidence = self.detections.save_unauthorized_detection(
            frame,
            plate_number=normalized,
            vehicle_confidence=vehicle_confidence,
            ocr_confidence=ocr_confidence,
            vehicle_bbox=vehicle_bbox,
            plate_bbox=plate_bbox,
            zone_id=zone_id,
            status="unauthorized",
            when=moment,
        )
        alert, created, remaining = self.alerts.create_alert_for_detection(
            detection,
            force=force_alert,
            now=moment,
        )

        # New incident: notify immediately. Same vehicle still present: refresh only.
        if created and alert is not None:
            unauth_kwargs = {
                **event_kwargs,
                "image_url": image_url or detection.image_path,
                "plate_image_url": detection.plate_image_path,
                "alert_id": alert.id,
            }
            live_hub.broadcast_threadsafe(
                build_vehicle_event("unauthorized_vehicle", authorized=False, **unauth_kwargs)
            )
            message = "Unauthorized alert created"
        elif alert is not None:
            live_hub.broadcast_threadsafe(
                build_alert_updated_event(
                    alert_id=alert.id,
                    plate_number=normalized,
                    status=alert.alert_status,
                    sighting_count=int(alert.sighting_count or 1),
                    last_seen_at=alert.last_seen_at,
                    image_url=image_url or detection.image_path,
                    plate_image_url=detection.plate_image_path,
                )
            )
            message = (
                f"Same vehicle still present — incident updated "
                f"(sighting #{int(alert.sighting_count or 1)})"
            )
        else:
            message = (
                f"Detection saved; alert suppressed by cooldown ({remaining:.0f}s remaining)"
            )

        return UnauthorizedProcessResult(
            plate_number=normalized,
            authorized=False,
            detection=detection,
            alert=alert,
            alert_created=created,
            cooldown_remaining_seconds=remaining,
            evidence=evidence,
            message=message,
        )
