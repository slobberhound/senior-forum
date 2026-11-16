"""Tests for validating cleaned-up text."""

import pytest

from text_cleanup.cleanup_validation import validate_cleanup_output


def test_valid_output_preserves_protected_details():
    errors = validate_cleanup_output(
        original="mom takes 5 mg at 8 am",
        cleaned="Mom takes 5 mg at 8 am.",
        protected_details=["5 mg", "8 am"],
    )

    assert errors == []


def test_missing_medical_detail_is_reported():
    errors = validate_cleanup_output(
        original="mom takes 5 mg at 8 am",
        cleaned="Mom takes medication at 8 am.",
        protected_details=["5 mg", "8 am"],
    )

    assert errors == ["Protected detail is missing: 5 mg"]


@pytest.mark.parametrize("cleaned", ["", "   ", "\n"])
def test_empty_cleanup_output_is_rejected(cleaned):
    errors = validate_cleanup_output(
        original="Please help me with caregiving.",
        cleaned=cleaned,
    )

    assert "Cleaned-up text must not be empty." in errors


def test_empty_original_text_is_reported():
    errors = validate_cleanup_output(
        original=" ",
        cleaned="A cleaned-up message.",
    )

    assert "Original text must not be empty." in errors


def test_validation_is_case_insensitive():
    errors = validate_cleanup_output(
        original="My Mom takes 5 MG.",
        cleaned="My mom takes 5 mg.",
        protected_details=["5 MG"],
    )

    assert errors == []
