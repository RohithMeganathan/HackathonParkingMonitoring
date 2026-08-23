"""OCR heuristic plate region tests."""

import numpy as np

from app.ai.types import VehicleDetection
from app.services.ocr_app_service import HEURISTIC_PLATE_CLASS, OCRApplicationService


def test_heuristic_plate_region_uses_lower_vehicle_band() -> None:
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    vehicle = VehicleDetection(class_name="motorcycle", confidence=0.56, bbox=(400, 200, 900, 700))
    regions = OCRApplicationService._heuristic_plate_regions(frame, [vehicle])
    assert len(regions) == 1
    region = regions[0]
    assert region.class_name == HEURISTIC_PLATE_CLASS
    x1, y1, x2, y2 = region.bbox
    assert y1 >= 200 + int((700 - 200) * 0.50)
    assert y2 == 700
    assert x1 > 400
    assert x2 < 900
