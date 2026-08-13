"""Vehicle CRUD API routes."""

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.parking_zone import ParkingZone
from app.repositories.detection_repository import DetectionRepository
from app.schemas.vehicle import (
    VehicleCreate,
    VehicleHistoryItem,
    VehicleListResponse,
    VehicleResponse,
    VehicleUpdate,
)
from app.services.vehicle_service import VehicleService
from app.utils.media import evidence_media_url

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


def get_vehicle_service(db: Session = Depends(get_db)) -> VehicleService:
    return VehicleService(db)


@router.get("", response_model=VehicleListResponse)
def list_vehicles(
    search: str | None = Query(default=None),
    auth_status: str | None = Query(
        default="all",
        alias="status",
        pattern="^(authorized|unauthorized|all)$",
        description="Filter by authorization status",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200, alias="pageSize"),
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleListResponse:
    items, total = service.list_vehicles(
        search=search,
        status_filter=None if auth_status == "all" else auth_status,
        page=page,
        page_size=page_size,
    )
    return VehicleListResponse(
        items=[VehicleResponse.model_validate(item) for item in items],
        total=total,
    )


@router.get("/{vehicle_id}/history", response_model=list[VehicleHistoryItem])
def get_vehicle_history(
    vehicle_id: int,
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    service: VehicleService = Depends(get_vehicle_service),
    db: Session = Depends(get_db),
) -> list[VehicleHistoryItem]:
    """Detection timeline for a registered vehicle (by plate)."""
    vehicle = service.get_vehicle(vehicle_id)
    rows = DetectionRepository(db).list_by_plate(vehicle.plate_number, limit=limit)
    history: list[VehicleHistoryItem] = []
    for row in rows:
        zone_name = "Reserved Parking"
        if row.zone_id is not None:
            zone = db.get(ParkingZone, row.zone_id)
            if zone is not None:
                zone_name = zone.name
        image = row.vehicle_image_path or row.image_path
        history.append(
            VehicleHistoryItem(
                id=str(row.id),
                timestamp=row.detection_time,
                authorized=row.status != "unauthorized",
                zone=zone_name,
                confidence=float(row.vehicle_confidence or 0.0),
                image_url=evidence_media_url(request, image),
                status=row.status,
            )
        )
    return history


@router.get("/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle(
    vehicle_id: int,
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleResponse:
    return VehicleResponse.model_validate(service.get_vehicle(vehicle_id))


@router.post("", response_model=VehicleResponse, status_code=http_status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleResponse:
    return VehicleResponse.model_validate(service.create_vehicle(payload))


@router.put("/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleResponse:
    return VehicleResponse.model_validate(service.update_vehicle(vehicle_id, payload))


@router.post("/{vehicle_id}/authorize", response_model=VehicleResponse)
def authorize_vehicle(
    vehicle_id: int,
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleResponse:
    """Mark a registered vehicle as authorized for reserved parking."""
    return VehicleResponse.model_validate(
        service.set_authorization(vehicle_id, authorized=True)
    )


@router.post("/{vehicle_id}/deauthorize", response_model=VehicleResponse)
def deauthorize_vehicle(
    vehicle_id: int,
    service: VehicleService = Depends(get_vehicle_service),
) -> VehicleResponse:
    """Revoke reserved-parking authorization for a registered vehicle."""
    return VehicleResponse.model_validate(
        service.set_authorization(vehicle_id, authorized=False)
    )


@router.delete("/{vehicle_id}", status_code=http_status.HTTP_204_NO_CONTENT)
def delete_vehicle(
    vehicle_id: int,
    service: VehicleService = Depends(get_vehicle_service),
) -> Response:
    service.delete_vehicle(vehicle_id)
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
