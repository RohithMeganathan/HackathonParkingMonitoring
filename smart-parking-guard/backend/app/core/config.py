"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central configuration. Secrets must come from env / .env — never hardcode."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Smart Parking Guard", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    api_prefix: str = Field(default="/api", alias="API_PREFIX")

    database_url: str = Field(
        default="sqlite:///./smart_parking_guard.db",
        alias="DATABASE_URL",
    )

    jwt_secret: str = Field(default="change-me-to-a-long-random-secret", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=1440, alias="JWT_EXPIRE_MINUTES")

    admin_email: str = Field(default="admin@smartparking.guard", alias="ADMIN_EMAIL")
    admin_password: str = Field(default="admin123", alias="ADMIN_PASSWORD")
    admin_name: str = Field(default="Security Admin", alias="ADMIN_NAME")

    camera_type: str = Field(default="demo", alias="CAMERA_TYPE")
    camera_url: str = Field(default="", alias="CAMERA_URL")
    camera_username: str = Field(default="", alias="CAMERA_USERNAME")
    camera_password: str = Field(default="", alias="CAMERA_PASSWORD")

    yolo_model_path: str = Field(default="../models/yolo11n.pt", alias="YOLO_MODEL_PATH")
    license_plate_model_path: str = Field(
        default="../models/license_plate.pt",
        alias="LICENSE_PLATE_MODEL_PATH",
    )

    detection_cooldown_seconds: int = Field(default=60, alias="DETECTION_COOLDOWN_SECONDS")
    vehicle_confidence_threshold: float = Field(
        default=0.45,
        alias="VEHICLE_CONFIDENCE_THRESHOLD",
    )
    ocr_confidence_threshold: float = Field(default=0.40, alias="OCR_CONFIDENCE_THRESHOLD")
    license_plate_confidence_threshold: float = Field(
        default=0.25,
        alias="LICENSE_PLATE_CONFIDENCE_THRESHOLD",
    )

    demo_images_dir: str = Field(default="../demo/images", alias="DEMO_IMAGES_DIR")
    demo_videos_dir: str = Field(default="../demo/videos", alias="DEMO_VIDEOS_DIR")
    evidence_storage_dir: str = Field(
        default="../storage/evidence",
        alias="EVIDENCE_STORAGE_DIR",
    )

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    live_monitoring_enabled: bool = Field(default=True, alias="LIVE_MONITORING_ENABLED")
    live_monitoring_always: bool = Field(default=False, alias="LIVE_MONITORING_ALWAYS")
    live_interval_seconds: float = Field(default=3.0, alias="LIVE_INTERVAL_SECONDS")

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_mssql(self) -> bool:
        return self.database_url.startswith("mssql")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
