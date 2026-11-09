"""Tests for the Senior Forum text-cleanup prompt."""

import pytest

from text_cleanup.cleanup_prompt import (
    SYSTEM_PROMPT,
    build_cleanup_messages,
)


def test_prompt_includes_grammar_and_readability_instructions():
    assert "spelling, grammar" in SYSTEM_PROMPT
    assert "clarity and readability" in SYSTEM_PROMPT


def test_prompt_preserves_meaning_and_tone():
    assert "original meaning" in SYSTEM_PROMPT
    assert "emotional expression" in SYSTEM_PROMPT


def test_prompt_preserves_medical_and_factual_details():
    assert "medication names, dosages" in SYSTEM_PROMPT
    assert "exactly as provided" in SYSTEM_PROMPT


def test_prompt_prohibits_invented_facts_and_medical_advice():
    assert "Do not invent facts" in SYSTEM_PROMPT
    assert "add medical advice" in SYSTEM_PROMPT


def test_prompt_preserves_ambiguous_statements():
    assert "preserve the ambiguity" in SYSTEM_PROMPT


def test_build_cleanup_messages_preserves_original_input():
    original = (
        "my mom takes 5 mg at 8 am. "
        "i think she started last monday but im not sure"
    )

    messages = build_cleanup_messages(original)

    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == SYSTEM_PROMPT
    assert messages[1] == {
        "role": "user",
        "content": original,
    }


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_build_cleanup_messages_rejects_empty_input(text):
    with pytest.raises(ValueError):
        build_cleanup_messages(text)


def test_build_cleanup_messages_rejects_non_string_input():
    with pytest.raises(ValueError):
        build_cleanup_messages(None)
