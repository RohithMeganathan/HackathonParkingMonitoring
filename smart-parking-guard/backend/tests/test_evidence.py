"""Evidence storage unit and API tests."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from app.services.evidence_service import EvidenceService


@pytest.fixture()
def evidence_client(client: TestClient, tmp_path, monkeypatch) -> TestClient:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    evidence = tmp_path / "evidence"
    images.mkdir()
    videos.mkdir()
    evidence.mkdir()

    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    frame[:] = (40, 60, 90)
    cv2.rectangle(frame, (40, 50), (200, 180), (0, 180, 255), -1)
    cv2.rectangle(frame, (70, 140), (150, 170), (255, 255, 255), -1)
    cv2.imwrite(str(images / "scene.jpg"), frame)

    monkeypatch.setenv("EVIDENCE_STORAGE_DIR", str(evidence))
    from app.core.config import get_settings

    get_settings.cache_clear()

    camera = DemoCameraService(str(images), str(videos))
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    yield client

    camera_manager.stop()
    get_settings.cache_clear()


def test_evidence_service_writes_structured_files(tmp_path: Path) -> None:
    service = EvidenceService(storage_dir=str(tmp_path / "evidence"))
    frame = np.zeros((100, 120, 3), dtype=np.uint8)
    frame[:] = (10, 20, 30)
    paths = service.save_evidence(
        frame,
        plate_number="tn 01 ab 1234",
        vehicle_bbox=(10, 10, 80, 70),
        plate_bbox=(20, 40, 60, 55),
    )
    assert Path(paths.frame_path).exists()
    assert Path(paths.vehicle_image_path).exists()
    assert Path(paths.plate_image_path).exists()
    assert "TN01AB1234" in Path(paths.frame_path).name
    # YYYY/MM/DD structure
    rel = Path(paths.relative_frame_path)
    assert len(rel.parts) >= 4


def test_capture_evidence_api(evidence_client: TestClient) -> None:
    response = evidence_client.post(
        "/api/evidence/capture",
        json={
            "plateNumber": "TN01AB1234",
            "vehicleConfidence": 0.91,
            "ocrConfidence": 0.84,
            "vehicleBbox": {"x1": 40, "y1": 50, "x2": 200, "y2": 180},
            "plateBbox": {"x1": 70, "y1": 140, "x2": 150, "y2": 170},
            "status": "unauthorized",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["detection"]["plateNumber"] == "TN01AB1234"
    assert body["detection"]["status"] == "unauthorized"
    assert body["detection"]["imagePath"]
    assert body["detection"]["vehicleImagePath"]
    assert body["detection"]["plateImagePath"]

    listed = evidence_client.get("/api/detections")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == body["detection"]["id"]

    fetched = evidence_client.get(f"/api/detections/{body['detection']['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["vehicleImagePath"] == body["detection"]["vehicleImagePath"]
