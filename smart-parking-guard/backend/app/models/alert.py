"""Alert ORM model."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Alert(Base):
    """Unauthorized vehicle alert (evidence image stored in media_files)."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    detection_id: Mapped[int] = mapped_column(ForeignKey("detections.id"), nullable=False, index=True)
    plate_number: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    image_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_files.id"),
        nullable=True,
    )
    alert_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="active",
        index=True,
    )
    acknowledged_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sighting_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @property
    def image_path(self) -> str | None:
        return str(self.image_media_id) if self.image_media_id is not None else None
