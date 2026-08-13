"""Health check response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Application health payload."""

    status: str = Field(description="Overall service status")
    app_name: str
    environment: str
    version: str
    database: str = Field(description="Database connectivity status")
    timestamp: datetime
