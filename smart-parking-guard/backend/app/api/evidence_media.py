"""Stream images/videos from media_files SQL BLOB columns."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.media_repository import MediaRepository

router = APIRouter(tags=["evidence-media"])


def _parse_media_id(raw: str) -> int:
    token = raw.split("?", 1)[0].strip()
    if not token.isdigit():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    return int(token)


@router.get("/evidence/media/{media_ref}")
def stream_evidence_media(media_ref: str, db: Session = Depends(get_db)) -> Response:
    """
    Stream JPEG/PNG/video bytes from media_files for mobile Image components.

    DB detections store media IDs; clients request /api/evidence/media/{id}.
    """
    media_id = _parse_media_id(media_ref)
    media = MediaRepository(db).get_by_id(media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    return Response(content=media.data, media_type=media.content_type)
