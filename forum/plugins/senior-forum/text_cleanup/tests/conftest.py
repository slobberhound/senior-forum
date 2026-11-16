import json
import os

import pytest
from django.test import Client


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    """Swaps the Redis cache for an in-memory one, so rate-limit counters stay inside the test."""
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    from django.core.cache import cache

    cache.clear()


@pytest.fixture(autouse=True)
def clean_llm_env(monkeypatch):
    """Removes real LLM_* variables (live key, debug on), leaving the feature off by default."""
    for name in [n for n in os.environ if n.startswith("LLM_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def fake_llm(monkeypatch):
    """Enables the built-in offline provider, a rule-based cleaner that makes no network call."""
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("LLM_MODEL", "test")
    monkeypatch.setenv("LLM_API_KEY", "test")


@pytest.fixture
def scripted(monkeypatch):
    """Enables a provider that returns exactly the reply the test gives it.
    """
    from text_cleanup import llm

    def install(reply, finish="STOP"):
        def provider(model, key, system, user, max_tokens, timeout):
            return json.dumps({"text": reply}), finish  # (raw reply, finish reason), like the real providers

        # PROVIDERS maps a name to (function, finish reason that means "completed normally")
        monkeypatch.setitem(llm.PROVIDERS, "scripted", (provider, "STOP"))
        monkeypatch.setenv("LLM_PROVIDER", "scripted")
        monkeypatch.setenv("LLM_MODEL", "scripted-model")
        monkeypatch.setenv("LLM_API_KEY", "scripted-key")

    return install


@pytest.fixture
def user(db):
    """A regular forum member (`db` grants database access; rows are rolled back after the test)."""
    from misago.users.test import create_test_user

    return create_test_user("Tester", "tester@example.com")


@pytest.fixture
def guest_client():
    """A client with no session: requests come from a guest."""
    return Client()


@pytest.fixture
def user_client(user):
    """A client signed in as `user` (force_login skips the password)."""
    client = Client()
    client.force_login(user)
    return client