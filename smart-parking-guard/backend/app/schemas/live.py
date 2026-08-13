"""Live monitoring API schemas."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LiveStatusResponse(BaseModel):
    running: bool
    enabled: bool
    always: bool
    interval_seconds: float = Field(serialization_alias="intervalSeconds")
    clients: int
    cycles: int
    last_result: dict[str, Any] | None = Field(default=None, serialization_alias="lastResult")
    last_error: str | None = Field(default=None, serialization_alias="lastError")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class LiveProcessResponse(BaseModel):
    ok: bool
    message: str
    plate_number: str | None = Field(default=None, serialization_alias="plateNumber")
    authorized: bool | None = None
    alert_created: bool = Field(default=False, serialization_alias="alertCreated")
    vehicles_found: int = Field(default=0, serialization_alias="vehiclesFound")
    image_url: str | None = Field(default=None, serialization_alias="imageUrl")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
