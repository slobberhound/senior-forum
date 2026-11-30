"""Provider-independent AI moderation service."""

from .analyzer import build_messages, parse_moderation_response
from .provider import ModerationProvider


def review_post(post_text: str, provider: ModerationProvider) -> dict:
    """Review a post and validate the provider's response.

    The provider is injected explicitly. This function never selects or
    activates a real provider on its own.
    """
    messages = build_messages(post_text)
    raw_response = provider.complete(messages)
    return parse_moderation_response(raw_response)
