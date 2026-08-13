"""SQLAlchemy domain models."""

from app.models.alert import Alert
from app.models.detection import Detection
from app.models.parking_zone import ParkingZone
from app.models.vehicle import Vehicle

__all__ = ["Alert", "Detection", "ParkingZone", "Vehicle"]
