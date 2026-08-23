"""License-plate AI API tests (mocked detectors for speed)."""

from pathlib import Path

from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.manager import license_plate_detector_manager, vehicle_detector_manager
from app.ai.types import PlateDetection, VehicleDetection
from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from tests.helpers import seed_demo_camera_media


@pytest.fixture()
def plate_ai_client(client: TestClient, db_session: Session) -> TestClient:
    seed_demo_camera_media(db_session, color=(40, 40, 40))

    camera = DemoCameraService(db=db_session)
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    vehicle_mock = MagicMock()
    vehicle_mock.is_ready = True
    vehicle_mock.detect.return_value = [
        VehicleDetection(class_name="car", confidence=0.9, bbox=(10, 10, 100, 90))
    ]
    vehicle_detector_manager._detector = vehicle_mock
    vehicle_detector_manager._error = None

    plate_mock = MagicMock()
    plate_mock.is_ready = True
    plate_mock.model_path = Path("license_plate.pt")
    plate_mock.confidence_threshold = 0.25
    plate_mock.load_error = None
    plate_mock.detect_in_roi.return_value = [
        PlateDetection(confidence=0.84, bbox=(30, 50, 80, 70))
    ]
    license_plate_detector_manager._detector = plate_mock
    license_plate_detector_manager._error = None

    yield client

    license_plate_detector_manager.stop()
    vehicle_detector_manager.stop()
    camera_manager.stop()


def test_plate_detector_status(plate_ai_client: TestClient) -> None:
    response = plate_ai_client.get("/api/ai/plates/status")
    assert response.status_code == 200
    body = response.json()
    assert body["ready"] is True
    assert body["className"] == "license_plate"


def test_detect_plates_endpoint(plate_ai_client: TestClient) -> None:
    response = plate_ai_client.post(
        "/api/ai/plates/detect",
        params={"includeAnnotated": "false", "useVehicleRois": "true"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["vehicleCount"] == 1
    assert body["usedVehicleRois"] is True
    assert body["detections"][0]["confidence"] == pytest.approx(0.84)


def test_plate_detect_reports_missing_model(client: TestClient, db_session: Session, tmp_path, monkeypatch) -> None:
    seed_demo_camera_media(db_session)
    monkeypatch.setenv("LICENSE_PLATE_MODEL_PATH", str(tmp_path / "nope.pt"))
    from app.core.config import get_settings

    get_settings.cache_clear()
    license_plate_detector_manager.stop()
    license_plate_detector_manager.start(get_settings())
    camera = DemoCameraService(db=db_session)
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    response = client.post("/api/ai/plates/detect", params={"includeAnnotated": "false"})
    assert response.status_code == 503
    assert "Fake plate detections are never generated" in response.json()["detail"]

    license_plate_detector_manager.stop()
    camera_manager.stop()
    get_settings.cache_clear()
