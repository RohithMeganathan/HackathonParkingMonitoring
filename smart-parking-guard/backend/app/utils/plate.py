"""License plate string helpers."""

import re

_INVALID_CHARS = re.compile(r"[^A-Z0-9]")


def normalize_plate_number(raw: str) -> str:
    """
    Normalize a plate for storage and lookup.

    Example: "tn 01 ab 1234" -> "TN01AB1234"
    """
    if raw is None:
        return ""
    cleaned = _INVALID_CHARS.sub("", raw.upper().strip())
    return cleaned
