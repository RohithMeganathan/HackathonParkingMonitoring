"""AI vehicle detection API tests (mocked detector for speed)."""

from unittest.mock import MagicMock

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.ai.manager import vehicle_detector_manager
from app.ai.types import VehicleDetection
from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager


@pytest.fixture()
def ai_client(client: TestClient, tmp_path, monkeypatch) -> TestClient:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    images.mkdir()
    videos.mkdir()
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:] = (30, 30, 30)
    import cv2

    cv2.imwrite(str(images / "frame.jpg"), frame)

    camera = DemoCameraService(str(images), str(videos))
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    mock_detector = MagicMock()
    mock_detector.is_ready = True
    mock_detector.model_path = tmp_path / "yolo11n.pt"
    mock_detector.confidence_threshold = 0.45
    mock_detector.load_error = None
    mock_detector.detect.return_value = [
        VehicleDetection(class_name="car", confidence=0.93, bbox=(10, 20, 80, 90))
    ]

    vehicle_detector_manager._detector = mock_detector
    vehicle_detector_manager._error = None

    yield client

    vehicle_detector_manager.stop()
    camera_manager.stop()


def test_vehicle_detector_status(ai_client: TestClient) -> None:
    response = ai_client.get("/api/ai/vehicles/status")
    assert response.status_code == 200
    body = response.json()
    assert body["ready"] is True
    assert "car" in body["vehicleClasses"]


def test_detect_vehicles_endpoint(ai_client: TestClient) -> None:
    response = ai_client.post("/api/ai/vehicles/detect?includeAnnotated=false")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["detections"][0]["className"] == "car"
    assert body["detections"][0]["confidence"] == pytest.approx(0.93)
    assert body["frameWidth"] == 160
    assert body["frameHeight"] == 120
