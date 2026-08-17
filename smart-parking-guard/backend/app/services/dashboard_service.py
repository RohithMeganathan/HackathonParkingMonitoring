"""Dashboard aggregation for the security Home screen."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.camera.manager import camera_manager
from app.models.alert import Alert
from app.models.detection import Detection
from app.models.parking_zone import ParkingZone
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.alert import AlertResponse
from app.schemas.dashboard import DashboardSummary, RepeatOffender
from app.services.alert_service import AlertService
from app.utils.media import evidence_media_url


class DashboardService:
    """Compose dashboard stats, latest activity, and repeat offenders."""

    def __init__(self, db: Session, request: Request | None = None) -> None:
        self.db = db
        self.request = request
        self.alerts = AlertService(db)
        self.vehicles = VehicleRepository(db)

    def summary(self) -> DashboardSummary:
        self.alerts.collapse_duplicate_open_alerts()
        now = datetime.now(timezone.utc)
        start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

        detections_today = int(
            self.db.scalar(
                select(func.count()).select_from(Detection).where(Detection.detection_time >= start)
            )
            or 0
        )
        unauthorized_today = int(
            self.db.scalar(
                select(func.count())
                .select_from(Detection)
                .where(Detection.detection_time >= start, Detection.status == "unauthorized")
            )
            or 0
        )
        authorized_today = max(detections_today - unauthorized_today, 0)
        active_alerts = int(
            self.db.scalar(
                select(func.count()).select_from(Alert).where(Alert.alert_status == "active")
            )
            or 0
        )

        latest_alert = self._latest_alert()
        latest_detection = self._latest_detection()
        offenders = self.repeat_offenders(limit=5, since=start)

        camera = camera_manager.camera
        camera_status = camera.status if camera is not None else "offline"
        system_online = camera is not None and camera.is_available()

        return DashboardSummary(
            system_online=system_online,
            camera_status=camera_status,
            vehicles_today=detections_today,
            authorized_today=authorized_today,
            unauthorized_today=unauthorized_today,
            active_alerts=active_alerts,
            repeat_offenders=offenders,
            latest_alert=latest_alert,
            latest_detection=latest_detection,
        )

    def repeat_offenders(
        self,
        *,
        limit: int = 20,
        since: datetime | None = None,
        min_violations: int = 2,
    ) -> list[RepeatOffender]:
        """
        Plates with multiple unauthorized alerts (repeat offenders).

        Defaults to today's alerts with at least 2 violations.
        """
        moment = since or datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        stmt = (
            select(Alert.plate_number, func.count().label("violations"))
            .where(
                Alert.created_at >= moment,
                Alert.alert_status.in_(("active", "acknowledged", "resolved")),
            )
            .group_by(Alert.plate_number)
            .having(func.count() >= min_violations)
            .order_by(func.count().desc(), Alert.plate_number.asc())
            .limit(limit)
        )
        rows = self.db.execute(stmt).all()
        results: list[RepeatOffender] = []
        for plate, violations in rows:
            vehicle = self.vehicles.get_by_plate(plate)
            last_alert = (
                self.db.scalars(
                    select(Alert)
                    .where(Alert.plate_number == plate)
                    .order_by(Alert.created_at.desc())
                    .limit(1)
                ).first()
            )
            results.append(
                RepeatOffender(
                    plate_number=plate,
                    violations=int(violations),
                    owner_name=vehicle.owner_name if vehicle else None,
                    last_seen_at=(
                        (last_alert.last_seen_at or last_alert.created_at)
                        if last_alert
                        else None
                    ),
                    image_url=evidence_media_url(
                        self.request,
                        last_alert.image_path if last_alert else None,
                    ),
                )
            )
        return results

    def _latest_alert(self) -> dict | None:
        row = self.db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(1)).first()
        if row is None:
            return None
        payload = self.alerts.to_api_dict(row)
        payload["image_url"] = evidence_media_url(self.request, payload.get("image_path"))
        payload["plate_image_url"] = evidence_media_url(
            self.request,
            payload.get("plate_image_url"),
        )
        return AlertResponse.model_validate(payload).model_dump(by_alias=True)

    def _latest_detection(self) -> dict | None:
        row = self.db.scalars(
            select(Detection).order_by(Detection.detection_time.desc()).limit(1)
        ).first()
        if row is None:
            return None

        vehicle = self.vehicles.get_by_plate(row.plate_number)
        zone_name = "Reserved Parking"
        if row.zone_id is not None:
            zone = self.db.get(ParkingZone, row.zone_id)
            if zone is not None:
                zone_name = zone.name

        image = row.vehicle_image_path or row.image_path
        return {
            "id": str(row.id),
            "plateNumber": row.plate_number,
            "ownerName": vehicle.owner_name if vehicle else None,
            "vehicleType": (vehicle.vehicle_type if vehicle else "car"),
            "vehicleConfidence": row.vehicle_confidence,
            "ocrConfidence": row.ocr_confidence,
            "zone": zone_name,
            "authorized": row.status != "unauthorized",
            "cameraName": "Primary Camera",
            "imageUrl": evidence_media_url(self.request, image),
            "plateImageUrl": evidence_media_url(self.request, row.plate_image_path),
            "timestamp": row.detection_time,
        }
