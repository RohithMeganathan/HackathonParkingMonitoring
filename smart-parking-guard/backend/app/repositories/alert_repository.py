"""Alert persistence."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.alert import Alert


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
        stmt = stmt.order_by(Alert.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def latest_for_plate(self, plate_number: str) -> Alert | None:
        stmt = (
            select(Alert)
            .where(Alert.plate_number == plate_number)
            .order_by(Alert.created_at.desc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def count_for_plate_since(self, plate_number: str, since: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(Alert)
            .where(Alert.plate_number == plate_number, Alert.created_at >= since)
        )
        return int(self.db.scalar(stmt) or 0)
