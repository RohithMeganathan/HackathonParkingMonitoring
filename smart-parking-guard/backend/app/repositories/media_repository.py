"""Media file persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.media_file import MediaFile


class MediaRepository:
    """Data-access layer for media_files table."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, media_id: int) -> MediaFile | None:
        return self.db.get(MediaFile, media_id)

    def list_by_category(self, category: str, *, media_type: str | None = None) -> list[MediaFile]:
        stmt = select(MediaFile).where(MediaFile.category == category)
        if media_type is not None:
            stmt = stmt.where(MediaFile.media_type == media_type)
        return list(self.db.scalars(stmt.order_by(MediaFile.id)).all())

    def get_live_image(self) -> MediaFile | None:
        stmt = (
            select(MediaFile)
            .where(MediaFile.category == "live", MediaFile.media_type == "image")
            .order_by(MediaFile.id.desc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def create(self, media: MediaFile) -> MediaFile:
        self.db.add(media)
        self.db.commit()
        self.db.refresh(media)
        return media

    def upsert_live_image(self, *, data: bytes, content_type: str, file_name: str) -> MediaFile:
        existing = self.get_live_image()
        if existing is not None:
            existing.data = data
            existing.content_type = content_type
            existing.file_name = file_name
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return existing
        media = MediaFile(
            category="live",
            media_type="image",
            content_type=content_type,
            file_name=file_name,
            data=data,
        )
        return self.create(media)
