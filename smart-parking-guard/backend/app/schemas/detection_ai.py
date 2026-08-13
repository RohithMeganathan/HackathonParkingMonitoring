"""Vehicle YOLO detection API schemas."""

from pydantic import BaseModel, ConfigDict, Field


class BoundingBox(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int


class Point(BaseModel):
    x: float
    y: float


class VehicleDetectionItem(BaseModel):
    class_name: str = Field(serialization_alias="className")
    confidence: float
    bbox: BoundingBox
    center: Point

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class VehicleDetectResponse(BaseModel):
    count: int
    detections: list[VehicleDetectionItem]
    frame_width: int = Field(serialization_alias="frameWidth")
    frame_height: int = Field(serialization_alias="frameHeight")
    model_ready: bool = Field(serialization_alias="modelReady")
    annotated_image_base64: str | None = Field(
        default=None,
        serialization_alias="annotatedImageBase64",
    )

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class VehicleDetectorStatus(BaseModel):
    ready: bool
    model_path: str = Field(serialization_alias="modelPath")
    confidence_threshold: float = Field(serialization_alias="confidenceThreshold")
    error: str | None = None
    vehicle_classes: list[str] = Field(serialization_alias="vehicleClasses")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class PlateDetectionItem(BaseModel):
    class_name: str = Field(serialization_alias="className")
    confidence: float
    bbox: BoundingBox
    center: Point

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class PlateDetectResponse(BaseModel):
    count: int
    detections: list[PlateDetectionItem]
    vehicle_count: int = Field(serialization_alias="vehicleCount")
    vehicles_in_zone: int = Field(default=0, serialization_alias="vehiclesInZone")
    used_vehicle_rois: bool = Field(serialization_alias="usedVehicleRois")
    zones_enforced: bool = Field(default=False, serialization_alias="zonesEnforced")
    active_zone_count: int = Field(default=0, serialization_alias="activeZoneCount")
    zone_membership: list[dict] = Field(default_factory=list, serialization_alias="zoneMembership")
    frame_width: int = Field(serialization_alias="frameWidth")
    frame_height: int = Field(serialization_alias="frameHeight")
    model_ready: bool = Field(serialization_alias="modelReady")
    annotated_image_base64: str | None = Field(
        default=None,
        serialization_alias="annotatedImageBase64",
    )

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class PlateDetectorStatus(BaseModel):
    ready: bool
    model_path: str = Field(serialization_alias="modelPath")
    confidence_threshold: float = Field(serialization_alias="confidenceThreshold")
    error: str | None = None
    class_name: str = Field(default="license_plate", serialization_alias="className")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class OCRStatus(BaseModel):
    ready: bool
    engine: str = "easyocr"
    languages: list[str] = Field(default_factory=lambda: ["en"])
    confidence_threshold: float = Field(serialization_alias="confidenceThreshold")
    error: str | None = None
    lazy: bool = True

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class OCRReading(BaseModel):
    plate_text: str = Field(serialization_alias="plateText")
    normalized_text: str = Field(serialization_alias="normalizedText")
    ocr_confidence: float = Field(serialization_alias="ocrConfidence")
    raw_text: str = Field(default="", serialization_alias="rawText")
    plate_confidence: float | None = Field(default=None, serialization_alias="plateConfidence")
    bbox: BoundingBox | None = None
    plate_image_base64: str | None = Field(default=None, serialization_alias="plateImageBase64")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class OCRReadResponse(BaseModel):
    count: int
    readings: list[OCRReading]
    best: OCRReading | None = None
    ocr_threshold: float = Field(serialization_alias="ocrThreshold")
    frame_width: int = Field(serialization_alias="frameWidth")
    frame_height: int = Field(serialization_alias="frameHeight")
    model_ready: bool = Field(serialization_alias="modelReady")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
