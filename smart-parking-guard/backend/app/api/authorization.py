"""Vehicle authorization check endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.authorization import (
    AuthorizedVehicleInfo,
    VehicleCheckRequest,
    VehicleCheckResponse,
)
from app.services.authorization_service import AuthorizationService

router = APIRouter(tags=["authorization"])


@router.post("/vehicle/check", response_model=VehicleCheckResponse)
def check_vehicle_authorization(
    payload: VehicleCheckRequest,
    db: Session = Depends(get_db),
) -> VehicleCheckResponse:
    """
    Check whether a plate is authorized for reserved parking.

    Unknown plates are unauthorized.
    """
    result = AuthorizationService(db).check_vehicle(payload.plate_number)
    vehicle_info = None
    if result.vehicle is not None:
        vehicle_info = AuthorizedVehicleInfo(
            id=result.vehicle.id,
            plate_number=result.vehicle.plate_number,
            owner_name=result.vehicle.owner_name,
            employee_id=result.vehicle.employee_id,
            department=result.vehicle.department,
            vehicle_type=result.vehicle.vehicle_type,
            authorized=result.vehicle.authorized,
        )
    return VehicleCheckResponse(
        plate_number=result.plate_number,
        authorized=result.authorized,
        known=result.known,
        reason=result.reason,
        vehicle=vehicle_info,
    )
