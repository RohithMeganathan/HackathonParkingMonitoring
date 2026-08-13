"""Pydantic request/response schemas."""

from app.schemas.detection import DetectionResponse, EvidenceCaptureResponse
from app.schemas.vehicle import (
    VehicleCreate,
    VehicleListResponse,
    VehicleResponse,
    VehicleUpdate,
)

__all__ = [
    "DetectionResponse",
    "EvidenceCaptureResponse",
    "VehicleCreate",
    "VehicleListResponse",
    "VehicleResponse",
    "VehicleUpdate",
]
