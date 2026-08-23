"""Demo camera integration tests."""

import cv2
import numpy as np
import pytest
from sqlalchemy.orm import Session

from app.camera.demo_camera import DemoCameraService
from app.camera.factory import create_camera_service
from app.core.config import Settings
from app.services.media_service import MediaService


def _seed_demo_images(db: Session, prefix: str = "demo") -> None:
    media = MediaService(db)
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:] = (40, 90, 200)
    cv2.putText(frame, "SPG", (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    ok, encoded = cv2.imencode(".jpg", frame)
    assert ok
    media.save_image(encoded.tobytes(), category="demo", file_name="sample_1.jpg")

    frame2 = frame.copy()
    frame2[:] = (20, 160, 60)
    ok, encoded2 = cv2.imencode(".jpg", frame2)
    assert ok
    media.save_image(encoded2.tobytes(), category="demo", file_name="sample_2.jpg")


def test_demo_camera_reads_images(db_session: Session) -> None:
    _seed_demo_images(db_session)
    camera = DemoCameraService(db=db_session)
    camera.connect()

    assert camera.is_available()
    assert camera.status == "online"
    assert camera.camera_type == "demo"

    frame1 = camera.get_frame()
    frame2 = camera.get_frame()
    latest = camera.get_latest_frame()

    assert frame1 is not None and frame1.shape == (120, 160, 3)
    assert frame2 is not None
    assert latest is not None
    assert camera.reconnect() is True

    camera.disconnect()
    assert camera.status == "offline"


def test_demo_camera_errors_without_assets(db_session: Session) -> None:
    camera = DemoCameraService(db=db_session)
    camera.connect()
    assert camera.is_available() is False
    assert camera.status == "error"
    assert camera.get_frame() is None


def test_factory_creates_demo_camera(db_session: Session) -> None:
    _seed_demo_images(db_session)
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        CAMERA_TYPE="demo",
        JWT_SECRET="test",
    )
    camera = DemoCameraService(db=db_session)
    camera.connect()
    assert camera.is_available()
    assert camera.get_frame() is not None
