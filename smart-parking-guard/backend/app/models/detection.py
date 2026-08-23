"""Detection ORM model."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Detection(Base):
    """Single AI pipeline detection record (evidence stored in media_files)."""

    __tablename__ = "detections"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    plate_number: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    vehicle_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ocr_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    image_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_files.id"),
        nullable=True,
    )
    vehicle_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_files.id"),
        nullable=True,
    )
    plate_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_files.id"),
        nullable=True,
    )
    zone_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown", index=True)
    detection_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        index=True,
    )

    @property
    def image_path(self) -> str | None:
        return str(self.image_media_id) if self.image_media_id is not None else None

    @property
    def vehicle_image_path(self) -> str | None:
        return str(self.vehicle_media_id) if self.vehicle_media_id is not None else None

    @property
    def plate_image_path(self) -> str | None:
        return str(self.plate_media_id) if self.plate_media_id is not None else None
