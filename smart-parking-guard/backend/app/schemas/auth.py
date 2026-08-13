"""Auth request/response schemas for the mobile app."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class AuthUser(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str = "admin"

    model_config = ConfigDict(serialize_by_alias=True)


class LoginResponse(BaseModel):
    token: str
    refresh_token: str | None = Field(default=None, serialization_alias="refreshToken")
    user: AuthUser

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)
