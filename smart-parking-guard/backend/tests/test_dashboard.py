"""Dashboard, repeat offenders, and vehicle history."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.detection import Detection


def test_dashboard_summary_shape(client: TestClient) -> None:
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert "systemOnline" in body
    assert "cameraStatus" in body
    assert "vehiclesToday" in body
    assert "authorizedToday" in body
    assert "unauthorizedToday" in body
    assert "activeAlerts" in body
    assert "repeatOffenders" in body
    assert isinstance(body["repeatOffenders"], list)
    assert "latestAlert" in body
    assert "latestDetection" in body


from app.services.media_service import MediaService


def test_dashboard_latest_detection_includes_owner(client: TestClient, db_session: Session) -> None:
    vehicle = client.post(
        "/api/vehicles",
        json={
            "plateNumber": "TN01AB7777",
            "ownerName": "Ada Lovelace",
            "employeeId": "E1",
            "department": "Engineering",
            "vehicleType": "car",
            "authorized": True,
        },
    ).json()

    frame_media = MediaService(db_session).save_image(
        b"demo-frame",
        category="evidence",
        file_name="demo_frame.jpg",
    )

    detection = Detection(
        plate_number=vehicle["plateNumber"],
        vehicle_confidence=0.91,
        ocr_confidence=0.88,
        image_media_id=frame_media.id,
        status="authorized",
        detection_time=datetime.now(timezone.utc),
    )
    db_session.add(detection)
    db_session.commit()

    body = client.get("/api/dashboard").json()
    assert body["latestDetection"] is not None
    assert body["latestDetection"]["plateNumber"] == "TN01AB7777"
    assert body["latestDetection"]["ownerName"] == "Ada Lovelace"
    assert body["latestDetection"]["authorized"] is True
    assert body["vehiclesToday"] >= 1


def test_repeat_offenders(client: TestClient, db_session: Session) -> None:
    now = datetime.now(timezone.utc)
    statuses = ("resolved", "active")
    for status in statuses:
        det = Detection(
            plate_number="TN99ZZ0001",
            vehicle_confidence=0.8,
            ocr_confidence=0.7,
            status="unauthorized",
            detection_time=now,
        )
        db_session.add(det)
        db_session.flush()
        db_session.add(
            Alert(
                detection_id=det.id,
                plate_number="TN99ZZ0001",
                alert_status=status,
                created_at=now,
                resolved_at=now if status == "resolved" else None,
                sighting_count=1,
            )
        )
    db_session.commit()

    dashboard = client.get("/api/dashboard").json()
    plates = [item["plateNumber"] for item in dashboard["repeatOffenders"]]
    assert "TN99ZZ0001" in plates

    listed = client.get("/api/repeat-offenders")
    assert listed.status_code == 200
    assert any(item["plateNumber"] == "TN99ZZ0001" and item["violations"] >= 2 for item in listed.json())


def test_vehicle_history_from_detections(client: TestClient, db_session: Session) -> None:
    created = client.post(
        "/api/vehicles",
        json={
            "plateNumber": "TN09XX9999",
            "ownerName": "History Owner",
            "employeeId": "H1",
            "department": "Security",
            "vehicleType": "car",
            "authorized": True,
        },
    ).json()

    empty = client.get(f"/api/vehicles/{created['id']}/history")
    assert empty.status_code == 200
    assert empty.json() == []

    db_session.add(
        Detection(
            plate_number=created["plateNumber"],
            vehicle_confidence=0.77,
            ocr_confidence=0.66,
            status="unauthorized",
            detection_time=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    history = client.get(f"/api/vehicles/{created['id']}/history").json()
    assert len(history) == 1
    assert history[0]["authorized"] is False
    assert history[0]["confidence"] == 0.77
    assert "zone" in history[0]


def test_evidence_media_proxy(client: TestClient) -> None:
    """Media endpoint returns 404 when the media_files ID does not exist."""
    response = client.get("/api/evidence/media/999999")
    assert response.status_code == 404
