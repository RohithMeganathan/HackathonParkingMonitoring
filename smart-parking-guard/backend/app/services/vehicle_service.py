"""Vehicle business logic."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.vehicle import Vehicle
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.vehicle import VehicleCreate, VehicleUpdate

logger = get_logger(__name__)


class VehicleService:
    """Application service for vehicle CRUD."""

    def __init__(self, db: Session) -> None:
        self.repo = VehicleRepository(db)

    def list_vehicles(
        self,
        *,
        search: str | None = None,
        status_filter: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[Vehicle], int]:
        authorized: bool | None = None
        if status_filter == "authorized":
            authorized = True
        elif status_filter == "unauthorized":
            authorized = False

        page = max(page, 1)
        page_size = min(max(page_size, 1), 200)
        offset = (page - 1) * page_size
        return self.repo.list(
            search=search,
            authorized=authorized,
            offset=offset,
            limit=page_size,
        )

    def get_vehicle(self, vehicle_id: int) -> Vehicle:
        vehicle = self.repo.get_by_id(vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
        return vehicle

    def create_vehicle(self, payload: VehicleCreate) -> Vehicle:
        existing = self.repo.get_by_plate(payload.plate_number)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vehicle with plate {payload.plate_number} already exists",
            )

        vehicle = Vehicle(
            plate_number=payload.plate_number,
            owner_name=payload.owner_name.strip(),
            employee_id=payload.employee_id.strip(),
            department=payload.department.strip(),
            vehicle_type=payload.vehicle_type,
            authorized=payload.authorized,
        )
        created = self.repo.create(vehicle)
        logger.info(
            "Vehicle created id=%s plate=%s authorized=%s",
            created.id,
            created.plate_number,
            created.authorized,
        )
        return created

    def update_vehicle(self, vehicle_id: int, payload: VehicleUpdate) -> Vehicle:
        vehicle = self.get_vehicle(vehicle_id)
        data = payload.model_dump(exclude_unset=True)

        if "plate_number" in data:
            conflict = self.repo.get_by_plate(data["plate_number"])
            if conflict is not None and conflict.id != vehicle.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Vehicle with plate {data['plate_number']} already exists",
                )

        for field, value in data.items():
            if isinstance(value, str) and field in {"owner_name", "employee_id", "department"}:
                value = value.strip()
            setattr(vehicle, field, value)

        updated = self.repo.update(vehicle)
        logger.info("Vehicle updated id=%s plate=%s", updated.id, updated.plate_number)
        return updated

    def set_authorization(self, vehicle_id: int, *, authorized: bool) -> Vehicle:
        vehicle = self.get_vehicle(vehicle_id)
        vehicle.authorized = authorized
        updated = self.repo.update(vehicle)
        logger.info(
            "Vehicle authorization id=%s plate=%s authorized=%s",
            updated.id,
            updated.plate_number,
            updated.authorized,
        )
        return updated

    def delete_vehicle(self, vehicle_id: int) -> None:
        vehicle = self.get_vehicle(vehicle_id)
        plate = vehicle.plate_number
        self.repo.delete(vehicle)
        logger.info("Vehicle deleted id=%s plate=%s", vehicle_id, plate)
