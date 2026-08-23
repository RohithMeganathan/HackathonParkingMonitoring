"""Shared media helpers for tests."""

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.models.media_file import MediaFile
from app.services.media_service import MediaService


def seed_demo_camera_media(
    db: Session,
    *,
    file_name: str = "frame.jpg",
    width: int = 160,
    height: int = 120,
    color: tuple[int, int, int] = (30, 30, 30),
) -> MediaFile:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = color
    ok, encoded = cv2.imencode(".jpg", frame)
    assert ok
    return MediaService(db).save_image(
        encoded.tobytes(),
        category="demo",
        file_name=file_name,
    )
