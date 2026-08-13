"""Reserved parking zone geometry and lookups."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.parking_zone import ParkingZone
from app.repositories.parking_zone_repository import ParkingZoneRepository

logger = get_logger(__name__)


class ParkingZoneService:
    """
    Reserved-zone intelligence.

    Vehicles are considered inside a zone when their bounding-box center
    lies within the configured polygon.
    """

    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.repo = ParkingZoneRepository(db) if db is not None else None

    @staticmethod
    def is_point_inside_polygon(
        point: tuple[float, float],
        polygon: list[list[float]] | list[tuple[float, float]],
    ) -> bool:
        """
        Ray-casting point-in-polygon test.

        polygon: [[x,y], ...] with at least 3 vertices.
        """
        if not polygon or len(polygon) < 3:
            return False

        x, y = float(point[0]), float(point[1])
        inside = False
        n = len(polygon)
        j = n - 1
        for i in range(n):
            xi, yi = float(polygon[i][0]), float(polygon[i][1])
            xj, yj = float(polygon[j][0]), float(polygon[j][1])
            intersects = ((yi > y) != (yj > y)) and (
                x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi
            )
            if intersects:
                inside = not inside
            j = i
        return inside

    def is_vehicle_inside_zone(
        self,
        vehicle_center: tuple[float, float],
        zone: ParkingZone | list[list[float]],
    ) -> bool:
        """Return True if the vehicle center is inside the reserved polygon."""
        polygon = getattr(zone, "coordinates", zone)
        return self.is_point_inside_polygon(vehicle_center, polygon)

    def find_zone_for_vehicle(
        self,
        vehicle_center: tuple[float, float],
        zones: list[ParkingZone],
    ) -> ParkingZone | None:
        """Return the first active matching zone containing the vehicle center."""
        for zone in zones:
            if not zone.active:
                continue
            if self.is_vehicle_inside_zone(vehicle_center, zone):
                return zone
        return None

    def filter_vehicles_in_zones(
        self,
        vehicles: list,
        zones: list[ParkingZone],
    ) -> tuple[list, list[dict]]:
        """
        Split detections into inside-zone vs outside-zone.

        vehicles: objects with `.center` -> (x, y)
        Returns (inside_vehicles, membership_details)
        """
        if not zones:
            # No configured zones → treat all vehicles as eligible (open mode).
            logger.info("No active parking zones configured — allowing all vehicles")
            return vehicles, [
                {
                    "inside": True,
                    "zone_id": None,
                    "zone_name": None,
                    "point": {"x": v.center[0], "y": v.center[1]},
                }
                for v in vehicles
            ]

        inside: list = []
        details: list[dict] = []
        for vehicle in vehicles:
            center = vehicle.center
            zone = self.find_zone_for_vehicle(center, zones)
            detail = {
                "inside": zone is not None,
                "zone_id": zone.id if zone else None,
                "zone_name": zone.name if zone else None,
                "point": {"x": center[0], "y": center[1]},
                "vehicle_class": getattr(vehicle, "class_name", None),
                "confidence": getattr(vehicle, "confidence", None),
            }
            details.append(detail)
            if zone is not None:
                inside.append(vehicle)
                logger.info(
                    "Vehicle inside zone id=%s name=%s center=(%.1f,%.1f)",
                    zone.id,
                    zone.name,
                    center[0],
                    center[1],
                )
            else:
                logger.info(
                    "Vehicle outside reserved zones center=(%.1f,%.1f) — skipping plate OCR path",
                    center[0],
                    center[1],
                )
        return inside, details

    def list_active(self, camera_id: str | None = None) -> list[ParkingZone]:
        if self.repo is None:
            raise RuntimeError("ParkingZoneService requires a DB session for list_active()")
        return self.repo.list_active(camera_id=camera_id)

    def create(self, **kwargs) -> ParkingZone:
        assert self.repo is not None
        return self.repo.create(ParkingZone(**kwargs))

    def get(self, zone_id: int) -> ParkingZone | None:
        assert self.repo is not None
        return self.repo.get_by_id(zone_id)

    def list_all(self) -> list[ParkingZone]:
        assert self.repo is not None
        return self.repo.list_all()

    def update(self, zone: ParkingZone, **kwargs) -> ParkingZone:
        assert self.repo is not None
        for key, value in kwargs.items():
            setattr(zone, key, value)
        return self.repo.update(zone)

    def delete(self, zone: ParkingZone) -> None:
        assert self.repo is not None
        self.repo.delete(zone)
