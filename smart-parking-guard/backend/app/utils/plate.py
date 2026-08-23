"""License plate string helpers."""

from __future__ import annotations

import re

_INVALID_CHARS = re.compile(r"[^A-Z0-9]")
# Indian-style plates: TN01AB1234, TN50AK4747, KA05MG7788, etc.
_PLAUSIBLE_PLATE = re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{0,3}[0-9]{1,4}$")
_PLATE_PARTS = re.compile(r"^([A-Z]{2})(\d{1,2})([A-Z]{0,3})(\d{1,4})$")
_STATE_DISTRICT = re.compile(r"[A-Z]{2}\d{1,2}")

# Common Indian RTO state codes (first two letters on the plate).
INDIAN_STATE_CODES = frozenset(
    {
        "AN",
        "AP",
        "AR",
        "AS",
        "BR",
        "CG",
        "CH",
        "DD",
        "DL",
        "GA",
        "GJ",
        "HP",
        "HR",
        "JH",
        "JK",
        "KA",
        "KL",
        "LA",
        "LD",
        "MH",
        "ML",
        "MN",
        "MP",
        "MZ",
        "NL",
        "OD",
        "OR",
        "PB",
        "PY",
        "RJ",
        "SK",
        "TN",
        "TR",
        "TS",
        "UK",
        "UP",
        "WB",
    }
)

# State code OCR confusions (two-letter).
_STATE_OCR_FIXES = {
    "TT": "TN",
    "TM": "TN",
    "TV": "TN",
    "TIN": "TN",
    "IN": "TN",
    "RP": "RJ",
    "KA": "KA",
}

# OCR confusions — only applied to the numeric tail, never to state/series letters.
_DIGIT_OCR_FIXES = str.maketrans(
    {
        "O": "0",
        "I": "1",
        "L": "4",
        "S": "5",
        "B": "8",
        "Z": "2",
    }
)


def normalize_plate_number(raw: str) -> str:
    """
    Normalize a plate for storage and lookup.

    Example: "tn 01 ab 1234" -> "TN01AB1234"
    """
    if raw is None:
        return ""
    cleaned = _INVALID_CHARS.sub("", raw.upper().strip())
    return cleaned


def _normalize_state_code(code: str) -> str:
    code = code.upper()
    if code in INDIAN_STATE_CODES:
        return code
    return _STATE_OCR_FIXES.get(code, code)


def _parse_plate_parts(normalized: str) -> tuple[str, str, str, str] | None:
    match = _PLATE_PARTS.match(normalized)
    if not match:
        return None
    return match.group(1), match.group(2), match.group(3), match.group(4)


def is_plausible_plate_number(normalized: str) -> bool:
    """Reject OCR garbage before authorization / alert creation."""
    if not normalized:
        return False
    if len(normalized) < 6 or len(normalized) > 12:
        return False
    parts = _parse_plate_parts(normalized)
    if parts is None:
        return False
    state, district, _series, _number = parts
    return _normalize_state_code(state) in INDIAN_STATE_CODES and district.isdigit()


def format_plate_display(normalized: str) -> str:
    """Human-readable plate: TN50AK4747 -> TN 50 AK 4747."""
    parts = _parse_plate_parts(normalized)
    if parts is None:
        return normalized
    state, district, series, number = parts
    state = _normalize_state_code(state)
    chunks = [f"{state} {district}"]
    if series:
        chunks.append(series)
    if number:
        chunks.append(number)
    return " ".join(chunks)


def _fix_plate_tail(tail: str) -> str:
    """
    Repair the series + number portion after state/district.

    Example: AKL7L7 -> AK4747 (4 misread as L in digits only).
    """
    tail = tail.upper()
    if not tail:
        return tail

    # Indian series is usually 1-2 letters; prefer 2-letter series first.
    for series_len in (2, 1, 3):
        if len(tail) <= series_len:
            continue
        series = tail[:series_len]
        num_raw = tail[series_len:]
        if not series.isalpha():
            continue
        num_fixed = num_raw.translate(_DIGIT_OCR_FIXES)
        digits = re.sub(r"[^0-9]", "", num_fixed)
        if 1 <= len(digits) <= 4:
            candidate = f"{series}{digits}"
            if re.match(r"^[A-Z]{1,3}\d{1,4}$", candidate):
                return candidate

    return tail


def _candidate_from_state_match(cleaned: str, match: re.Match[str]) -> str | None:
    raw_sd = match.group(0)
    state = _normalize_state_code(raw_sd[:2])
    district = raw_sd[2:]
    if state not in INDIAN_STATE_CODES or not district.isdigit():
        return None
    state_district = f"{state}{district}"
    remainder = cleaned[: match.start()] + cleaned[match.end() :]
    tail = _fix_plate_tail(remainder)
    candidate = f"{state_district}{tail}"
    if is_plausible_plate_number(candidate):
        return candidate
    return None


def repair_indian_plate_ocr(raw: str) -> str:
    """
    Reconstruct a valid Indian plate from noisy OCR (wrong line order, L/4 swaps).

    Examples:
      "AK L7L7 TN50"  -> "TN50AK4747"
      "AK47TT5047"    -> "TN50AK4747"  (TN misread as TT, lines shuffled)
    """
    cleaned = normalize_plate_number(raw)
    if is_plausible_plate_number(cleaned):
        return cleaned

    matches = list(_STATE_DISTRICT.finditer(cleaned))
    # Prefer matches at the end (two-line plates often read bottom-first).
    for match in reversed(matches):
        candidate = _candidate_from_state_match(cleaned, match)
        if candidate:
            return candidate

    for match in matches:
        candidate = _candidate_from_state_match(cleaned, match)
        if candidate:
            return candidate

    return cleaned


def normalize_plate_from_ocr(raw: str) -> str:
    """Normalize OCR output and repair common Indian plate read errors."""
    cleaned = normalize_plate_number(raw)
    repaired = repair_indian_plate_ocr(raw)
    if is_plausible_plate_number(repaired):
        return repaired
    if is_plausible_plate_number(cleaned):
        return cleaned
    return repaired or cleaned
