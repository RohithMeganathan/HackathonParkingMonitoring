"""OCRService unit and integration tests."""

from pathlib import Path
from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest

from app.ai.ocr_service import OCRService
from app.utils.plate import normalize_plate_number


def _synthetic_plate(text: str = "TN 01 AB 1234") -> np.ndarray:
    image = np.full((80, 320, 3), 230, dtype=np.uint8)
    cv2.rectangle(image, (5, 5), (315, 75), (20, 20, 20), 2)
    cv2.putText(
        image,
        text,
        (20, 55),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1,
        (10, 10, 10),
        2,
        cv2.LINE_AA,
    )
    return image


def test_preprocess_plate_returns_grayscale_upscaled() -> None:
    service = OCRService()
    small = np.full((20, 60, 3), 128, dtype=np.uint8)
    processed = service.preprocess_plate(small)
    assert processed.ndim == 2
    assert processed.shape[1] >= 200


def test_read_plate_with_mocked_easyocr() -> None:
    service = OCRService(confidence_threshold=0.3)
    service._reader = MagicMock()
    service._reader.readtext.return_value = [
        ([[0, 0], [10, 0], [10, 10], [0, 10]], "tn 01", 0.91),
        ([[10, 0], [40, 0], [40, 10], [10, 10]], "ab 1234", 0.88),
    ]
    result = service.read_plate(_synthetic_plate())
    assert result.normalized_text == "TN01AB1234"
    assert result.confidence > 0.8
    assert "TN" in result.plate_text.upper()


def test_read_two_line_bands_mocked() -> None:
    service = OCRService(confidence_threshold=0.3)
    service._reader = MagicMock()
    service._reader.readtext.side_effect = [
        [([[0, 0], [10, 0], [10, 10], [0, 10]], "TN50", 0.92)],
        [([[0, 0], [10, 0], [10, 10], [0, 10]], "AK4747", 0.90)],
        [([[0, 0], [10, 0], [10, 10], [0, 10]], "TN50", 0.92)],
        [([[0, 0], [10, 0], [10, 10], [0, 10]], "AK4747", 0.90)],
    ]
    image = np.full((60, 200, 3), 230, dtype=np.uint8)
    results = service._read_two_line_bands(image)
    assert any(item.normalized_text == "TN50AK4747" for item in results)


def test_normalize_examples() -> None:
    assert normalize_plate_number("tn 01 ab 1234") == "TN01AB1234"
    assert normalize_plate_number(" KA-05-MG-7788 ") == "KA05MG7788"


@pytest.mark.integration
def test_real_easyocr_on_synthetic_plate(tmp_path: Path) -> None:
    pytest.importorskip("easyocr")
    service = OCRService(languages=["en"], confidence_threshold=0.1, gpu=False)
    service.load()
    image = _synthetic_plate("TN01AB1234")
    out = tmp_path / "plate.jpg"
    cv2.imwrite(str(out), image)
    result = service.read_plate(image)
    # Real OCR on synthetic fonts can be imperfect; assert real inference ran.
    assert isinstance(result.plate_text, str)
    assert 0.0 <= result.confidence <= 1.0
    assert result.normalized_text == normalize_plate_number(result.plate_text)
