"""Detection ORM model."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Detection(Base):
    """Single AI pipeline detection record (evidence paths stored as files)."""

    __tablename__ = "detections"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    plate_number: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    vehicle_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ocr_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    vehicle_image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    plate_image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    zone_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown", index=True)
    detection_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        index=True,
    )
