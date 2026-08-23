"""Store and retrieve images/videos in the media_files SQL table."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.media_file import MediaFile
from app.repositories.media_repository import MediaRepository

logger = get_logger(__name__)


class MediaService:
    """Persist binary media in SQL BLOB columns."""

    def __init__(self, db: Session) -> None:
        self.repo = MediaRepository(db)

    def save_image(
        self,
        data: bytes,
        *,
        category: str,
        file_name: str | None = None,
        content_type: str = "image/jpeg",
    ) -> MediaFile:
        media = MediaFile(
            category=category,
            media_type="image",
            content_type=content_type,
            file_name=file_name,
            data=data,
        )
        created = self.repo.create(media)
        logger.debug("Saved image media id=%s category=%s", created.id, category)
        return created

    def save_video(
        self,
        data: bytes,
        *,
        category: str,
        file_name: str | None = None,
        content_type: str = "video/mp4",
    ) -> MediaFile:
        media = MediaFile(
            category=category,
            media_type="video",
            content_type=content_type,
            file_name=file_name,
            data=data,
        )
        created = self.repo.create(media)
        logger.debug("Saved video media id=%s category=%s", created.id, category)
        return created

    def upsert_live_image(self, data: bytes, *, file_name: str = "latest_frame.jpg") -> MediaFile:
        return self.repo.upsert_live_image(
            data=data,
            content_type="image/jpeg",
            file_name=file_name,
        )

    def get(self, media_id: int) -> MediaFile | None:
        return self.repo.get_by_id(media_id)

    def list_demo_images(self) -> list[MediaFile]:
        return self.repo.list_by_category("demo", media_type="image")

    def list_demo_videos(self) -> list[MediaFile]:
        return self.repo.list_by_category("demo", media_type="video")
