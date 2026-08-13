"""Alert creation, acknowledge, resolve, and cooldown-aware issuance."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.detection import Detection
from app.repositories.alert_repository import AlertRepository
from app.repositories.detection_repository import DetectionRepository
from app.services.cooldown_service import CooldownService
from app.websocket.hub import build_alert_status_event, live_hub

logger = get_logger(__name__)


class AlertService:
    """Manage unauthorized-vehicle alerts."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AlertRepository(db)
        self.detections = DetectionRepository(db)
        self.cooldown = CooldownService(self.repo)

    def create_alert_for_detection(
        self,
        detection: Detection,
        *,
        force: bool = False,
        now: datetime | None = None,
    ) -> tuple[Alert | None, bool, float]:
        """
        Create an alert for a detection unless cooldown blocks it.

        Returns (alert_or_none, created, cooldown_remaining_seconds).
        When blocked, detection is still kept; no new alert is created.
        """
        moment = now or datetime.now(timezone.utc)
        in_cooldown, latest, remaining = self.cooldown.is_in_cooldown(
            detection.plate_number,
            now=moment,
        )
        if in_cooldown and not force:
            # Update detection linkage context is already stored; optionally refresh image on latest alert.
            if latest is not None and detection.image_path:
                latest.image_path = detection.image_path
                self.repo.update(latest)
                logger.info(
                    "Cooldown suppressed by cooldown plate=%s detection_id=%s updated_alert_id=%s",
                    detection.plate_number,
                    detection.id,
                    latest.id,
                )
            return None, False, remaining

        alert = Alert(
            detection_id=detection.id,
            plate_number=detection.plate_number,
            image_path=detection.image_path,
            alert_status="active",
            created_at=moment,
        )
        created = self.repo.create(alert)
        logger.info(
            "Alert created id=%s plate=%s detection_id=%s",
            created.id,
            created.plate_number,
            created.detection_id,
        )
        return created, True, 0.0

    def list_alerts(self, *, status: str | None = None, limit: int = 100) -> list[Alert]:
        return self.repo.list(status=status, limit=limit)

    def get(self, alert_id: int) -> Alert | None:
        return self.repo.get_by_id(alert_id)

    def acknowledge(self, alert_id: int, acknowledged_by: str = "security") -> Alert:
        alert = self._require(alert_id)
        if alert.alert_status == "resolved":
            return alert
        alert.alert_status = "acknowledged"
        alert.acknowledged_by = acknowledged_by
        alert.acknowledged_at = datetime.now(timezone.utc)
        updated = self.repo.update(alert)
        logger.info("Alert acknowledged id=%s by=%s", updated.id, acknowledged_by)
        live_hub.broadcast_threadsafe(
            build_alert_status_event(alert_id=updated.id, status=updated.alert_status)
        )
        return updated

    def resolve(self, alert_id: int, resolved_by: str | None = None) -> Alert:
        alert = self._require(alert_id)
        now = datetime.now(timezone.utc)
        if alert.alert_status == "active":
            alert.acknowledged_by = resolved_by or alert.acknowledged_by or "security"
            alert.acknowledged_at = alert.acknowledged_at or now
        alert.alert_status = "resolved"
        alert.resolved_at = now
        updated = self.repo.update(alert)
        logger.info("Alert resolved id=%s", updated.id)
        live_hub.broadcast_threadsafe(
            build_alert_status_event(alert_id=updated.id, status=updated.alert_status)
        )
        return updated

    def violations_today(self, plate_number: str, *, now: datetime | None = None) -> int:
        moment = now or datetime.now(timezone.utc)
        start = datetime(moment.year, moment.month, moment.day, tzinfo=timezone.utc)
        return self.repo.count_for_plate_since(plate_number, start)

    def to_api_dict(self, alert: Alert) -> dict:
        detection = self.detections.get_by_id(alert.detection_id)
        zone_name = None
        vehicle_confidence = 0.0
        ocr_confidence = 0.0
        plate_image = None
        if detection is not None:
            vehicle_confidence = detection.vehicle_confidence
            ocr_confidence = detection.ocr_confidence
            plate_image = detection.plate_image_path
            if detection.zone_id is not None:
                from app.models.parking_zone import ParkingZone

                zone = self.db.get(ParkingZone, detection.zone_id)
                zone_name = zone.name if zone else None

        return {
            "id": alert.id,
            "detection_id": alert.detection_id,
            "plate_number": alert.plate_number,
            "status": alert.alert_status,
            "alert_status": alert.alert_status,
            "zone": zone_name or "Reserved Parking",
            "camera_name": "Primary Camera",
            "detected_at": alert.created_at,
            "acknowledged_by": alert.acknowledged_by,
            "acknowledged_at": alert.acknowledged_at,
            "resolved_at": alert.resolved_at,
            "created_at": alert.created_at,
            "vehicle_confidence": vehicle_confidence,
            "ocr_confidence": ocr_confidence,
            "violations_today": self.violations_today(alert.plate_number),
            "image_path": alert.image_path,
            "image_url": alert.image_path,
            "plate_image_url": plate_image,
        }

    def _require(self, alert_id: int) -> Alert:
        alert = self.repo.get_by_id(alert_id)
        if alert is None:
            raise LookupError(f"Alert {alert_id} not found")
        return alert
