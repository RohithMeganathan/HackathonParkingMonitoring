"""Vehicle request/response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.plate import normalize_plate_number

VehicleType = Literal["car", "motorcycle", "truck", "bus", "suv", "van", "bike", "other"]


class VehicleBase(BaseModel):
    plate_number: str = Field(min_length=3, max_length=32, alias="plateNumber")
    owner_name: str = Field(min_length=1, max_length=120, alias="ownerName")
    employee_id: str = Field(default="", max_length=64, alias="employeeId")
    department: str = Field(default="", max_length=120)
    vehicle_type: VehicleType = Field(default="car", alias="vehicleType")
    authorized: bool = True

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("plate_number")
    @classmethod
    def _normalize_plate(cls, value: str) -> str:
        normalized = normalize_plate_number(value)
        if len(normalized) < 3:
            raise ValueError("plate_number must contain at least 3 alphanumeric characters")
        return normalized


class VehicleCreate(VehicleBase):
    """Payload for creating a vehicle."""


class VehicleUpdate(BaseModel):
    """Partial update payload."""

    plate_number: str | None = Field(default=None, min_length=3, max_length=32, alias="plateNumber")
    owner_name: str | None = Field(default=None, min_length=1, max_length=120, alias="ownerName")
    employee_id: str | None = Field(default=None, max_length=64, alias="employeeId")
    department: str | None = Field(default=None, max_length=120)
    vehicle_type: VehicleType | None = Field(default=None, alias="vehicleType")
    authorized: bool | None = None

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("plate_number")
    @classmethod
    def _normalize_plate(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_plate_number(value)
        if len(normalized) < 3:
            raise ValueError("plate_number must contain at least 3 alphanumeric characters")
        return normalized


class VehicleResponse(BaseModel):
    id: int
    plate_number: str = Field(serialization_alias="plateNumber")
    owner_name: str = Field(serialization_alias="ownerName")
    employee_id: str = Field(serialization_alias="employeeId")
    department: str
    vehicle_type: str = Field(serialization_alias="vehicleType")
    authorized: bool
    created_at: datetime = Field(serialization_alias="createdAt")
    updated_at: datetime = Field(serialization_alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class VehicleListResponse(BaseModel):
    items: list[VehicleResponse]
    total: int


class VehicleHistoryItem(BaseModel):
    id: str
    timestamp: datetime
    authorized: bool
    zone: str
    confidence: float
    image_url: str | None = Field(default=None, serialization_alias="imageUrl")
    status: str | None = None

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
