"""Post moderation hook for Misago 0.39.x.

Misago 0.39 has no post-content hook (that API exists only in newer Misago
versions). A ``post_save`` signal on ``Post`` is used instead, and the review
runs after the database transaction commits.

Review failures never block posting (fail open).
"""

import hashlib
import logging
import os

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.module_loading import import_string

from misago.threads.models import Post

from .provider import MockModerationProvider
from .service import review_post

logger = logging.getLogger(__name__)

PLUGIN_KEY = "ai_moderation"


def get_configured_provider():
    path = os.environ.get("AI_MODERATION_PROVIDER_CLASS")
    if not path:
        return MockModerationProvider()
    return import_string(path)()


def _post_text(post):
    # 0.39 stores the raw markup in `original` and rendered HTML in `parsed`.
    return (post.original or post.parsed or "").strip()


def review_processed_post(post):
    text = _post_text(post)
    if not text:
        return None

    content_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    saved = (post.plugin_data or {}).get(PLUGIN_KEY, {})
    if saved.get("content_sha256") == content_sha256:
        return saved

    result = review_post(text, get_configured_provider())
    plugin_data = dict(post.plugin_data or {})
    plugin_data[PLUGIN_KEY] = {**result, "content_sha256": content_sha256}

    # queryset.update() skips post_save, so storing the result cannot
    # re-trigger the review.
    Post.objects.filter(pk=post.pk).update(plugin_data=plugin_data)
    post.plugin_data = plugin_data
    return plugin_data[PLUGIN_KEY]


def _review_after_commit(post_id):
    try:
        post = Post.objects.get(pk=post_id)
        review_processed_post(post)
    except Exception:  # pylint: disable=broad-except
        logger.exception("AI moderation failed for post %s", post_id)


@receiver(post_save, sender=Post, dispatch_uid="ai_moderation_post_save")
def ai_moderation_post_save(sender, instance, raw=False, **kwargs):
    if raw or getattr(instance, "is_event", False):
        return
    transaction.on_commit(lambda: _review_after_commit(instance.pk))