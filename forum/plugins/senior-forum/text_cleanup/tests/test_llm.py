import pytest

from text_cleanup import llm

MESSY = "hi everyone. my mom has bin on 10 mg of her medicin for 2 weeks and  i dont no."  # typos, double space
DOSE = "dad takes 10 mg twice a day for 2 weeks, is that too much?"  # numbers the safety check protects


def test_clean_fixes_typos_and_keeps_numbers(fake_llm):
    """Corrects typos and spacing while leaving doses and durations untouched."""
    cleaned, debug = llm.clean(MESSY)

    assert "been" in cleaned and "medicine" in cleaned
    assert "10 mg" in cleaned and "2 weeks" in cleaned
    assert "  " not in cleaned
    assert debug["decision"] == "accepted"


def test_clean_leaves_text_that_is_already_fine_unchanged(fake_llm):
    """Returns the original text, flagged "no changes needed", when there is nothing to fix."""
    fine = "My mother has lived in Tuscaloosa for forty years."

    cleaned, debug = llm.clean(fine)

    assert cleaned == fine
    assert debug["decision"] == "no changes needed"


def test_clean_keeps_paragraph_breaks(fake_llm):
    """Preserves the blank line between paragraphs."""
    cleaned, _ = llm.clean("hello teh world\n\nsecond paragraph.")

    assert cleaned.count("\n\n") == 1


def test_clean_accepts_a_sensible_edit_that_keeps_the_numbers(scripted):
    """Accepts a reworded reply as long as every number is unchanged."""
    scripted(reply="Dad takes 10 mg twice a day for 2 weeks. Is that too much?")  # new punctuation, same numbers

    cleaned, debug = llm.clean(DOSE)

    assert cleaned.startswith("Dad takes 10 mg")
    assert debug["decision"] == "accepted"


def test_clean_refuses_a_reply_that_changes_a_number(scripted):
    """Raises when 10 mg becomes 100 mg, so a dose can never change silently."""
    scripted(reply="Dad takes 100 mg twice a day for 2 weeks, is that too much?")

    with pytest.raises(llm.LLMError, match="number"):
        llm.clean(DOSE)


def test_clean_refuses_a_reply_that_was_cut_off(scripted):
    """Raises when the provider stopped early, since the returned text would be incomplete."""
    scripted(reply="Dad takes 10 mg twice a day for 2 weeks.", finish="MAX_TOKENS")  # hit the output limit

    with pytest.raises(llm.LLMError, match="stopped early"):
        llm.clean(DOSE)


def test_clean_refuses_an_empty_reply(scripted):
    """Raises on a blank reply, so the author's text is never replaced with nothing."""
    scripted(reply="")

    with pytest.raises(llm.LLMError, match="empty"):
        llm.clean(DOSE)


def test_the_feature_is_off_when_nothing_is_configured():
    """Reports the feature as disabled when no LLM_* settings exist."""
    assert not llm.enabled()


def test_the_feature_turns_on_when_provider_model_and_key_are_set(fake_llm):
    """Reports the feature as enabled once provider, model and key are all present."""
    assert llm.enabled()


def test_a_feature_specific_model_overrides_the_shared_model(monkeypatch):
    """Prefers LLM_MODEL_CLEANUP over the shared LLM_MODEL."""
    monkeypatch.setenv("LLM_MODEL", "shared-model")
    monkeypatch.setenv("LLM_MODEL_CLEANUP", "cleanup-model")

    assert llm.setting("cleanup", "MODEL") == "cleanup-model"


def test_the_shared_model_is_used_when_there_is_no_feature_specific_one(monkeypatch):
    """Falls back to LLM_MODEL when no cleanup-specific model is set."""
    monkeypatch.setenv("LLM_MODEL", "shared-model")

    assert llm.setting("cleanup", "MODEL") == "shared-model"