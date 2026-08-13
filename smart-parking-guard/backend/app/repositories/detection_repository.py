"""Detection persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.detection import Detection


class DetectionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, detection: Detection) -> Detection:
        self.db.add(detection)
        self.db.commit()
        self.db.refresh(detection)
        return detection

    def get_by_id(self, detection_id: int) -> Detection | None:
        return self.db.get(Detection, detection_id)

    def list_by_plate(self, plate_number: str, *, limit: int = 50) -> list[Detection]:
        stmt = (
            select(Detection)
            .where(Detection.plate_number == plate_number)
            .order_by(Detection.detection_time.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def list_recent(self, *, limit: int = 50) -> list[Detection]:
        stmt = select(Detection).order_by(Detection.detection_time.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())
