"""Helpers for live-monitoring overlays (normalized boxes / polygons)."""

from __future__ import annotations

from typing import Any


def pixel_bbox_to_normalized(
    bbox: tuple[int, int, int, int] | dict[str, Any] | None,
    *,
    frame_width: int,
    frame_height: int,
) -> dict[str, float] | None:
    """Convert pixel x1/y1/x2/y2 into mobile overlay {x,y,width,height} in 0..1."""
    if bbox is None or frame_width <= 0 or frame_height <= 0:
        return None
    if isinstance(bbox, dict):
        try:
            x1, y1, x2, y2 = (
                float(bbox["x1"]),
                float(bbox["y1"]),
                float(bbox["x2"]),
                float(bbox["y2"]),
            )
        except (KeyError, TypeError, ValueError):
            return None
    else:
        x1, y1, x2, y2 = (float(v) for v in bbox)

    width = max(0.0, x2 - x1)
    height = max(0.0, y2 - y1)
    return {
        "x": max(0.0, min(1.0, x1 / frame_width)),
        "y": max(0.0, min(1.0, y1 / frame_height)),
        "width": max(0.0, min(1.0, width / frame_width)),
        "height": max(0.0, min(1.0, height / frame_height)),
    }


def polygon_to_normalized(
    coordinates: list[list[float]] | None,
    *,
    frame_width: int,
    frame_height: int,
) -> list[dict[str, float]]:
    """
    Normalize zone polygon vertices for SVG overlay.

    Accepts either pixel coordinates or already-normalized 0..1 values.
    """
    if not coordinates or frame_width <= 0 or frame_height <= 0:
        return []

    looks_normalized = all(
        0.0 <= float(p[0]) <= 1.0 and 0.0 <= float(p[1]) <= 1.0 for p in coordinates if len(p) >= 2
    )
    points: list[dict[str, float]] = []
    for point in coordinates:
        if len(point) < 2:
            continue
        x, y = float(point[0]), float(point[1])
        if looks_normalized:
            points.append({"x": x, "y": y})
        else:
            points.append(
                {
                    "x": max(0.0, min(1.0, x / frame_width)),
                    "y": max(0.0, min(1.0, y / frame_height)),
                }
            )
    return points
