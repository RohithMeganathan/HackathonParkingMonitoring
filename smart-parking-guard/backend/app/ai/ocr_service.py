"""EasyOCR license-plate reading service."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from app.ai.errors import ModelNotAvailableError
from app.core.logging import get_logger
from app.utils.plate import normalize_plate_from_ocr, normalize_plate_number

logger = get_logger(__name__)


@dataclass(slots=True)
class OCRResult:
    """OCR output for a license-plate crop."""

    plate_text: str
    normalized_text: str
    confidence: float
    raw_text: str = ""

    def to_dict(self) -> dict:
        return {
            "plate_text": self.plate_text,
            "normalized_text": self.normalized_text,
            "confidence": self.confidence,
            "raw_text": self.raw_text,
        }


class OCRService:
    """
    Read license-plate text using EasyOCR (English).

    Never invents plate numbers. Failures are reported clearly.
    """

    def __init__(
        self,
        *,
        languages: list[str] | None = None,
        confidence_threshold: float = 0.40,
        gpu: bool = False,
    ) -> None:
        self.languages = languages or ["en"]
        self.confidence_threshold = confidence_threshold
        self.gpu = gpu
        self._reader = None
        self._load_error: str | None = None

    @property
    def is_ready(self) -> bool:
        return self._reader is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def load(self) -> None:
        """Initialize EasyOCR reader (downloads language models on first use)."""
        try:
            import easyocr
        except ImportError as exc:
            self._load_error = "easyocr is not installed"
            raise ModelNotAvailableError(
                "easyocr",
                "easyocr is not installed. Run: pip install easyocr. "
                "Fake OCR results are never generated.",
            ) from exc

        try:
            logger.info(
                "Loading EasyOCR reader languages=%s gpu=%s",
                self.languages,
                self.gpu,
            )
            self._reader = easyocr.Reader(self.languages, gpu=self.gpu)
            self._load_error = None
            logger.info("EasyOCR reader ready")
        except Exception as exc:  # noqa: BLE001
            self._load_error = str(exc)
            raise ModelNotAvailableError(
                "easyocr",
                f"Failed to initialize EasyOCR: {exc}. "
                "Fake OCR results are never generated.",
            ) from exc

    def preprocess_plate(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess a plate crop for OCR.

        Steps: resize, grayscale, denoise, contrast (CLAHE), sharpen.
        """
        if image is None or not isinstance(image, np.ndarray) or image.size == 0:
            raise ValueError("image must be a non-empty numpy array")

        frame = image.copy()
        h, w = frame.shape[:2]

        # Upscale small crops — phone cameras often produce tiny plate ROIs.
        min_width = 400
        if w < min_width:
            scale = min_width / max(w, 1)
            frame = cv2.resize(
                frame,
                (int(w * scale), int(h * scale)),
                interpolation=cv2.INTER_CUBIC,
            )

        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame

        denoised = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        contrasted = clahe.apply(denoised)

        blur = cv2.GaussianBlur(contrasted, (0, 0), sigmaX=1.0)
        sharpened = cv2.addWeighted(contrasted, 1.5, blur, -0.5, 0)
        return sharpened

    def read_plate(self, image: np.ndarray) -> OCRResult:
        """
        OCR a license-plate image crop.

        Returns plate_text, confidence, and normalized_text.
        """
        if image is None or not isinstance(image, np.ndarray) or image.size == 0:
            raise ValueError("image must be a non-empty numpy array")

        if self._reader is None:
            self.load()
        assert self._reader is not None

        processed = self.preprocess_plate(image)

        try:
            # detail=1 -> list of (bbox, text, confidence)
            results = self._reader.readtext(
                processed,
                detail=1,
                paragraph=False,
                allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("EasyOCR read failed")
            raise RuntimeError(f"OCR failure: {exc}") from exc

        if not results:
            logger.info("OCR: no text detected on plate crop")
            return OCRResult(
                plate_text="",
                normalized_text="",
                confidence=0.0,
                raw_text="",
            )

        # Prefer the highest-confidence fragment; also join all for raw.
        ranked = sorted(results, key=lambda item: float(item[2]), reverse=True)
        best_text = str(ranked[0][1]).strip()
        best_conf = float(ranked[0][2])
        raw_joined = " ".join(str(item[1]).strip() for item in ranked if str(item[1]).strip())

        # If joining yields a more complete-looking plate, use it when confidences are close.
        joined_norm = normalize_plate_number(raw_joined)
        best_norm = normalize_plate_number(best_text)
        chosen_raw = raw_joined if len(joined_norm) > len(best_norm) else best_text
        chosen_norm = normalize_plate_from_ocr(chosen_raw)

        # Confidence: average of fragments that contributed, weighted by length when joining.
        if chosen_raw == raw_joined and len(ranked) > 1:
            weights = [max(len(str(t).strip()), 1) for _, t, _ in ranked]
            confs = [float(c) for _, _, c in ranked]
            total_w = sum(weights) or 1
            best_conf = sum(c * w for c, w in zip(confs, weights)) / total_w

        result = OCRResult(
            plate_text=chosen_raw.upper().strip(),
            normalized_text=chosen_norm,
            confidence=best_conf,
            raw_text=raw_joined,
        )
        logger.info(
            "OCR result text=%s normalized=%s confidence=%.3f",
            result.plate_text,
            result.normalized_text,
            result.confidence,
        )
        return result
