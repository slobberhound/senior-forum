"""Provider interface and test-only mock for AI moderation."""

from typing import Protocol


class ModerationProvider(Protocol):
    """Interface that a real AI provider must implement."""

    def complete(self, messages: list[dict[str, str]]) -> str:
        """Return the provider's raw moderation response."""
        ...


class MockModerationProvider:
    """Return a fixed response for tests; never calls an AI service."""

    def __init__(self, response: str):
        self.response = response
        self.last_messages = None

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.last_messages = messages
        return self.response
