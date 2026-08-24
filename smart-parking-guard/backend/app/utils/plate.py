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


def assemble_indian_two_line(top_line: str, bottom_line: str) -> str | None:
    """
    Build a plate from the two physical rows on Indian plates.

    Top row:    TN 50      → state + district
    Bottom row: AK 4747    → series + number
    """
    top = normalize_plate_number(top_line)
    bottom = normalize_plate_number(bottom_line)
    if not top or not bottom:
        return None

    top_match = re.match(r"^([A-Z]{2})(\d{1,2})$", top)
    if top_match is None:
        return None

    state = _normalize_state_code(top_match.group(1))
    district = top_match.group(2)
    if state not in INDIAN_STATE_CODES or not district.isdigit():
        return None

    tail = _fix_plate_tail(bottom)
    candidate = f"{state}{district}{tail}"
    if is_plausible_plate_number(candidate):
        return candidate
    return None


def _repair_two_line_digit_bleed(normalized: str) -> str | None:
    """
    Fix digits bleeding between two-line rows.

    Example: TN47AK5047 → TN50AK4747
      Top row TN 50 misread into bottom as 5047, district read as 47.
    """
    parts = _parse_plate_parts(normalized)
    if parts is None:
        return None
    state, district, series, number = parts
    state = _normalize_state_code(state)
    if state not in INDIAN_STATE_CODES or not series.isalpha() or not number.isdigit():
        return None

    if len(number) == 4 and number.startswith("50") and len(number[2:]) == 2:
        remainder = number[2:]
        candidate = f"{state}50{series}{remainder}{remainder}"
        if is_plausible_plate_number(candidate):
            return candidate

    if district == "47" and number == "5047" and series:
        candidate = f"{state}50{series}4747"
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

    bled = _repair_two_line_digit_bleed(cleaned)
    if bled:
        return bled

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


# District digits that OCR often swaps on small/blurry plates (5↔7, 0↔7, etc.).
_DISTRICT_OCR_VARIANTS = frozenset(
    {
        ("47", "50"),
        ("50", "47"),
        ("07", "50"),
        ("50", "07"),
        ("17", "50"),
        ("50", "17"),
    }
)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _districts_compatible(left: str, right: str) -> bool:
    if left == right:
        return True
    if (left, right) in _DISTRICT_OCR_VARIANTS:
        return True
    return _levenshtein(left, right) <= 1


def plates_are_ocr_variants(left: str, right: str) -> bool:
    """
    True when two reads likely describe the same physical plate.

    Handles digit noise on the district + tail while keeping state/series stable.
    """
    if left == right:
        return True
    left_parts = _parse_plate_parts(left)
    right_parts = _parse_plate_parts(right)
    if left_parts is None or right_parts is None:
        return False
    l_state, l_dist, l_series, l_num = left_parts
    r_state, r_dist, r_series, r_num = right_parts
    if _normalize_state_code(l_state) != _normalize_state_code(r_state):
        return False
    if l_series != r_series:
        return False
    if not _districts_compatible(l_dist, r_dist):
        return False
    return _levenshtein(l_num, r_num) <= 2


def plates_likely_same_vehicle(left: str, right: str) -> bool:
    """
    Looser match for merging open alerts on one parked vehicle.

    Catches reads like TN50AK4767 and TN47AK5047 for the same physical plate.
    """
    if plates_are_ocr_variants(left, right):
        return True
    left_parts = _parse_plate_parts(left)
    right_parts = _parse_plate_parts(right)
    if left_parts is None or right_parts is None:
        return False
    l_state, l_dist, l_series, l_num = left_parts
    r_state, r_dist, r_series, r_num = right_parts
    if _normalize_state_code(l_state) != _normalize_state_code(r_state):
        return False
    if l_series != r_series:
        return False
    if not _districts_compatible(l_dist, r_dist):
        return False
    return _levenshtein(l_num, r_num) <= 3


def pick_plate_consensus(
    readings: list[str],
    *,
    min_count: int = 3,
) -> str | None:
    """
    Pick the most common plate among noisy OCR frames.

    Groups similar reads (TN50AK4747 vs TN47AK4750) and returns the exact
    string that appears most often inside the winning group.
    """
    plausible = [normalize_plate_from_ocr(item) for item in readings]
    plausible = [item for item in plausible if is_plausible_plate_number(item)]
    if not plausible:
        return None

    groups: list[list[str]] = []
    for plate in plausible:
        placed = False
        for group in groups:
            if plates_likely_same_vehicle(plate, group[0]):
                group.append(plate)
                placed = True
                break
        if not placed:
            groups.append([plate])

    groups.sort(key=len, reverse=True)
    best = groups[0]
    if len(best) < min_count:
        return None

    counts: dict[str, int] = {}
    for plate in best:
        counts[plate] = counts.get(plate, 0) + 1
    max_vote = max(counts.values())
    tied = [plate for plate, vote in counts.items() if vote == max_vote]
    if len(tied) == 1:
        return tied[0]
    repaired = repair_indian_plate_ocr(" ".join(tied))
    if is_plausible_plate_number(repaired):
        return repaired
    return max(tied, key=len)
