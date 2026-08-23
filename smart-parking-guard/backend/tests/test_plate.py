"""Plate normalization unit tests."""

import pytest

from app.utils.plate import is_plausible_plate_number, normalize_plate_number


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("tn 01 ab 1234", "TN01AB1234"),
        ("TN01AB1234", "TN01AB1234"),
        ("  ka-05-mg-7788 ", "KA05MG7788"),
        ("ab@#12", "AB12"),
        ("", ""),
    ],
)
def test_normalize_plate_number(raw: str, expected: str) -> None:
    assert normalize_plate_number(raw) == expected


@pytest.mark.parametrize(
    ("plate", "expected"),
    [
        ("TN01AB1234", True),
        ("KA05MG7788", True),
        ("2I001011H2U", False),
        ("3844FIL", False),
        ("CTRL", False),
        ("AB12", False),
    ],
)
def test_is_plausible_plate_number(plate: str, expected: bool) -> None:
    assert is_plausible_plate_number(plate) is expected
