"""Plate ROI helper tests."""

import numpy as np

from app.ai.types import VehicleDetection
from app.services.ocr_app_service import HEURISTIC_PLATE_CLASS, OCRApplicationService
from app.utils.plate_roi import plate_search_rois


def test_plate_search_rois_motorcycle_uses_tight_rear_band() -> None:
    # Huge bike box like a phone webcam filling the frame.
    rois = plate_search_rois((0, 0, 1920, 1080), 1920, 1080, vehicle_type="motorcycle")
    assert len(rois) >= 1
    x1, y1, x2, y2 = rois[0]
    assert y1 > 600
    assert y2 <= 1080
    assert x1 > 400
    assert x2 < 1500
    assert (x2 - x1) < 1200


def test_heuristic_plate_regions_match_search_rois() -> None:
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    vehicle = VehicleDetection(class_name="motorcycle", confidence=0.57, bbox=(0, 0, 1920, 1080))
    regions = OCRApplicationService._heuristic_plate_regions(frame, [vehicle])
    assert len(regions) >= 1
    assert all(r.class_name == HEURISTIC_PLATE_CLASS for r in regions)
