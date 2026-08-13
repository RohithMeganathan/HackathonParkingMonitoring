"""Authorization request/response schemas."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class VehicleCheckRequest(BaseModel):
    plate_number: str = Field(min_length=1, max_length=32, alias="plateNumber")

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("plate_number")
    @classmethod
    def _normalize(cls, value: str) -> str:
        # Keep raw-ish input validation; service also normalizes.
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("plateNumber is required")
        return cleaned


class AuthorizedVehicleInfo(BaseModel):
    id: int
    plate_number: str = Field(serialization_alias="plateNumber")
    owner_name: str = Field(serialization_alias="ownerName")
    employee_id: str = Field(serialization_alias="employeeId")
    department: str
    vehicle_type: str = Field(serialization_alias="vehicleType")
    authorized: bool

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class VehicleCheckResponse(BaseModel):
    plate_number: str = Field(serialization_alias="plateNumber")
    authorized: bool
    known: bool
    reason: str
    vehicle: AuthorizedVehicleInfo | None = None

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
