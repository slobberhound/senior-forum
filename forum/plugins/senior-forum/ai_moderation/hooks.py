"""Integrate optional AI review with Misago's background post processing."""

import hashlib
import logging

from misago.posting.hooks import process_post_content_hook
from misago.threads.models import Post

from .provider import ModerationProvider
from .service import review_post

logger = logging.getLogger(__name__)


def get_configured_provider() -> ModerationProvider | None:
    """Load a provider only when an administrator explicitly configures one."""
    import os

    provider_path = os.environ.get("AI_MODERATION_PROVIDER_CLASS", "").strip()
    if not provider_path:
        return None

    from django.utils.module_loading import import_string

    provider_class = import_string(provider_path)
    return provider_class()


def review_processed_post(post: Post) -> None:
    """Review processed content and save a result without changing moderation state."""
    provider = get_configured_provider()
    if provider is None:
        return

    post_text = post.content_parsed or post.content
    if not post_text or not post_text.strip():
        return

    content_hash = hashlib.sha256(post_text.encode("utf-8")).hexdigest()
    plugin_data = dict(post.plugin_data or {})
    previous_result = plugin_data.get("ai_moderation", {})

    if previous_result.get("content_sha256") == content_hash:
        return

    result = review_post(post_text, provider)
    plugin_data["ai_moderation"] = {
        **result,
        "content_sha256": content_hash,
    }

    post.plugin_data = plugin_data
    post.save(update_fields=["plugin_data"])


@process_post_content_hook.append_filter
def ai_moderation_filter(action, post: Post):
    """Run normal processing first, then attempt moderation without blocking it."""
    action(post)

    try:
        review_processed_post(post)
    except Exception:
        # Fail open: moderation errors must not disrupt normal post processing.
        logger.exception(
            "AI moderation review failed for post ID %s",
            post.pk,
        )
