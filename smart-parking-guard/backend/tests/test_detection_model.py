"""Detection model persistence smoke test."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.detection import Detection
from app.services.media_service import MediaService


def test_detection_model_persists(db_session: Session) -> None:
    media = MediaService(db_session)
    frame = media.save_image(b"frame-bytes", category="evidence", file_name="frame.jpg")
    vehicle = media.save_image(b"vehicle-bytes", category="evidence", file_name="vehicle.jpg")
    plate = media.save_image(b"plate-bytes", category="evidence", file_name="plate.jpg")

    detection = Detection(
        plate_number="TN01AB1234",
        vehicle_confidence=0.91,
        ocr_confidence=0.88,
        image_media_id=frame.id,
        vehicle_media_id=vehicle.id,
        plate_media_id=plate.id,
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
    assert detection.image_path == str(frame.id)
