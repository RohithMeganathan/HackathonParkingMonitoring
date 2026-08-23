"""SQLAlchemy domain models."""

from app.models.alert import Alert
from app.models.detection import Detection
from app.models.media_file import MediaFile
from app.models.parking_zone import ParkingZone
from app.models.user import User
from app.models.vehicle import Vehicle

__all__ = ["Alert", "Detection", "MediaFile", "ParkingZone", "User", "Vehicle"]
