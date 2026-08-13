"""Dashboard response schemas (mobile Home screen)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RepeatOffender(BaseModel):
    plate_number: str = Field(serialization_alias="plateNumber")
    violations: int
    owner_name: str | None = Field(default=None, serialization_alias="ownerName")
    last_seen_at: datetime | None = Field(default=None, serialization_alias="lastSeenAt")
    image_url: str | None = Field(default=None, serialization_alias="imageUrl")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class DashboardSummary(BaseModel):
    system_online: bool = Field(serialization_alias="systemOnline")
    camera_status: str = Field(serialization_alias="cameraStatus")
    vehicles_today: int = Field(serialization_alias="vehiclesToday")
    authorized_today: int = Field(serialization_alias="authorizedToday")
    unauthorized_today: int = Field(serialization_alias="unauthorizedToday")
    active_alerts: int = Field(serialization_alias="activeAlerts")
    repeat_offenders: list[RepeatOffender] = Field(
        default_factory=list,
        serialization_alias="repeatOffenders",
    )
    latest_alert: dict[str, Any] | None = Field(default=None, serialization_alias="latestAlert")
    latest_detection: dict[str, Any] | None = Field(
        default=None,
        serialization_alias="latestDetection",
    )

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
