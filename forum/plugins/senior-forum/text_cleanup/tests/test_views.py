import json

import pytest
from django.urls import reverse

from text_cleanup import views

pytestmark = pytest.mark.django_db  # every test here needs database access (users, sessions)

MESSY = "hi everyone. my mom has bin on 10 mg of her medicin for 2 weeks and  i dont no if its working."


def post_text(client, text):
    """Sends text to the clean-up endpoint as JSON, the way the button's script does."""
    return client.post(
        reverse("senior-clean-text"), json.dumps({"text": text}), content_type="application/json"
    )


def test_a_signed_in_user_gets_cleaned_text(user_client, fake_llm):
    """Returns the cleaned text, with typos fixed and the dose intact, to a signed-in user."""
    response = post_text(user_client, MESSY)

    body = response.json()
    assert response.status_code == 200
    assert body["enabled"] is True
    assert "been" in body["cleaned"] and "medicine" in body["cleaned"]
    assert "10 mg" in body["cleaned"]


def test_guests_cannot_use_clean_up(guest_client, fake_llm):
    """Rejects anonymous visitors with a 403, even when the feature is enabled."""
    assert post_text(guest_client, MESSY).status_code == 403


def test_nothing_happens_when_the_feature_is_not_configured(user_client):
    """Answers "disabled" instead of failing when no LLM_* settings exist."""
    response = post_text(user_client, MESSY)

    assert response.status_code == 200
    assert response.json() == {"enabled": False, "cleaned": None}


def test_text_that_is_too_short_is_rejected(user_client, fake_llm):
    """Rejects text below the minimum length with a 400 and an error message."""
    response = post_text(user_client, "short")

    assert response.status_code == 400
    assert "detail" in response.json()  # the message the button shows


def test_text_that_is_too_long_is_rejected(user_client, fake_llm):
    """Rejects text one character over the maximum, so no provider call is made for it."""
    assert post_text(user_client, "a" * (views.MAX_CHARS + 1)).status_code == 400


def test_an_untrustworthy_reply_returns_no_text(user_client, scripted):
    """Returns no text when the model changes a number, instead of passing the reply on."""
    scripted(reply="Hi everyone. My mom has been on 100 mg of her medicine for 2 weeks and I don't know if it is working.")  # 10 mg became 100 mg

    response = post_text(user_client, MESSY)

    assert response.status_code == 200  # a refused reply is not an error: the button shows its failure message
    assert response.json() == {"enabled": True, "cleaned": None}


def test_a_user_is_limited_to_a_number_of_clean_ups_per_hour(user_client, fake_llm):
    """Allows exactly HOURLY_LIMIT clean-ups, then answers 429."""
    for _ in range(views.HOURLY_LIMIT):
        assert post_text(user_client, MESSY).status_code == 200

    assert post_text(user_client, MESSY).status_code == 429