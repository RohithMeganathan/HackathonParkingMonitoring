"""Plate normalization unit tests."""

import pytest

from app.utils.plate import (
    format_plate_display,
    is_plausible_plate_number,
    normalize_plate_from_ocr,
    normalize_plate_number,
    pick_plate_consensus,
    plates_are_ocr_variants,
    plates_likely_same_vehicle,
    repair_indian_plate_ocr,
)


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


def test_repair_scrambled_two_line_ocr() -> None:
  # Bottom line read first; 4 misread as L (real plate TN 50 AK 4747).
    repaired = repair_indian_plate_ocr("AK L7L7 TN50")
    assert repaired == "TN50AK4747"
    assert is_plausible_plate_number(repaired)


def test_normalize_plate_from_ocr_repairs_before_return() -> None:
    assert normalize_plate_from_ocr("AKL7L7TN50") == "TN50AK4747"


def test_repair_tt_misread_as_tn_shuffled() -> None:
    """TN 50 / AK 4747 plate misread as AK47TT5047."""
    assert not is_plausible_plate_number("AK47TT5047")
    assert repair_indian_plate_ocr("AK47TT5047") == "TN50AK4747"
    assert normalize_plate_from_ocr("AK47TT5047") == "TN50AK4747"


def test_repair_two_line_digit_bleed_tn47ak5047() -> None:
    """Two-line TN 50 / AK 4747 scrambled as TN47AK5047."""
    assert normalize_plate_from_ocr("TN47AK5047") == "TN50AK4747"
    assert normalize_plate_from_ocr("TN 47 AK 5047") == "TN50AK4747"


def test_assemble_indian_two_line() -> None:
    from app.utils.plate import assemble_indian_two_line

    assert assemble_indian_two_line("TN 50", "AK 4747") == "TN50AK4747"
    assert assemble_indian_two_line("TN50", "AK4747") == "TN50AK4747"


def test_format_plate_display() -> None:
    assert format_plate_display("TN50AK4747") == "TN 50 AK 4747"


def test_plates_are_ocr_variants_for_noisy_reads() -> None:
    assert plates_are_ocr_variants("TN50AK4747", "TN47AK4750")
    assert plates_are_ocr_variants("TN50AK4747", "TN50AK4767")
    assert plates_are_ocr_variants("TN47AK5047", "TN50AK4747")
    assert not plates_are_ocr_variants("TN50AK4747", "KA01AB1234")


def test_pick_plate_consensus_groups_noisy_reads() -> None:
    reads = [
        "TN50AK4747",
        "TN47AK4750",
        "TN50AK4767",
        "TN50AK4747",
        "KA01AB1234",
    ]
    assert pick_plate_consensus(reads, min_count=3) == "TN50AK4747"


def test_pick_plate_consensus_two_similar_reads() -> None:
    reads = ["TN50AK4747", "TN50AK4767"]
    result = pick_plate_consensus(reads, min_count=2)
    assert result in {"TN50AK4747", "TN50AK4767"}


def test_plates_likely_same_vehicle_merges_scrambled_reads() -> None:
    assert plates_likely_same_vehicle("TN50AK4767", "TN47AK5047")
    assert plates_likely_same_vehicle("TN50AK4747", "TN50AK4767")
