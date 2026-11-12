import json

import pytest
from django.urls import reverse

from text_cleanup import views

pytestmark = pytest.mark.django_db

MESSY = "hi everyone. my mom has bin on 10 mg of her medicin for 2 weeks and  i dont no if its working."


def post_text(client, text):
    return client.post(
        reverse("senior-clean-text"), json.dumps({"text": text}), content_type="application/json"
    )


def test_a_signed_in_user_gets_cleaned_text(user_client, fake_llm):
    response = post_text(user_client, MESSY)

    body = response.json()
    assert response.status_code == 200
    assert body["enabled"] is True
    assert "been" in body["cleaned"] and "medicine" in body["cleaned"]
    assert "10 mg" in body["cleaned"]


def test_guests_cannot_use_clean_up(guest_client, fake_llm):
    assert post_text(guest_client, MESSY).status_code == 403


def test_nothing_happens_when_the_feature_is_not_configured(user_client):
    response = post_text(user_client, MESSY)

    assert response.status_code == 200
    assert response.json() == {"enabled": False, "cleaned": None}


def test_text_that_is_too_short_is_rejected(user_client, fake_llm):
    response = post_text(user_client, "short")

    assert response.status_code == 400
    assert "detail" in response.json()


def test_text_that_is_too_long_is_rejected(user_client, fake_llm):
    assert post_text(user_client, "a" * (views.MAX_CHARS + 1)).status_code == 400


def test_an_untrustworthy_reply_returns_no_text(user_client, scripted):
    scripted(reply="Hi everyone. My mom has been on 100 mg of her medicine for 2 weeks and I don't know if it is working.")

    response = post_text(user_client, MESSY)

    assert response.status_code == 200
    assert response.json() == {"enabled": True, "cleaned": None}


def test_a_user_is_limited_to_a_number_of_clean_ups_per_hour(user_client, fake_llm):
    for _ in range(views.HOURLY_LIMIT):
        assert post_text(user_client, MESSY).status_code == 200

    assert post_text(user_client, MESSY).status_code == 429
