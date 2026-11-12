
import hashlib
import json
import logging
import sys

from django.core.cache import cache
from django.http import JsonResponse
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from misago.acl.objectacl import add_acl_to_obj
from misago.categories import THREADS_ROOT_NAME
from misago.threads.models import Thread
from misago.threads.permissions import allow_see_thread, exclude_invisible_posts
from misago.threads.threadtypes import trees_map

from . import summarize


HOURLY_LIMIT = 20
MAX_POSTS = 50
MAX_BODY = 3000
MAX_TITLE = 200
CACHE_SECONDS = 600


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)


# ---------------------------------------------------------------------------
# Retrieve and prepare thread content
# ---------------------------------------------------------------------------
def _server_posts(request, thread_id):
    """Retrieve a thread's posts after checking the user's permission to view it."""

    # Find the requested thread
    thread = Thread.objects.select_related("category", "starter").filter(
        pk=thread_id,
        category__tree_id=trees_map.get_tree_id_for_root(THREADS_ROOT_NAME),
    ).first()

    if thread is None:
        return None

    # Add permission information to the thread and its category
    add_acl_to_obj(request.user_acl, thread.category)
    add_acl_to_obj(request.user_acl, thread)

    # Check whether the user can view the thread
    allow_see_thread(request.user_acl, thread)

    # Retrieve the thread's posts in chronological order
    posts = thread.post_set.select_related("poster").filter(
        is_event=False
    ).order_by("id")

    # Exclude posts the user is not allowed to see
    posts = exclude_invisible_posts(
        request.user_acl,
        thread.category,
        posts,
    )

    # Limit the number of posts retrieved
    posts = posts[:MAX_POSTS]

    results = []

    for post in posts:
        results.append(
            {
                "author": post.poster_name,
                "title": thread.title if post.pk == thread.first_post_id else "",
                "body": post.original,
                "helpful": post.pk == thread.best_answer_id,
            }
        )

    return results


def _clean_posts(posts):
    """Clean and limit thread content before sending it to the LLM."""

    cleaned = []

    for post in posts:
        body = strip_tags(post.get("body") or "").strip()[:MAX_BODY]
        if not body:
            continue

        cleaned.append(
            {
                "author": str(post.get("author") or "Unknown")[:100],
                "title": str(post.get("title") or "")[:MAX_TITLE],
                "body": body,
                "helpful": bool(post.get("helpful")),
            }
        )

    return cleaned


# ---------------------------------------------------------------------------
# Rate limiting and caching
# ---------------------------------------------------------------------------
def _allow_request(user_id):
    """Limit each user to a maximum number of summaries per hour."""

    key = f"senior_forum:summary:rate:{user_id}"
    count = cache.get(key, 0)

    if count >= HOURLY_LIMIT:
        return False

    cache.set(key, count + 1, 3600)
    return True


def _cache_key(thread_id, posts):
    """Generate a cache key based on the thread content."""

    content = json.dumps(posts, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()

    return f"senior_forum:summary:{thread_id}:{digest}"


# ---------------------------------------------------------------------------
# LLM response and debugging
# ---------------------------------------------------------------------------
def _debug_print(label, value):
    if not summarize.DEBUG:
        return

    print(f"\n--- {label} ---", file=sys.stderr)
    print(value, file=sys.stderr)
    print("--- END ---\n", file=sys.stderr)


def _respond(summary, cached=False):
    response = JsonResponse(
        {
            "summary": summary,
            "cached": cached,
        }
    )
    response["Cache-Control"] = "private, no-store"
    return response


# ---------------------------------------------------------------------------
# Generate a thread summary
# ---------------------------------------------------------------------------
@require_POST
def summarize_thread(request, thread_id):
    user = request.user

    if not user.is_authenticated:
        return _error("Sign in to summarize a thread.", 403)

    if not summarize.enabled():
        return _error("Thread summaries are currently unavailable.", 503)

    posts = _server_posts(request, thread_id)

    if not posts:
        return _error("That thread could not be found or accessed.", 404)

    posts = _clean_posts(posts)

    if not posts:
        return _error("This thread does not contain enough text to summarize.", 400)

    if not _allow_request(user.id):
        return _error("You have reached the summary limit. Try again later.", 429)

    key = _cache_key(thread_id, posts)
    cached_summary = cache.get(key)

    if cached_summary:
        return _respond(cached_summary, cached=True)

    try:
        summary, debug = summarize.summarize(posts)

        _debug_print("SUMMARY", summary)

        cache.set(key, summary, CACHE_SECONDS)

        return _respond(summary)

    except summarize.SummaryError as exc:
        logging.error("Thread summary failed: %s", exc)

        if summarize.DEBUG:
            _debug_print("SUMMARY ERROR", exc.debug)

        return _error("The summary could not be generated. Please try again.", 502)

    except Exception:
        logging.exception("Thread summary generation failed")
        return _error("The summary could not be generated. Please try again.", 502)