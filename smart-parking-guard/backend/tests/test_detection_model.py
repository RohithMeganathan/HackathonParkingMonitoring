"""Detection model persistence smoke test."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.detection import Detection


def test_detection_model_persists(db_session: Session) -> None:
    detection = Detection(
        plate_number="TN01AB1234",
        vehicle_confidence=0.91,
        ocr_confidence=0.88,
        image_path="storage/evidence/2026/08/12/frame.jpg",
        vehicle_image_path="storage/evidence/2026/08/12/vehicle.jpg",
        plate_image_path="storage/evidence/2026/08/12/plate.jpg",
        zone_id=1,
        status="unauthorized",
        detection_time=datetime.now(timezone.utc),
    )
    db_session.add(detection)
    db_session.commit()
    db_session.refresh(detection)

    assert detection.id is not None
    assert detection.plate_number == "TN01AB1234"
    assert detection.status == "unauthorized"
