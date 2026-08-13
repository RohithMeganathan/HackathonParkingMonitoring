"""Detection and evidence API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BoundingBoxInput(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int

    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.x1, self.y1, self.x2, self.y2)


class EvidenceCaptureRequest(BaseModel):
    plate_number: str = Field(default="UNKNOWN", alias="plateNumber")
    vehicle_confidence: float = Field(default=0.0, alias="vehicleConfidence")
    ocr_confidence: float = Field(default=0.0, alias="ocrConfidence")
    vehicle_bbox: BoundingBoxInput | None = Field(default=None, alias="vehicleBbox")
    plate_bbox: BoundingBoxInput | None = Field(default=None, alias="plateBbox")
    zone_id: int | None = Field(default=None, alias="zoneId")
    status: str = "unauthorized"

    model_config = ConfigDict(populate_by_name=True)


class DetectionResponse(BaseModel):
    id: int
    plate_number: str = Field(serialization_alias="plateNumber")
    vehicle_confidence: float = Field(serialization_alias="vehicleConfidence")
    ocr_confidence: float = Field(serialization_alias="ocrConfidence")
    image_path: str | None = Field(default=None, serialization_alias="imagePath")
    vehicle_image_path: str | None = Field(default=None, serialization_alias="vehicleImagePath")
    plate_image_path: str | None = Field(default=None, serialization_alias="plateImagePath")
    zone_id: int | None = Field(default=None, serialization_alias="zoneId")
    status: str
    detection_time: datetime = Field(serialization_alias="detectionTime")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class EvidenceCaptureResponse(BaseModel):
    detection: DetectionResponse
    evidence_directory: str = Field(serialization_alias="evidenceDirectory")
    frame_path: str = Field(serialization_alias="framePath")
    vehicle_image_path: str | None = Field(default=None, serialization_alias="vehicleImagePath")
    plate_image_path: str | None = Field(default=None, serialization_alias="plateImagePath")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
