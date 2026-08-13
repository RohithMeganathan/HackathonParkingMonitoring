"""Vehicle persistence operations."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.vehicle import Vehicle


class VehicleRepository:
    """Data-access layer for vehicles."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, vehicle_id: int) -> Vehicle | None:
        return self.db.get(Vehicle, vehicle_id)

    def get_by_plate(self, plate_number: str) -> Vehicle | None:
        stmt = select(Vehicle).where(Vehicle.plate_number == plate_number)
        return self.db.scalars(stmt).first()

    def list(
        self,
        *,
        search: str | None = None,
        authorized: bool | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Vehicle], int]:
        stmt = select(Vehicle)
        count_stmt = select(func.count()).select_from(Vehicle)

        if search:
            pattern = f"%{search.strip()}%"
            filter_expr = or_(
                Vehicle.plate_number.ilike(pattern),
                Vehicle.owner_name.ilike(pattern),
                Vehicle.employee_id.ilike(pattern),
                Vehicle.department.ilike(pattern),
            )
            stmt = stmt.where(filter_expr)
            count_stmt = count_stmt.where(filter_expr)

        if authorized is not None:
            stmt = stmt.where(Vehicle.authorized.is_(authorized))
            count_stmt = count_stmt.where(Vehicle.authorized.is_(authorized))

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(
            self.db.scalars(
                stmt.order_by(Vehicle.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def create(self, vehicle: Vehicle) -> Vehicle:
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def update(self, vehicle: Vehicle) -> Vehicle:
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def delete(self, vehicle: Vehicle) -> None:
        self.db.delete(vehicle)
        self.db.commit()
