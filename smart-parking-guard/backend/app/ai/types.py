"""AI detection result types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VehicleDetection:
    """Single vehicle detection from YOLO."""

    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2 in pixel coords

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

    def to_dict(self) -> dict:
        x1, y1, x2, y2 = self.bbox
        return {
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "center": {"x": self.center[0], "y": self.center[1]},
        }


@dataclass(slots=True)
class PlateDetection:
    """Single license-plate detection from a dedicated YOLO model."""

    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2 in the coordinate space of the input image
    class_name: str = "license_plate"

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

    def to_dict(self) -> dict:
        x1, y1, x2, y2 = self.bbox
        return {
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "center": {"x": self.center[0], "y": self.center[1]},
        }
