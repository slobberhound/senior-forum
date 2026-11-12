import json
import os

import pytest
from django.test import Client


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    """Tests never touch the real Redis cache, which is shared with the dev site."""
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    from django.core.cache import cache

    cache.clear()


@pytest.fixture(autouse=True)
def clean_llm_env(monkeypatch):
    """The dev container has real LLM_* values (a live key, debug on). Tests start without them."""
    for name in [n for n in os.environ if n.startswith("LLM_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def fake_llm(monkeypatch):
    """Turns the feature on with the built-in offline provider: a tiny rule-based cleaner."""
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("LLM_MODEL", "test")
    monkeypatch.setenv("LLM_API_KEY", "test")


@pytest.fixture
def scripted(monkeypatch):
    """Turns the feature on with a provider that answers exactly what the test says.

    scripted(reply="Hello.")                      -> the model answers "Hello."
    scripted(reply="Hello.", finish="MAX_TOKENS") -> the answer was cut off
    """
    from text_cleanup import llm

    def install(reply, finish="STOP"):
        def provider(model, key, system, user, max_tokens, timeout):
            return json.dumps({"text": reply}), finish

        monkeypatch.setitem(llm.PROVIDERS, "scripted", (provider, "STOP"))
        monkeypatch.setenv("LLM_PROVIDER", "scripted")
        monkeypatch.setenv("LLM_MODEL", "scripted-model")
        monkeypatch.setenv("LLM_API_KEY", "scripted-key")

    return install


@pytest.fixture
def user(db):
    from misago.users.test import create_test_user

    return create_test_user("Tester", "tester@example.com")


@pytest.fixture
def guest_client():
    return Client()


@pytest.fixture
def user_client(user):
    client = Client()
    client.force_login(user)
    return client
