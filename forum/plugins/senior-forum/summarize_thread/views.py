import hashlib
import json
import logging
import sys

from django.core.cache import cache
from django.http import JsonResponse
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from . import summarize

logger = logging.getLogger(__name__)

HOURLY_LIMIT = 20
MAX_POSTS = 50
MAX_BODY = 3000
MAX_TITLE = 200
CACHE_SECONDS = 600


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)


def _allow_request(user_id):
    """At most HOURLY_LIMIT summaries per user per hour (a cost and abuse guard)."""
    key = f"senior:summarize:rate:{user_id}"
    if cache.add(key, 1, 3600):
        return True
    try:
        return cache.incr(key) <= HOURLY_LIMIT
    except ValueError:  # the counter expired between the two calls
        cache.set(key, 1, 3600)
        return True


def _server_posts(request, thread_id):
    """Retrieve the thread and its posts, checking the user's permission to view it.

    VERIFY the thread retrieval, post retrieval, and permission APIs for your
    installed Misago version.

    Return a list of dictionaries containing:
    author, title, body, and optionally helpful.
    """
    raise NotImplementedError("Misago thread retrieval has not been implemented.")


def _clean_posts(posts):
    """Clean and limit post content before sending it to the LLM."""
    cleaned = []

    for post in posts[:MAX_POSTS]:
        cleaned.append(
            {
                "author": str(post.get("author", "Unknown"))[:100],
                "title": strip_tags(post.get("title", "") or "")[:MAX_TITLE],
                "body": strip_tags(post.get("body", "") or "")[:MAX_BODY],
                "helpful": bool(post.get("helpful", False)),
            }
        )

    return cleaned


def _debug_print(label, payload):
    """Dev only (LLM_DEBUG=1): shows in docker compose logs. Contains post text."""
    if summarize.DEBUG:
        print(
            f"[senior:summarize] {label}: {json.dumps(payload, indent=2, default=str)}",
            file=sys.stderr,
            flush=True,
        )


def _respond(request, summary, debug=None):
    body = {"enabled": True, "summary": summary}

    # Details go to the browser only in debug mode, and only for superusers
    if debug is not None and summarize.DEBUG and request.user.is_superuser:
        body["debug"] = debug

    return JsonResponse(body)


@require_POST
def summarize_thread(request, thread_id):
    if not request.user.is_authenticated:
        return _error("Sign in to summarize threads.", 403)

    if not summarize.enabled():
        return JsonResponse({"enabled": False, "summary": None})

    try:
        posts = _server_posts(request, thread_id)
    except NotImplementedError:
        return _error("Thread retrieval has not been configured yet.", 501)

    if posts is None:
        return _error("That thread could not be found or accessed.", 404)

    posts = _clean_posts(posts)

    if not posts or not posts[0]["body"]:
        return _error("There isn't enough thread content to summarize.", 400)

    if not _allow_request(request.user.pk):
        return _error("That's a lot of summaries. Please try again later.", 429)

    # The cache key is a hash, so no post text is stored in readable form.
    # Debug mode skips the cache.
    digest = hashlib.sha256(
        json.dumps([thread_id, posts], sort_keys=True).encode()
    ).hexdigest()

    cache_key = f"senior:summarize:{digest}"
    summary = None if summarize.DEBUG else cache.get(cache_key)
    debug = {}

    if summary is None:
        try:
            summary, debug = summarize.summarize(posts)
        except summarize.SummaryError as exc:
            debug = exc.debug
            cause = exc.__cause__
            status = getattr(
                getattr(cause, "response", None),
                "status_code",
                "n/a",
            )

            # Log the reason only, never the post or provider's reply
            logger.warning(
                "thread summarization failed: %s (HTTP %s)",
                type(cause).__name__ if cause else type(exc).__name__,
                status,
            )
            _debug_print("FAILED", debug)
            return _respond(request, None, debug)

        _debug_print("OK", debug)
        cache.set(cache_key, summary, CACHE_SECONDS)

    return _respond(request, summary, debug)