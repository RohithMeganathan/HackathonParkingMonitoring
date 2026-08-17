"""Parking zone persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.parking_zone import ParkingZone


class ParkingZoneRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, zone_id: int) -> ParkingZone | None:
        return self.db.get(ParkingZone, zone_id)

    def list_all(self) -> list[ParkingZone]:
        stmt = select(ParkingZone).order_by(ParkingZone.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def list_active(self, camera_id: str | None = None) -> list[ParkingZone]:
        stmt = select(ParkingZone).where(ParkingZone.active == True)  # noqa: E712
        if camera_id:
            stmt = stmt.where(
                (ParkingZone.camera_id == camera_id) | (ParkingZone.camera_id.is_(None))
            )
        return list(self.db.scalars(stmt.order_by(ParkingZone.id.asc())).all())

    def create(self, zone: ParkingZone) -> ParkingZone:
        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)
        return zone

    def update(self, zone: ParkingZone) -> ParkingZone:
        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)
        return zone

    def delete(self, zone: ParkingZone) -> None:
        self.db.delete(zone)
        self.db.commit()
