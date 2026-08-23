"""Evidence SQL BLOB storage unit and API tests."""

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from app.repositories.media_repository import MediaRepository
from app.services.evidence_service import EvidenceService
from tests.helpers import seed_demo_camera_media


@pytest.fixture()
def evidence_client(client: TestClient, db_session: Session) -> TestClient:
    seed_demo_camera_media(db_session)
    camera = DemoCameraService(db=db_session)
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    yield client

    camera_manager.stop()


def test_evidence_service_saves_to_media_files(db_session: Session) -> None:
    service = EvidenceService(db_session)
    frame = np.zeros((100, 120, 3), dtype=np.uint8)
    frame[:] = (10, 20, 30)
    media_ids = service.save_evidence(
        frame,
        plate_number="tn 01 ab 1234",
        vehicle_bbox=(10, 10, 80, 70),
        plate_bbox=(20, 40, 60, 55),
    )
    repo = MediaRepository(db_session)
    frame_media = repo.get_by_id(media_ids.frame_media_id)
    assert frame_media is not None
    assert frame_media.category == "evidence"
    assert frame_media.data
    assert repo.get_by_id(media_ids.vehicle_media_id) is not None
    assert repo.get_by_id(media_ids.plate_media_id) is not None


def test_capture_evidence_api(evidence_client: TestClient) -> None:
    response = evidence_client.post(
        "/api/evidence/capture",
        json={
            "plateNumber": "TN01AB1234",
            "vehicleConfidence": 0.91,
            "ocrConfidence": 0.84,
            "vehicleBbox": {"x1": 10, "y1": 10, "x2": 140, "y2": 100},
            "plateBbox": {"x1": 30, "y1": 80, "x2": 120, "y2": 110},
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

    media = evidence_client.get(f"/api/evidence/media/{body['detection']['imagePath']}")
    assert media.status_code == 200
    assert media.headers["content-type"] == "image/jpeg"
