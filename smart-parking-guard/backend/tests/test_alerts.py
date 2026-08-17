"""Alert cooldown and API tests."""

from datetime import datetime, timedelta, timezone

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.camera.demo_camera import DemoCameraService
from app.camera.manager import camera_manager
from app.models.alert import Alert
from app.models.detection import Detection
from app.repositories.alert_repository import AlertRepository
from app.services.alert_service import AlertService
from app.services.cooldown_service import CooldownService


@pytest.fixture()
def alert_client(client: TestClient, tmp_path, monkeypatch) -> TestClient:
    images = tmp_path / "images"
    videos = tmp_path / "videos"
    evidence = tmp_path / "evidence"
    images.mkdir()
    videos.mkdir()
    evidence.mkdir()
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:] = (30, 30, 30)
    cv2.imwrite(str(images / "f.jpg"), frame)

    monkeypatch.setenv("EVIDENCE_STORAGE_DIR", str(evidence))
    monkeypatch.setenv("DETECTION_COOLDOWN_SECONDS", "60")
    from app.core.config import get_settings

    get_settings.cache_clear()

    camera = DemoCameraService(str(images), str(videos))
    camera.connect()
    camera_manager._camera = camera
    camera_manager._init_error = None

    yield client

    camera_manager.stop()
    get_settings.cache_clear()


def test_cooldown_blocks_second_alert(db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    detection = Detection(
        plate_number="TN01AB1234",
        vehicle_confidence=0.9,
        ocr_confidence=0.8,
        image_path="a.jpg",
        status="unauthorized",
        detection_time=now,
    )
    db_session.add(detection)
    db_session.commit()
    db_session.refresh(detection)

    service = AlertService(db_session)
    first, created, _ = service.create_alert_for_detection(detection, now=now)
    assert created is True and first is not None

    detection2 = Detection(
        plate_number="TN01AB1234",
        vehicle_confidence=0.91,
        ocr_confidence=0.82,
        image_path="b.jpg",
        status="unauthorized",
        detection_time=now + timedelta(seconds=5),
    )
    db_session.add(detection2)
    db_session.commit()
    db_session.refresh(detection2)

    second, created2, remaining = service.create_alert_for_detection(
        detection2,
        now=now + timedelta(seconds=5),
    )
    assert created2 is False
    assert second is not None
    assert second.id == first.id
    assert second.sighting_count == 2
    assert remaining == 0
    assert len(service.list_alerts()) == 1


def test_cooldown_service_direct(db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    alert = Alert(
        detection_id=1,
        plate_number="AA11BB1111",
        image_path="x.jpg",
        alert_status="resolved",
        created_at=now,
        resolved_at=now,
    )
    # Need a detection FK — create one first
    detection = Detection(
        plate_number="AA11BB1111",
        vehicle_confidence=0.5,
        ocr_confidence=0.5,
        status="unauthorized",
        detection_time=now,
    )
    db_session.add(detection)
    db_session.commit()
    db_session.refresh(detection)
    alert.detection_id = detection.id
    db_session.add(alert)
    db_session.commit()

    repo = AlertRepository(db_session)
    cooldown = CooldownService(repo, cooldown_seconds=60)
    active, latest, remaining = cooldown.is_in_cooldown("AA11BB1111", now=now + timedelta(seconds=10))
    assert active is True
    assert latest is not None
    assert remaining == pytest.approx(50.0, abs=1.0)


def test_process_unauthorized_and_ack_resolve(alert_client: TestClient) -> None:
    first = alert_client.post(
        "/api/alerts/process-unauthorized",
        json={
            "plateNumber": "ZZ99YY8888",
            "vehicleConfidence": 0.9,
            "ocrConfidence": 0.85,
            "vehicleBbox": {"x1": 10, "y1": 10, "x2": 80, "y2": 70},
        },
    )
    assert first.status_code == 201
    body = first.json()
    assert body["authorized"] is False
    assert body["alertCreated"] is True
    assert body["alertId"] is not None

    second = alert_client.post(
        "/api/alerts/process-unauthorized",
        json={"plateNumber": "ZZ99YY8888", "vehicleConfidence": 0.91},
    )
    assert second.status_code == 201
    assert second.json()["alertCreated"] is False
    assert second.json()["alertId"] == body["alertId"]
    assert "still present" in second.json()["message"].lower()

    listed = alert_client.get("/api/alerts", params={"status": "active"})
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    alert_body = listed.json()[0]
    alert_id = alert_body["id"]
    assert alert_body["status"] == "active"
    assert alert_body["plateNumber"] == "ZZ99YY8888"
    assert "imageUrl" in alert_body or "imagePath" in alert_body
    assert alert_body["violationsToday"] >= 1

    ack = alert_client.post(
        f"/api/alerts/{alert_id}/acknowledge",
        json={"acknowledgedBy": "guard1"},
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"

    resolved = alert_client.post(f"/api/alerts/{alert_id}/resolve", json={})
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"


def test_same_vehicle_still_present_does_not_create_new_alert(db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    service = AlertService(db_session)
    first_det = Detection(
        plate_number="TNOIAB1234",
        vehicle_confidence=0.9,
        ocr_confidence=0.67,
        image_path="a.jpg",
        status="unauthorized",
        detection_time=now,
    )
    db_session.add(first_det)
    db_session.commit()
    db_session.refresh(first_det)
    first, created, _ = service.create_alert_for_detection(first_det, now=now)
    assert created is True and first is not None

    for minutes in (1, 2):
        later = now + timedelta(minutes=minutes)
        det = Detection(
            plate_number="TNOIAB1234",
            vehicle_confidence=0.9,
            ocr_confidence=0.67,
            image_path=f"m{minutes}.jpg",
            status="unauthorized",
            detection_time=later,
        )
        db_session.add(det)
        db_session.commit()
        db_session.refresh(det)
        alert, created_again, _ = service.create_alert_for_detection(det, now=later)
        assert created_again is False
        assert alert is not None
        assert alert.id == first.id

    listed = service.list_alerts()
    assert len(listed) == 1
    assert listed[0].sighting_count == 3
    last_seen = listed[0].last_seen_at
    assert last_seen is not None
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    assert last_seen == now + timedelta(minutes=2)
    assert service.violations_today("TNOIAB1234", now=now) == 1


def test_new_alert_only_after_resolve_and_cooldown(db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    service = AlertService(db_session)
    service.cooldown._cooldown_override = 60
    first_det = Detection(
        plate_number="KA05MG7788",
        vehicle_confidence=0.9,
        ocr_confidence=0.8,
        image_path="a.jpg",
        status="unauthorized",
        detection_time=now,
    )
    db_session.add(first_det)
    db_session.commit()
    db_session.refresh(first_det)
    first, _, _ = service.create_alert_for_detection(first_det, now=now)
    assert first is not None
    service.resolve(first.id)

    still_in_frame = Detection(
        plate_number="KA05MG7788",
        vehicle_confidence=0.9,
        ocr_confidence=0.8,
        image_path="b.jpg",
        status="unauthorized",
        detection_time=now + timedelta(seconds=10),
    )
    db_session.add(still_in_frame)
    db_session.commit()
    db_session.refresh(still_in_frame)
    suppressed, created, remaining = service.create_alert_for_detection(
        still_in_frame,
        now=now + timedelta(seconds=10),
    )
    assert created is False
    assert suppressed is None
    assert remaining > 0
    assert len(service.list_alerts()) == 1

    returned = Detection(
        plate_number="KA05MG7788",
        vehicle_confidence=0.9,
        ocr_confidence=0.8,
        image_path="c.jpg",
        status="unauthorized",
        detection_time=now + timedelta(seconds=90),
    )
    db_session.add(returned)
    db_session.commit()
    db_session.refresh(returned)
    second, created2, _ = service.create_alert_for_detection(
        returned,
        now=now + timedelta(seconds=90),
    )
    assert created2 is True
    assert second is not None
    assert second.id != first.id
    assert service.violations_today("KA05MG7788", now=now) == 2


def test_collapse_duplicate_open_alerts_for_same_plate(db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    service = AlertService(db_session)
    for offset in (0, 1, 2):
        det = Detection(
            plate_number="TNOIAB1234",
            vehicle_confidence=0.9,
            ocr_confidence=0.67,
            image_path=f"{offset}.jpg",
            status="unauthorized",
            detection_time=now + timedelta(minutes=offset),
        )
        db_session.add(det)
        db_session.flush()
        db_session.add(
            Alert(
                detection_id=det.id,
                plate_number="TNOIAB1234",
                image_path=f"{offset}.jpg",
                alert_status="active",
                created_at=now + timedelta(minutes=offset),
                last_seen_at=now + timedelta(minutes=offset),
                sighting_count=1,
            )
        )
    db_session.commit()

    listed = service.list_alerts(status="active")
    assert len(listed) == 1
    assert listed[0].sighting_count == 3
    assert service.violations_today("TNOIAB1234", now=now) == 1
