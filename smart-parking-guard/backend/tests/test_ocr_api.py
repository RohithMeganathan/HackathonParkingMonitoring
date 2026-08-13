"""OCR API tests with mocked EasyOCR."""

from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.ai.manager import ocr_service_manager
from app.ai.ocr_service import OCRResult
from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager


@pytest.fixture()
def ocr_client(client: TestClient, tmp_path) -> TestClient:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    images.mkdir()
    videos.mkdir()
    frame = np.full((80, 240, 3), 220, dtype=np.uint8)
    cv2.putText(frame, "TN01AB1234", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.imwrite(str(images / "plate.jpg"), frame)

    camera = DemoCameraService(str(images), str(videos))
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    mock = MagicMock()
    mock.is_ready = True
    mock.confidence_threshold = 0.4
    mock.load_error = None
    mock.read_plate.return_value = OCRResult(
        plate_text="TN 01 AB 1234",
        normalized_text="TN01AB1234",
        confidence=0.92,
        raw_text="TN 01 AB 1234",
    )
    ocr_service_manager._service = mock
    ocr_service_manager._error = None

    # Force full-frame OCR path (no plate detector needed).
    from app.ai.manager import license_plate_detector_manager

    license_plate_detector_manager._detector = None
    license_plate_detector_manager._error = "disabled for test"

    yield client

    ocr_service_manager.stop()
    camera_manager.stop()


def test_ocr_status(ocr_client: TestClient) -> None:
    response = ocr_client.get("/api/ai/ocr/status")
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "easyocr"
    assert body["ready"] is True  # fixture injects a ready mock


def test_ocr_read_endpoint(ocr_client: TestClient) -> None:
    response = ocr_client.post("/api/ai/ocr/read", params={"useVehicleRois": "false"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] >= 1
    assert body["best"]["normalizedText"] == "TN01AB1234"
    assert body["best"]["ocrConfidence"] == pytest.approx(0.92)
