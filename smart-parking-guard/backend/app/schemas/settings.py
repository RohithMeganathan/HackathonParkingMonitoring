"""Settings API schemas (safe for mobile — no camera password)."""

from pydantic import BaseModel, ConfigDict, Field


class SettingsResponse(BaseModel):
    app_name: str = Field(serialization_alias="appName")
    app_env: str = Field(serialization_alias="appEnv")
    camera_type: str = Field(serialization_alias="cameraType")
    camera_url: str = Field(serialization_alias="cameraUrl")
    camera_username: str = Field(serialization_alias="cameraUsername")
    has_camera_password: bool = Field(serialization_alias="hasCameraPassword")
    vehicle_confidence_threshold: float = Field(serialization_alias="vehicleConfidenceThreshold")
    ocr_confidence_threshold: float = Field(serialization_alias="ocrConfidenceThreshold")
    license_plate_confidence_threshold: float = Field(
        serialization_alias="licensePlateConfidenceThreshold"
    )
    detection_cooldown_seconds: int = Field(serialization_alias="detectionCooldownSeconds")
    live_monitoring_enabled: bool = Field(serialization_alias="liveMonitoringEnabled")
    live_interval_seconds: float = Field(serialization_alias="liveIntervalSeconds")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class SettingsUpdateRequest(BaseModel):
    camera_type: str | None = Field(default=None, alias="cameraType")
    camera_url: str | None = Field(default=None, alias="cameraUrl")
    camera_username: str | None = Field(default=None, alias="cameraUsername")
    # Optional write-only; never returned by GET.
    camera_password: str | None = Field(default=None, alias="cameraPassword")
    vehicle_confidence_threshold: float | None = Field(
        default=None,
        alias="vehicleConfidenceThreshold",
        ge=0.1,
        le=0.99,
    )
    ocr_confidence_threshold: float | None = Field(
        default=None,
        alias="ocrConfidenceThreshold",
        ge=0.1,
        le=0.99,
    )
    license_plate_confidence_threshold: float | None = Field(
        default=None,
        alias="licensePlateConfidenceThreshold",
        ge=0.1,
        le=0.99,
    )
    detection_cooldown_seconds: int | None = Field(
        default=None,
        alias="detectionCooldownSeconds",
        ge=5,
        le=600,
    )
    live_monitoring_enabled: bool | None = Field(default=None, alias="liveMonitoringEnabled")
    live_interval_seconds: float | None = Field(
        default=None,
        alias="liveIntervalSeconds",
        ge=1,
        le=60,
    )

    model_config = ConfigDict(populate_by_name=True)
