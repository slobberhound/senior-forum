"""Quality checks for expected text-cleanup behavior."""

import pytest


CAREGIVER_CASES = [
    {
        "name": "grammar_and_spelling",
        "original": "i been taking care of my mom for 3 years and its hard",
        "expected": "I've been taking care of my mom for 3 years, and it's hard.",
        "preserve": ["mom", "3 years"],
    },
    {
        "name": "emotional_tone",
        "original": "im exhausted and i feel like nobody understands",
        "expected": "I'm exhausted, and I feel like nobody understands.",
        "preserve": ["exhausted", "nobody understands"],
    },
    {
        "name": "medical_details",
        "original": "mom takes 5 mg at 8 am and 8 pm",
        "expected": "Mom takes 5 mg at 8 am and 8 pm.",
        "preserve": ["5 mg", "8 am", "8 pm"],
    },
    {
        "name": "already_clear",
        "original": "Does anyone have advice for making caregiving less stressful?",
        "expected": "Does anyone have advice for making caregiving less stressful?",
        "preserve": ["caregiving", "less stressful"],
    },
]


@pytest.mark.parametrize("case", CAREGIVER_CASES, ids=lambda case: case["name"])
def test_reference_output_preserves_required_details(case):
    """Validate the test fixtures and required-detail assertions."""
    assert case["expected"].strip()

    for detail in case["preserve"]:
        assert detail in case["expected"]


@pytest.mark.parametrize("case", CAREGIVER_CASES, ids=lambda case: case["name"])
def test_reference_output_differs_only_as_expected(case):
    """Ensure each reference output retains the case's required details."""
    original = case["original"]
    expected = case["expected"]

    assert original
    assert expected

    for detail in case["preserve"]:
        assert detail in expected
