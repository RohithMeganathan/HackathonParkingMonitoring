"""Camera API endpoint tests."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.database.session import get_db
from app.main import app


@pytest.fixture()
def demo_camera_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    db_session: Session,
) -> TestClient:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    images.mkdir()
    videos.mkdir()
    frame = np.zeros((80, 100, 3), dtype=np.uint8)
    frame[:] = (10, 10, 200)
    cv2.imwrite(str(images / "cam.jpg"), frame)

    monkeypatch.setenv("CAMERA_TYPE", "demo")
    monkeypatch.setenv("DEMO_IMAGES_DIR", str(images))
    monkeypatch.setenv("DEMO_VIDEOS_DIR", str(videos))
    get_settings.cache_clear()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        # Ensure manager uses the monkeypatched demo dirs (lifespan already started).
        camera_manager.start(get_settings())
        yield test_client
    app.dependency_overrides.clear()
    camera_manager.stop()
    get_settings.cache_clear()


def test_camera_status(demo_camera_client: TestClient) -> None:
    response = demo_camera_client.get("/api/camera/status")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload, list)
    assert len(payload) == 1
    assert payload[0]["cameraType"] == "demo"
    assert payload[0]["status"] == "online"
    assert payload[0]["available"] is True


def test_camera_test(demo_camera_client: TestClient) -> None:
    response = demo_camera_client.post("/api/camera/test", json={"cameraId": "demo-camera"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["frameCaptured"] is True
    assert body["frameWidth"] == 100
    assert body["frameHeight"] == 80
