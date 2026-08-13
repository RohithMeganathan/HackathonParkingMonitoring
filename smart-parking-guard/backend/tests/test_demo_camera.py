"""Demo camera integration tests."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.camera.demo_camera import DemoCameraService
from app.camera.factory import create_camera_service
from app.core.config import Settings


@pytest.fixture()
def demo_dirs(tmp_path: Path) -> tuple[Path, Path]:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    images.mkdir()
    videos.mkdir()

    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:] = (40, 90, 200)
    cv2.putText(frame, "SPG", (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    cv2.imwrite(str(images / "sample_1.jpg"), frame)

    frame2 = frame.copy()
    frame2[:] = (20, 160, 60)
    cv2.imwrite(str(images / "sample_2.jpg"), frame2)
    return images, videos


def test_demo_camera_reads_images(demo_dirs: tuple[Path, Path]) -> None:
    images, videos = demo_dirs
    camera = DemoCameraService(str(images), str(videos))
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


def test_demo_camera_errors_without_assets(tmp_path: Path) -> None:
    images = tmp_path / "empty_images"
    videos = tmp_path / "empty_videos"
    images.mkdir()
    videos.mkdir()

    camera = DemoCameraService(str(images), str(videos))
    camera.connect()
    assert camera.is_available() is False
    assert camera.status == "error"
    assert camera.get_frame() is None


def test_factory_creates_demo_camera(demo_dirs: tuple[Path, Path]) -> None:
    images, videos = demo_dirs
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        CAMERA_TYPE="demo",
        DEMO_IMAGES_DIR=str(images),
        DEMO_VIDEOS_DIR=str(videos),
        JWT_SECRET="test",
    )
    camera = create_camera_service(settings)
    camera.connect()
    assert camera.is_available()
    assert camera.get_frame() is not None
