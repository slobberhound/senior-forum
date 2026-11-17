
import hashlib
import json
import logging
import sys

from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from misago.acl.objectacl import add_acl_to_obj
from misago.categories import THREADS_ROOT_NAME
from misago.threads.models import Thread
from misago.threads.permissions import allow_see_thread, exclude_invisible_posts
from misago.threads.threadtypes import trees_map

from . import search


HOURLY_LIMIT = 20
MAX_POSTS = 50
MAX_BODY = 3000
MAX_TITLE = 200
MAX_RESULTS = 10
CACHE_SECONDS = 600


def _error(message, status):
    return JsonResponse({"error": message}, status=status)

# ---------------------------------------------------------------------------
# Retrieve and prepare thread content
# ---------------------------------------------------------------------------
def _server_posts(request, query):
    """Retrieve discussions relevant to the search query."""

    if not request.user_acl["can_search"]:
        raise PermissionDenied("You don't have permission to search.")

    # Split the query into individual search terms
    terms = query.split()[:10]

    if not terms:
        return []

    # Find threads containing the search terms in their title or posts
    filters = Q()

    for term in terms:
        filters &= Q(title__icontains=term) | Q(post__original__icontains=term)

    threads = Thread.objects.select_related(
        "category", "starter"
    ).filter(
        filters,
        category__tree_id=trees_map.get_tree_id_for_root(THREADS_ROOT_NAME),
    ).distinct()[:MAX_RESULTS]

    results = []

    for thread in threads:
        # Add permission information to the thread and its category
        add_acl_to_obj(request.user_acl, thread.category)
        add_acl_to_obj(request.user_acl, thread)

        # Check whether the user can view the thread
        try:
            allow_see_thread(request.user_acl, thread)
        except PermissionDenied:
            continue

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

        for post in posts:
            results.append(
                {
                    "thread_id": thread.pk,
                    "author": post.poster_name,
                    "title": thread.title,
                    "body": post.original,
                    "helpful": post.pk == thread.best_answer_id,
                }
            )

            if len(results) >= MAX_POSTS:
                return results

    return results


def _clean_posts(posts):
    """Clean and limit discussion content before sending it to the LLM."""

    cleaned = []

    for post in posts:
        body = strip_tags(post.get("body") or "").strip()[:MAX_BODY]
        if not body:
            continue

        cleaned.append(
            {
                "thread_id": post.get("thread_id"),
                "author": str(post.get("author") or "Unknown")[:100],
                "title": str(post.get("title") or "")[:MAX_TITLE],
                "date": str(post.get("date") or ""),
                "likes": post.get("likes"),
                "body": body,
                "helpful": bool(post.get("helpful")),
            }
        )

    return cleaned


# ---------------------------------------------------------------------------
# Rate limiting and caching
# ---------------------------------------------------------------------------
def _allow_request(user_id):
    """Limit each user to a maximum number of searches per hour."""

    key = f"senior_forum:search:rate:{user_id}"
    count = cache.get(key, 0)

    if count >= HOURLY_LIMIT:
        return False

    cache.set(key, count + 1, 3600)
    return True


def _cache_key(query, posts):
    """Generate a cache key based on the search query and discussion content."""

    content = json.dumps(
        {"query": query, "posts": posts},
        sort_keys=True,
        ensure_ascii=False,
    )
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()

    return f"senior_forum:search:{digest}"


# ---------------------------------------------------------------------------
# LLM response and debugging
# ---------------------------------------------------------------------------
def _debug_print(label, value):
    if not search.DEBUG:
        return

    print(f"\n--- {label} ---", file=sys.stderr)
    print(value, file=sys.stderr)
    print("--- END ---\n", file=sys.stderr)


def _respond(results, cached=False):
    response = JsonResponse(
        {
            "results": results,
            "cached": cached,
        }
    )
    response["Cache-Control"] = "private, no-store"
    return response


# ---------------------------------------------------------------------------
# Generate AI search results
# ---------------------------------------------------------------------------
@require_POST
def ai_search(request):
    user = request.user

    if not user.is_authenticated:
        return _error("Sign in to use AI search.", 403)

    if not search.enabled():
        return _error("AI search is currently unavailable.", 503)

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _error("Invalid search request.", 400)

    if not isinstance(data, dict):
        return _error("Invalid search request.", 400)

    query = data.get("query", "")

    if not isinstance(query, str):
        return _error("A valid search query is required.", 400)

    query = query.strip()[:200]

    if not query:
        return _error("A search query is required.", 400)

    try:
        posts = _server_posts(request, query)
    except PermissionDenied:
        return _error("You don't have permission to search.", 403)

    if not posts:
        return _error("AI Search: No relevant discussions could be found.", 404)

    posts = _clean_posts(posts)

    if not posts:
        return _error("AI Search: The discussions do not contain enough text to search.", 400)

    if not _allow_request(user.id):
        return _error("AI Search: You have reached the search limit. Try again later.", 429)

    key = _cache_key(query, posts)
    cached_results = cache.get(key)

    if cached_results:
        return _respond(cached_results, cached=True)

    try:
        results, debug = search.search(query, posts)

        _debug_print("AI SEARCH RESULTS", results)

        cache.set(key, results, CACHE_SECONDS)

        return _respond(results)

    except search.SearchError as exc:
        logging.error("AI search failed: %s", exc)

        if search.DEBUG:
            _debug_print("SEARCH ERROR", exc.debug)

        return _error("Search results could not be generated. Please try again.", 502)

    except Exception:
        logging.exception("AI search failed")
        return _error("Search results could not be generated. Please try again.", 502)
