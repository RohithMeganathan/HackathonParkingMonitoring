"""VehicleDetector unit and integration tests."""

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.ai.errors import ModelNotAvailableError
from app.ai.types import VehicleDetection
from app.ai.vehicle_detector import VehicleDetector


def test_missing_model_raises_clear_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing_model.pt"
    detector = VehicleDetector(str(missing), auto_download=False)
    with pytest.raises(ModelNotAvailableError) as exc:
        detector.load()
    assert "Fake detections are never generated" in str(exc.value)
    assert str(missing) in str(exc.value)


def test_detect_rejects_empty_frame() -> None:
    detector = VehicleDetector("yolo11n.pt", auto_download=False)
    detector._model = object()  # bypass load
    with pytest.raises(ValueError):
        detector.detect(np.array([]))


def test_vehicle_detection_dataclass() -> None:
    det = VehicleDetection(class_name="car", confidence=0.91, bbox=(10, 20, 110, 220))
    assert det.center == (60.0, 120.0)
    payload = det.to_dict()
    assert payload["class_name"] == "car"
    assert payload["bbox"]["x1"] == 10


def test_detect_parses_mock_yolo_boxes() -> None:
    detector = VehicleDetector("unused.pt", confidence_threshold=0.4, auto_download=False)

    box_car = MagicMock()
    box_car.cls = [MagicMock(item=lambda: 2)]
    box_car.conf = [MagicMock(item=lambda: 0.88)]
    box_car.xyxy = [MagicMock(tolist=lambda: [1.2, 3.4, 50.6, 70.8])]

    box_person = MagicMock()
    box_person.cls = [MagicMock(item=lambda: 0)]  # person — ignored
    box_person.conf = [MagicMock(item=lambda: 0.99)]
    box_person.xyxy = [MagicMock(tolist=lambda: [0, 0, 10, 10])]

    result = MagicMock()
    result.boxes = [box_car, box_person]
    detector._model = MagicMock()
    detector._model.predict.return_value = [result]

    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    detections = detector.detect(frame)

    assert len(detections) == 1
    assert detections[0].class_name == "car"
    assert detections[0].confidence == pytest.approx(0.88)
    assert detections[0].bbox == (1, 3, 50, 70)
    detector._model.predict.assert_called_once()
    predict_kwargs = detector._model.predict.call_args.kwargs
    assert predict_kwargs["conf"] == 0.20


def test_detect_filters_below_application_threshold() -> None:
    detector = VehicleDetector("unused.pt", confidence_threshold=0.55, auto_download=False)

    box_car = MagicMock()
    box_car.cls = [MagicMock(item=lambda: 2)]
    box_car.conf = [MagicMock(item=lambda: 0.42)]
    box_car.xyxy = [MagicMock(tolist=lambda: [1.0, 2.0, 40.0, 60.0])]

    result = MagicMock()
    result.boxes = [box_car]
    detector._model = MagicMock()
    detector._model.predict.return_value = [result]

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    assert detector.detect(frame) == []


@pytest.mark.integration
def test_real_yolo_inference_on_blank_frame(tmp_path: Path) -> None:
    """Real inference smoke test — blank frame should yield zero vehicles, not fakes."""
    pytest.importorskip("ultralytics")
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    # Use ultralytics auto-download into temp cwd-relative name via detector.
    detector = VehicleDetector(
        str(model_dir / "yolo11n.pt"),
        confidence_threshold=0.5,
        auto_download=True,
        device="cpu",
    )
    detector.load()
    frame = np.zeros((320, 320, 3), dtype=np.uint8)
    detections = detector.detect(frame)
    assert isinstance(detections, list)
    assert detections == []
