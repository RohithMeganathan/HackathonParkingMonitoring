"""Alert persistence."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.alert import Alert

OPEN_STATUSES = ("active", "acknowledged")
INCIDENT_STATUSES = ("active", "acknowledged", "resolved")


class AlertRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, alert: Alert) -> Alert:
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def update(self, alert: Alert) -> Alert:
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    def get_by_id(self, alert_id: int) -> Alert | None:
        return self.db.get(Alert, alert_id)

    def list(
        self,
        *,
        status: str | None = None,
        limit: int = 100,
    ) -> list[Alert]:
        stmt = select(Alert)
        if status:
            stmt = stmt.where(Alert.alert_status == status)
        else:
            stmt = stmt.where(Alert.alert_status.in_(INCIDENT_STATUSES))
        stmt = stmt.order_by(Alert.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def latest_for_plate(self, plate_number: str) -> Alert | None:
        stmt = (
            select(Alert)
            .where(
                Alert.plate_number == plate_number,
                Alert.alert_status.in_(INCIDENT_STATUSES),
            )
            .order_by(Alert.created_at.desc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def latest_open_for_plate(self, plate_number: str) -> Alert | None:
        stmt = (
            select(Alert)
            .where(
                Alert.plate_number == plate_number,
                Alert.alert_status.in_(OPEN_STATUSES),
            )
            .order_by(Alert.created_at.asc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def list_open_for_plate(self, plate_number: str) -> list[Alert]:
        stmt = (
            select(Alert)
            .where(
                Alert.plate_number == plate_number,
                Alert.alert_status.in_(OPEN_STATUSES),
            )
            .order_by(Alert.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_open(self) -> list[Alert]:
        stmt = (
            select(Alert)
            .where(Alert.alert_status.in_(OPEN_STATUSES))
            .order_by(Alert.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def count_for_plate_since(self, plate_number: str, since: datetime) -> int:
        """Count distinct incidents (excludes collapsed duplicate rows)."""
        stmt = (
            select(func.count())
            .select_from(Alert)
            .where(
                Alert.plate_number == plate_number,
                Alert.created_at >= since,
                Alert.alert_status.in_(INCIDENT_STATUSES),
            )
        )
        return int(self.db.scalar(stmt) or 0)
