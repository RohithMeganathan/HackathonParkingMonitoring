"""Camera API schemas."""

from pydantic import BaseModel, ConfigDict, Field


class CameraStatusItem(BaseModel):
    id: str
    name: str
    location: str = "Reserved Parking"
    status: str
    stream_url: str | None = Field(default=None, serialization_alias="streamUrl")
    last_frame_url: str | None = Field(default=None, serialization_alias="lastFrameUrl")
    last_seen_at: str | None = Field(default=None, serialization_alias="lastSeenAt")
    camera_type: str | None = Field(default=None, serialization_alias="cameraType")
    available: bool = False
    last_error: str | None = Field(default=None, serialization_alias="lastError")
    mode: str | None = None
    has_latest_frame: bool = Field(default=False, serialization_alias="hasLatestFrame")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class CameraTestRequest(BaseModel):
    camera_id: str | None = Field(default=None, alias="cameraId")

    model_config = ConfigDict(populate_by_name=True)


class CameraTestResponse(BaseModel):
    success: bool
    status: str
    message: str
    frame_captured: bool = Field(serialization_alias="frameCaptured")
    frame_width: int | None = Field(default=None, serialization_alias="frameWidth")
    frame_height: int | None = Field(default=None, serialization_alias="frameHeight")
    camera_type: str | None = Field(default=None, serialization_alias="cameraType")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
