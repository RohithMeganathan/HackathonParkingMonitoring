"""Generate clear sample images for vehicle / plate detection testing."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "test-images"


def _draw_indian_plate(
    canvas: np.ndarray,
    *,
    x: int,
    y: int,
    width: int,
    line1: str,
    line2: str,
) -> None:
    height = int(width * 0.32)
    cv2.rectangle(canvas, (x, y), (x + width, y + height), (30, 30, 30), -1)
    cv2.rectangle(canvas, (x + 4, y + 4), (x + width - 4, y + height - 4), (245, 245, 245), -1)
    # IND strip
    strip_w = max(18, width // 14)
    cv2.rectangle(canvas, (x + 8, y + 8), (x + 8 + strip_w, y + height - 8), (200, 120, 40), -1)
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale1 = width / 520
    scale2 = width / 460
    cv2.putText(
        canvas,
        line1,
        (x + strip_w + 20, y + int(height * 0.42)),
        font,
        scale1,
        (10, 10, 10),
        max(2, int(scale1 * 3)),
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        line2,
        (x + strip_w + 20, y + int(height * 0.88)),
        font,
        scale2,
        (10, 10, 10),
        max(2, int(scale2 * 3)),
        cv2.LINE_AA,
    )


def motorcycle_rear_tn50ak4747() -> np.ndarray:
    """1280x720 — rear motorcycle view (matches your TN 50 / AK 4747 bike)."""
    img = np.full((720, 1280, 3), 72, dtype=np.uint8)
    # asphalt
    cv2.rectangle(img, (0, 500), (1280, 720), (55, 55, 58), -1)
    # bike body
    cv2.ellipse(img, (640, 430), (220, 140), 0, 0, 360, (18, 18, 22), -1)
    cv2.circle(img, (500, 560), 78, (25, 25, 28), -1)
    cv2.circle(img, (780, 560), 78, (25, 25, 28), -1)
    # tail light
    cv2.rectangle(img, (590, 360), (690, 410), (20, 20, 180), -1)
    _draw_indian_plate(img, x=500, y=415, width=280, line1="TN 50", line2="AK 4747")
    cv2.putText(
        img,
        "TEST: motorcycle rear — expect TN50AK4747",
        (24, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (220, 220, 220),
        2,
        cv2.LINE_AA,
    )
    return img


def car_rear_ka01ab1234() -> np.ndarray:
    """1280x720 — rear car view."""
    img = np.full((720, 1280, 3), 90, dtype=np.uint8)
    cv2.rectangle(img, (0, 520), (1280, 720), (48, 48, 52), -1)
    cv2.rectangle(img, (340, 280), (940, 540), (30, 60, 120), -1)
    cv2.rectangle(img, (420, 300), (860, 380), (180, 200, 220), -1)
    _draw_indian_plate(img, x=490, y=455, width=300, line1="KA 01", line2="AB 1234")
    cv2.putText(
        img,
        "TEST: car rear — expect KA01AB1234",
        (24, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (220, 220, 220),
        2,
        cv2.LINE_AA,
    )
    return img


def plate_closeup_tn50ak4747() -> np.ndarray:
    """800x400 — plate only (OCR / plate YOLO)."""
    img = np.full((400, 800, 3), 110, dtype=np.uint8)
    _draw_indian_plate(img, x=120, y=80, width=560, line1="TN 50", line2="AK 4747")
    return img


def motorcycle_side_no_plate() -> np.ndarray:
    """1280x720 — side view, plate not visible (should NOT create alert)."""
    img = np.full((720, 1280, 3), 85, dtype=np.uint8)
    cv2.rectangle(img, (0, 500), (1280, 720), (50, 50, 54), -1)
    cv2.ellipse(img, (640, 420), (280, 100), 0, 0, 360, (20, 20, 24), -1)
    cv2.circle(img, (460, 560), 75, (28, 28, 32), -1)
    cv2.circle(img, (820, 560), 75, (28, 28, 32), -1)
    cv2.putText(
        img,
        "TEST: side view — no plate visible (negative test)",
        (24, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (220, 220, 220),
        2,
        cv2.LINE_AA,
    )
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    samples = {
        "01_motorcycle_rear_tn50ak4747.jpg": motorcycle_rear_tn50ak4747(),
        "02_car_rear_ka01ab1234.jpg": car_rear_ka01ab1234(),
        "03_plate_closeup_tn50ak4747.jpg": plate_closeup_tn50ak4747(),
        "04_motorcycle_side_no_plate.jpg": motorcycle_side_no_plate(),
    }
    for name, frame in samples.items():
        path = OUT / name
        cv2.imwrite(str(path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        print(f"Wrote {path} ({frame.shape[1]}x{frame.shape[0]})")


if __name__ == "__main__":
    main()
