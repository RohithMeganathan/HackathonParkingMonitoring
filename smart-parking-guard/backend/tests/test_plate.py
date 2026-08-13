"""Plate normalization unit tests."""

import pytest

from app.utils.plate import normalize_plate_number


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
