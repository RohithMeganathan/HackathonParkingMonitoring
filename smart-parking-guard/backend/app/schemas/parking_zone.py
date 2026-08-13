"""Parking zone schemas."""

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


PointPair = Annotated[list[float], Field(min_length=2, max_length=2)]


class ZonePoint(BaseModel):
    x: float
    y: float


def _coords_from_polygon(polygon: list[Any]) -> list[list[float]]:
    coords: list[list[float]] = []
    for point in polygon:
        if isinstance(point, dict):
            coords.append([float(point["x"]), float(point["y"])])
        elif hasattr(point, "x") and hasattr(point, "y"):
            coords.append([float(point.x), float(point.y)])
        else:
            raise ValueError("Polygon points must be {x, y} objects")
    return coords


def _normalize_coordinates(value: list[list[float]]) -> list[list[float]]:
    cleaned: list[list[float]] = []
    for point in value:
        if len(point) != 2:
            raise ValueError("Each coordinate must be [x, y]")
        cleaned.append([float(point[0]), float(point[1])])
    if len(cleaned) < 3:
        raise ValueError("Polygon requires at least 3 points")
    return cleaned


class ParkingZoneBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    camera_id: str | None = Field(default=None, alias="cameraId", max_length=64)
    coordinates: list[PointPair] | None = Field(
        default=None,
        min_length=3,
        description="Polygon vertices as [[x,y], ...] in frame pixel coordinates",
    )
    polygon: list[ZonePoint] | None = Field(
        default=None,
        description="Mobile-friendly polygon vertices [{x,y}, ...]",
    )
    active: bool = True

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _polygon_to_coordinates(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        coords = data.get("coordinates")
        polygon = data.get("polygon")
        if (coords is None or coords == []) and polygon:
            data = {**data, "coordinates": _coords_from_polygon(polygon)}
        return data

    @field_validator("coordinates")
    @classmethod
    def _validate_coordinates(cls, value: list[list[float]] | None) -> list[list[float]] | None:
        if value is None:
            return None
        return _normalize_coordinates(value)

    @model_validator(mode="after")
    def _require_coordinates(self) -> "ParkingZoneBase":
        if self.coordinates is None:
            raise ValueError("coordinates or polygon is required")
        return self


class ParkingZoneCreate(ParkingZoneBase):
    """Create reserved parking zone."""


class ParkingZoneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    camera_id: str | None = Field(default=None, alias="cameraId", max_length=64)
    coordinates: list[PointPair] | None = Field(default=None, min_length=3)
    polygon: list[ZonePoint] | None = None
    active: bool | None = None

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _polygon_to_coordinates(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        coords = data.get("coordinates")
        polygon = data.get("polygon")
        if (coords is None or coords == []) and polygon:
            data = {**data, "coordinates": _coords_from_polygon(polygon)}
        return data

    @field_validator("coordinates")
    @classmethod
    def _validate_coordinates(cls, value: list[list[float]] | None) -> list[list[float]] | None:
        if value is None:
            return None
        return _normalize_coordinates(value)


class ParkingZoneResponse(BaseModel):
    id: int
    name: str
    camera_id: str | None = Field(serialization_alias="cameraId")
    camera_name: str = Field(serialization_alias="cameraName")
    coordinates: list[list[float]]
    polygon: list[ZonePoint]
    active: bool
    created_at: datetime = Field(serialization_alias="createdAt")
    updated_at: datetime = Field(serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    @classmethod
    def from_orm_zone(cls, zone) -> "ParkingZoneResponse":
        coords = zone.coordinates or []
        polygon = [ZonePoint(x=float(p[0]), y=float(p[1])) for p in coords]
        camera_id = zone.camera_id or "primary"
        return cls(
            id=zone.id,
            name=zone.name,
            camera_id=zone.camera_id,
            camera_name="Primary Camera" if camera_id in (None, "", "primary", "demo-camera") else camera_id,
            coordinates=[[float(p[0]), float(p[1])] for p in coords],
            polygon=polygon,
            active=zone.active,
            created_at=zone.created_at,
            updated_at=zone.updated_at,
        )


class ZoneMembershipResult(BaseModel):
    inside: bool
    zone_id: int | None = Field(default=None, serialization_alias="zoneId")
    zone_name: str | None = Field(default=None, serialization_alias="zoneName")
    point: ZonePoint

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
