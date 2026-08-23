"""OCR API tests with mocked EasyOCR."""

from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.manager import ocr_service_manager
from app.ai.ocr_service import OCRResult
from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from app.services.media_service import MediaService


@pytest.fixture()
def ocr_client(client: TestClient, db_session: Session) -> TestClient:
    frame = np.full((80, 240, 3), 220, dtype=np.uint8)
    cv2.putText(frame, "TN01AB1234", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    ok, encoded = cv2.imencode(".jpg", frame)
    assert ok
    MediaService(db_session).save_image(
        encoded.tobytes(),
        category="demo",
        file_name="plate.jpg",
    )

    camera = DemoCameraService(db=db_session)
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    mock = MagicMock()
    mock.is_ready = True
    mock.confidence_threshold = 0.4
    mock.load_error = None
    mock.read_plate.return_value = OCRResult(
        plate_text="TN01AB1234",
        normalized_text="TN01AB1234",
        confidence=0.91,
    )

    ocr_service_manager._service = mock
    ocr_service_manager._error = None

    yield client

    camera_manager.stop()
    ocr_service_manager.stop()


def test_ocr_status(ocr_client: TestClient) -> None:
    response = ocr_client.get("/api/ai/ocr/status")
    assert response.status_code == 200
    assert response.json()["ready"] is True


def test_ocr_read_endpoint(ocr_client: TestClient) -> None:
    response = ocr_client.post("/api/ai/ocr/read", params={"includeAnnotated": "false"})
    assert response.status_code == 200
    body = response.json()
    assert body["best"]["normalizedText"] == "TN01AB1234"
    assert body["best"]["ocrConfidence"] == pytest.approx(0.91)
