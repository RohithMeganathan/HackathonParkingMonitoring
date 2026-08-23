"""LicensePlateDetector unit and integration tests."""

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.ai.errors import ModelNotAvailableError
from app.ai.license_plate_detector import LicensePlateDetector
from app.ai.types import PlateDetection


def test_missing_plate_model_raises_clear_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing_plate.pt"
    detector = LicensePlateDetector(str(missing))
    with pytest.raises(ModelNotAvailableError) as exc:
        detector.load()
    message = str(exc.value)
    assert "license_plate.pt" in message or "LICENSE_PLATE_MODEL_PATH" in message
    assert "Fake plate detections are never generated" in message
    assert str(missing) in message


def test_plate_detection_dataclass() -> None:
    det = PlateDetection(confidence=0.87, bbox=(5, 10, 105, 40))
    assert det.class_name == "license_plate"
    assert det.center == (55.0, 25.0)


def test_detect_parses_mock_plate_boxes() -> None:
    detector = LicensePlateDetector("unused.pt", confidence_threshold=0.2)
    box = MagicMock()
    box.cls = [MagicMock(item=lambda: 0)]
    box.conf = [MagicMock(item=lambda: 0.81)]
    box.xyxy = [MagicMock(tolist=lambda: [12.2, 18.8, 90.1, 44.9])]

    result = MagicMock()
    result.boxes = [box]
    detector._model = MagicMock()
    detector._model.names = {0: "license_plate"}
    detector._model.predict.return_value = [result]

    frame = np.zeros((500, 500, 3), dtype=np.uint8)
    detections = detector.detect(frame)
    assert len(detections) == 1
    assert detections[0].confidence == pytest.approx(0.81)
    assert detections[0].bbox == (12, 18, 90, 44)
    detector._model.predict.assert_called_once()
    predict_kwargs = detector._model.predict.call_args.kwargs
    assert predict_kwargs["conf"] == 0.15


def test_detect_in_roi_maps_coordinates() -> None:
    detector = LicensePlateDetector("unused.pt", confidence_threshold=0.2)
    detector.detect = MagicMock(  # type: ignore[method-assign]
        return_value=[PlateDetection(confidence=0.9, bbox=(2, 3, 20, 15))]
    )
    frame = np.zeros((200, 300, 3), dtype=np.uint8)
    mapped = detector.detect_in_roi(frame, (50, 60, 150, 140), padding=0.0)
    assert mapped[0].bbox == (52, 63, 70, 75)


@pytest.mark.integration
def test_real_plate_model_on_blank_frame() -> None:
    """Real inference — blank frame must yield zero plates, never fakes."""
    pytest.importorskip("ultralytics")
    model_path = Path(__file__).resolve().parents[2] / "models" / "license_plate.pt"
    if not model_path.exists():
        pytest.skip(f"Plate model not installed at {model_path}")

    detector = LicensePlateDetector(str(model_path), confidence_threshold=0.25, device="cpu")
    detector.load()
    detections = detector.detect(np.zeros((320, 320, 3), dtype=np.uint8))
    assert detections == []
