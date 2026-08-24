"""EasyOCR license-plate reading service."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from app.ai.errors import ModelNotAvailableError
from app.core.logging import get_logger
from app.utils.plate import (
    is_plausible_plate_number,
    normalize_plate_from_ocr,
    normalize_plate_number,
    pick_plate_consensus,
    plates_are_ocr_variants,
)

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
        min_width = 520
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
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        contrasted = clahe.apply(denoised)

        blur = cv2.GaussianBlur(contrasted, (0, 0), sigmaX=1.0)
        sharpened = cv2.addWeighted(contrasted, 1.6, blur, -0.6, 0)
        return sharpened

    def _preprocess_variants(self, image: np.ndarray) -> list[np.ndarray]:
        """Return multiple preprocessed views to reduce single-pass OCR noise."""
        base = self.preprocess_plate(image)
        _, otsu = cv2.threshold(base, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        adaptive = cv2.adaptiveThreshold(
            base,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            8,
        )
        inverted = cv2.bitwise_not(base)
        return [base, otsu, adaptive, inverted]

    def _readtext_on_image(self, processed: np.ndarray) -> list[tuple[str, float]]:
        assert self._reader is not None
        results = self._reader.readtext(
            processed,
            detail=1,
            paragraph=False,
            allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
        )
        ranked = sorted(results, key=lambda item: float(item[2]), reverse=True)
        return [(str(item[1]).strip(), float(item[2])) for item in ranked if str(item[1]).strip()]

    def _result_from_fragments(
        self,
        ranked: list[tuple[str, float]],
    ) -> OCRResult | None:
        if not ranked:
            return None

        best_text, best_conf = ranked[0]
        raw_joined = " ".join(text for text, _ in ranked)
        joined_norm = normalize_plate_number(raw_joined)
        best_norm = normalize_plate_number(best_text)
        chosen_raw = raw_joined if len(joined_norm) > len(best_norm) else best_text
        chosen_norm = normalize_plate_from_ocr(chosen_raw)

        if chosen_raw == raw_joined and len(ranked) > 1:
            weights = [max(len(text), 1) for text, _ in ranked]
            confs = [conf for _, conf in ranked]
            total_w = sum(weights) or 1
            best_conf = sum(c * w for c, w in zip(confs, weights)) / total_w

        return OCRResult(
            plate_text=chosen_raw.upper().strip(),
            normalized_text=chosen_norm,
            confidence=best_conf,
            raw_text=raw_joined,
        )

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

        candidates: list[OCRResult] = []
        for processed in self._preprocess_variants(image):
            try:
                ranked = self._readtext_on_image(processed)
            except Exception as exc:  # noqa: BLE001
                logger.warning("EasyOCR pass failed: %s", exc)
                continue
            result = self._result_from_fragments(ranked)
            if result is not None and result.plate_text:
                candidates.append(result)

        if not candidates:
            logger.info("OCR: no text detected on plate crop")
            return OCRResult(
                plate_text="",
                normalized_text="",
                confidence=0.0,
                raw_text="",
            )

        plausible = [
            item
            for item in candidates
            if is_plausible_plate_number(item.normalized_text)
        ]
        if plausible:
            normalized_reads = [item.normalized_text for item in plausible]
            consensus = pick_plate_consensus(normalized_reads, min_count=2)
            if consensus:
                variant_items = [
                    item
                    for item in plausible
                    if plates_are_ocr_variants(item.normalized_text, consensus)
                ]
                chosen_base = max(
                    variant_items or plausible,
                    key=lambda item: item.confidence,
                )
                chosen = OCRResult(
                    plate_text=consensus,
                    normalized_text=consensus,
                    confidence=chosen_base.confidence,
                    raw_text=chosen_base.raw_text,
                )
            else:
                chosen = max(plausible, key=lambda item: item.confidence)
        else:
            chosen = max(candidates, key=lambda item: item.confidence)

        logger.info(
            "OCR result text=%s normalized=%s confidence=%.3f passes=%s",
            chosen.plate_text,
            chosen.normalized_text,
            chosen.confidence,
            len(candidates),
        )
        return chosen
