"""Reserved parking zone CRUD and membership checks."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.parking_zone import (
    ParkingZoneCreate,
    ParkingZoneResponse,
    ParkingZoneUpdate,
    ZoneMembershipResult,
    ZonePoint,
)
from app.services.parking_zone_service import ParkingZoneService

router = APIRouter(prefix="/parking-zones", tags=["parking-zones"])


def get_zone_service(db: Session = Depends(get_db)) -> ParkingZoneService:
    return ParkingZoneService(db)


@router.get("", response_model=list[ParkingZoneResponse])
def list_parking_zones(service: ParkingZoneService = Depends(get_zone_service)) -> list[ParkingZoneResponse]:
    return [ParkingZoneResponse.from_orm_zone(z) for z in service.list_all()]


@router.get("/{zone_id}", response_model=ParkingZoneResponse)
def get_parking_zone(
    zone_id: int,
    service: ParkingZoneService = Depends(get_zone_service),
) -> ParkingZoneResponse:
    zone = service.get(zone_id)
    if zone is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking zone not found")
    return ParkingZoneResponse.from_orm_zone(zone)


@router.post("", response_model=ParkingZoneResponse, status_code=status.HTTP_201_CREATED)
def create_parking_zone(
    payload: ParkingZoneCreate,
    service: ParkingZoneService = Depends(get_zone_service),
) -> ParkingZoneResponse:
    if payload.coordinates is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="coordinates required")
    zone = service.create(
        name=payload.name.strip(),
        camera_id=payload.camera_id,
        coordinates=payload.coordinates,
        active=payload.active,
    )
    return ParkingZoneResponse.from_orm_zone(zone)


@router.put("/{zone_id}", response_model=ParkingZoneResponse)
def update_parking_zone(
    zone_id: int,
    payload: ParkingZoneUpdate,
    service: ParkingZoneService = Depends(get_zone_service),
) -> ParkingZoneResponse:
    zone = service.get(zone_id)
    if zone is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking zone not found")
    data = payload.model_dump(exclude_unset=True)
    data.pop("polygon", None)
    if "name" in data and isinstance(data["name"], str):
        data["name"] = data["name"].strip()
    zone = service.update(zone, **data)
    return ParkingZoneResponse.from_orm_zone(zone)


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_parking_zone(
    zone_id: int,
    service: ParkingZoneService = Depends(get_zone_service),
) -> Response:
    zone = service.get(zone_id)
    if zone is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking zone not found")
    service.delete(zone)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{zone_id}/contains", response_model=ZoneMembershipResult)
def check_point_in_zone(
    zone_id: int,
    point: ZonePoint,
    service: ParkingZoneService = Depends(get_zone_service),
) -> ZoneMembershipResult:
    """Test whether a point (e.g. vehicle center) is inside the zone polygon."""
    zone = service.get(zone_id)
    if zone is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking zone not found")
    inside = service.is_vehicle_inside_zone((point.x, point.y), zone)
    return ZoneMembershipResult(
        inside=inside,
        zone_id=zone.id if inside else None,
        zone_name=zone.name if inside else None,
        point=point,
    )
