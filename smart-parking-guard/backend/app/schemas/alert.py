"""Alert API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AlertAcknowledgeRequest(BaseModel):
    acknowledged_by: str = Field(default="security", alias="acknowledgedBy", max_length=120)

    model_config = ConfigDict(populate_by_name=True)


class AlertResolveRequest(BaseModel):
    resolved_by: str | None = Field(default=None, alias="resolvedBy", max_length=120)

    model_config = ConfigDict(populate_by_name=True)


class AlertResponse(BaseModel):
    id: int
    detection_id: int = Field(serialization_alias="detectionId")
    plate_number: str = Field(serialization_alias="plateNumber")
    status: str
    alert_status: str = Field(serialization_alias="alertStatus")
    zone: str
    camera_name: str = Field(serialization_alias="cameraName")
    detected_at: datetime = Field(serialization_alias="detectedAt")
    last_seen_at: datetime | None = Field(default=None, serialization_alias="lastSeenAt")
    sighting_count: int = Field(default=1, serialization_alias="sightingCount")
    acknowledged_by: str | None = Field(default=None, serialization_alias="acknowledgedBy")
    acknowledged_at: datetime | None = Field(default=None, serialization_alias="acknowledgedAt")
    resolved_at: datetime | None = Field(default=None, serialization_alias="resolvedAt")
    created_at: datetime = Field(serialization_alias="createdAt")
    vehicle_confidence: float = Field(serialization_alias="vehicleConfidence")
    ocr_confidence: float = Field(serialization_alias="ocrConfidence")
    violations_today: int = Field(serialization_alias="violationsToday")
    image_path: str | None = Field(default=None, serialization_alias="imagePath")
    image_url: str | None = Field(default=None, serialization_alias="imageUrl")
    plate_image_url: str | None = Field(default=None, serialization_alias="plateImageUrl")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class ProcessUnauthorizedRequest(BaseModel):
    plate_number: str = Field(alias="plateNumber")
    vehicle_confidence: float = Field(default=0.0, alias="vehicleConfidence")
    ocr_confidence: float = Field(default=0.0, alias="ocrConfidence")
    vehicle_bbox: dict | None = Field(default=None, alias="vehicleBbox")
    plate_bbox: dict | None = Field(default=None, alias="plateBbox")
    zone_id: int | None = Field(default=None, alias="zoneId")
    force_alert: bool = Field(default=False, alias="forceAlert")

    model_config = ConfigDict(populate_by_name=True)


class ProcessUnauthorizedResponse(BaseModel):
    plate_number: str = Field(serialization_alias="plateNumber")
    authorized: bool
    alert_created: bool = Field(serialization_alias="alertCreated")
    cooldown_remaining_seconds: float = Field(serialization_alias="cooldownRemainingSeconds")
    message: str
    detection_id: int | None = Field(default=None, serialization_alias="detectionId")
    alert_id: int | None = Field(default=None, serialization_alias="alertId")
    image_path: str | None = Field(default=None, serialization_alias="imagePath")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
