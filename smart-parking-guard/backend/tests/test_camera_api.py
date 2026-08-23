"""Camera API endpoint tests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from app.core.config import get_settings
from app.database.session import get_db
from app.main import app
from tests.helpers import seed_demo_camera_media


@pytest.fixture()
def demo_camera_client(
    monkeypatch: pytest.MonkeyPatch,
    db_session: Session,
) -> TestClient:
    seed_demo_camera_media(
        db_session,
        file_name="cam.jpg",
        width=100,
        height=80,
        color=(10, 10, 200),
    )

    monkeypatch.setenv("CAMERA_TYPE", "demo")
    get_settings.cache_clear()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        camera = DemoCameraService(db=db_session)
        camera.connect()
        camera_manager._camera = camera
        camera_manager._init_error = None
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
