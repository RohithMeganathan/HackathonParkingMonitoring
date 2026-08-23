"""License plate string helpers."""

import re

_INVALID_CHARS = re.compile(r"[^A-Z0-9]")
# Indian-style plates: TN01AB1234, KA05MG7788, etc.
_PLAUSIBLE_PLATE = re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{0,3}[0-9]{1,4}$")


def normalize_plate_number(raw: str) -> str:
    """
    Normalize a plate for storage and lookup.

    Example: "tn 01 ab 1234" -> "TN01AB1234"
    """
    if raw is None:
        return ""
    cleaned = _INVALID_CHARS.sub("", raw.upper().strip())
    return cleaned


def is_plausible_plate_number(normalized: str) -> bool:
    """Reject OCR garbage before authorization / alert creation."""
    if not normalized:
        return False
    if len(normalized) < 6 or len(normalized) > 12:
        return False
    return bool(_PLAUSIBLE_PLATE.match(normalized))
