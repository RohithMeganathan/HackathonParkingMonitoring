"""Alert creation, acknowledge, resolve, and one-incident-per-plate issuance."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.detection import Detection
from app.repositories.alert_repository import AlertRepository
from app.repositories.detection_repository import DetectionRepository
from app.services.cooldown_service import CooldownService, as_utc
from app.utils.plate import plates_are_ocr_variants, plates_likely_same_vehicle
from app.websocket.hub import build_alert_status_event, live_hub

logger = get_logger(__name__)


class AlertService:
    """Manage unauthorized-vehicle alerts as one open incident per plate."""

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
        Create or refresh an alert for a detection.

        Business rules:
        - Same plate with an active/acknowledged alert = same incident.
          Refresh last-seen, evidence, and sighting count. Do not create a card.
        - Extra open cards for that plate are collapsed as duplicates.
        - Resolve closes the incident. A new alert is allowed only after the
          post-resolve cooldown (vehicle left and came back).
        """
        moment = now or datetime.now(timezone.utc)
        self.collapse_duplicate_open_alerts(plate_number=detection.plate_number, now=moment)

        if not force:
            open_alert = self.repo.latest_open_for_plate(detection.plate_number)
            if open_alert is None:
                open_alert = self._find_similar_open_alert(detection.plate_number)
            if open_alert is not None:
                updated = self._refresh_open_incident(open_alert, detection, moment)
                if updated.plate_number != detection.plate_number:
                    logger.info(
                        "Merged OCR variant plate=%s into open alert plate=%s id=%s",
                        detection.plate_number,
                        updated.plate_number,
                        updated.id,
                    )
                return updated, False, 0.0

            in_cooldown, _latest, remaining = self.cooldown.is_in_cooldown(
                detection.plate_number,
                now=moment,
            )
            if in_cooldown:
                return None, False, remaining

        alert = Alert(
            detection_id=detection.id,
            plate_number=detection.plate_number,
            image_media_id=detection.image_media_id,
            alert_status="active",
            created_at=moment,
            last_seen_at=moment,
            sighting_count=1,
        )
        created = self.repo.create(alert)
        logger.info(
            "Alert created id=%s plate=%s detection_id=%s",
            created.id,
            created.plate_number,
            created.detection_id,
        )
        return created, True, 0.0

    def _find_similar_open_alert(self, plate_number: str) -> Alert | None:
        """Treat noisy OCR variants of the same plate as one parked vehicle."""
        for alert in self.repo.list_open():
            if plates_likely_same_vehicle(alert.plate_number, plate_number):
                return alert
        return None

    def _refresh_open_incident(
        self,
        alert: Alert,
        detection: Detection,
        moment: datetime,
    ) -> Alert:
        if (
            detection.plate_number != alert.plate_number
            and plates_are_ocr_variants(alert.plate_number, detection.plate_number)
        ):
            logger.info(
                "Updating alert plate %s -> %s alert_id=%s (newer OCR read)",
                alert.plate_number,
                detection.plate_number,
                alert.id,
            )
            alert.plate_number = detection.plate_number
        elif detection.plate_number != alert.plate_number:
            alert.plate_number = detection.plate_number

        alert.detection_id = detection.id
        if detection.image_media_id is not None:
            alert.image_media_id = detection.image_media_id
        alert.last_seen_at = moment
        alert.sighting_count = int(alert.sighting_count or 1) + 1
        updated = self.repo.update(alert)
        logger.info(
            "Open incident refreshed plate=%s alert_id=%s sightings=%s detection_id=%s",
            updated.plate_number,
            updated.id,
            updated.sighting_count,
            detection.id,
        )
        return updated

    def collapse_duplicate_open_alerts(
        self,
        *,
        plate_number: str | None = None,
        now: datetime | None = None,
    ) -> int:
        """
        Keep the oldest open incident per plate. Mark later open cards duplicate
        so a parked vehicle cannot appear as three unauthorized vehicles.
        """
        moment = now or datetime.now(timezone.utc)
        if plate_number:
            rows = self.repo.list_open_for_plate(plate_number)
            group_rows = [rows] if len(rows) >= 2 else []
        else:
            open_rows = sorted(
                self.repo.list_open(),
                key=lambda row: as_utc(row.created_at or row.last_seen_at or moment),
            )
            clusters: list[list[Alert]] = []
            for row in open_rows:
                placed = False
                for cluster in clusters:
                    if plates_likely_same_vehicle(cluster[0].plate_number, row.plate_number):
                        cluster.append(row)
                        placed = True
                        break
                if not placed:
                    clusters.append([row])
            group_rows = [cluster for cluster in clusters if len(cluster) >= 2]

        collapsed = 0
        for rows in group_rows:
            keeper = rows[0]
            extras = rows[1:]
            newest = extras[-1]
            newest_seen = newest.last_seen_at or newest.created_at
            keeper_seen = keeper.last_seen_at or keeper.created_at
            if newest_seen and (keeper_seen is None or as_utc(newest_seen) > as_utc(keeper_seen)):
                keeper.last_seen_at = newest_seen
            if newest.image_media_id is not None:
                keeper.image_media_id = newest.image_media_id
            keeper.detection_id = newest.detection_id
            extra_sightings = sum(int(row.sighting_count or 1) for row in extras)
            keeper.sighting_count = int(keeper.sighting_count or 1) + extra_sightings
            self.repo.update(keeper)
            for extra in extras:
                extra.alert_status = "duplicate"
                extra.resolved_at = moment
                extra.acknowledged_by = extra.acknowledged_by or "system"
                extra.acknowledged_at = extra.acknowledged_at or moment
                self.repo.update(extra)
                collapsed += 1
                live_hub.broadcast_threadsafe(
                    build_alert_status_event(alert_id=extra.id, status="resolved")
                )
            logger.info(
                "Collapsed %s duplicate open alerts plate=%s keeper_id=%s sightings=%s",
                len(extras),
                keeper.plate_number,
                keeper.id,
                keeper.sighting_count,
            )
        return collapsed

    def list_alerts(self, *, status: str | None = None, limit: int = 100) -> list[Alert]:
        self.collapse_duplicate_open_alerts()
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
            "last_seen_at": alert.last_seen_at or alert.created_at,
            "sighting_count": int(alert.sighting_count or 1),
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
