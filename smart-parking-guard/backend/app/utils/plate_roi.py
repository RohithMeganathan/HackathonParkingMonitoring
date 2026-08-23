"""Regions inside a vehicle box where license plates are likely."""

from __future__ import annotations


def plate_search_rois(
    vehicle_bbox: tuple[int, int, int, int],
    frame_width: int,
    frame_height: int,
    *,
    vehicle_type: str = "car",
    max_bands: int = 2,
) -> list[tuple[int, int, int, int]]:
    """
    Return tight ROIs for plate YOLO / OCR inside a vehicle detection box.

    When YOLO draws a huge vehicle box (common on phone webcams), searching the
    full box is useless — plates sit on the rear lower-center of the vehicle.
    """
    x1, y1, x2, y2 = vehicle_bbox
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    frame_area = max(1, frame_width * frame_height)
    vehicle_area = bw * bh
    large_box = vehicle_area > 0.45 * frame_area
    is_bike = vehicle_type == "motorcycle"

    if is_bike or large_box:
        specs = [
            # Rear plate — bottom strip, centered (primary for motorcycles)
            (0.62, 0.97, 0.28, 0.72),
            # Slightly higher band for angled bikes
            (0.52, 0.82, 0.32, 0.68),
        ]
    else:
        specs = [
            (0.58, 0.96, 0.18, 0.82),
            (0.48, 0.78, 0.25, 0.75),
        ]

    rois: list[tuple[int, int, int, int]] = []
    for top, bottom, left, right in specs:
        rx1 = max(0, x1 + int(bw * left))
        ry1 = max(0, y1 + int(bh * top))
        rx2 = min(frame_width, x1 + int(bw * right))
        ry2 = min(frame_height, y1 + int(bh * bottom))
        if rx2 - rx1 >= 40 and ry2 - ry1 >= 16:
            rois.append((rx1, ry1, rx2, ry2))
    return rois[:max_bands]
