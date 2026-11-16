import hashlib
import json
import logging
import re
import sys

from django.core.cache import cache
from django.http import JsonResponse
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST
from misago.threads.viewmodels import ThreadsRootCategory

from . import suggest

logger = logging.getLogger(__name__)

HOURLY_LIMIT = 20
MIN_CHARS = 20
MAX_TITLE = 200
MAX_BODY = 1500
CACHE_SECONDS = 600


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)


def _allow_request(user_id):
    """At most HOURLY_LIMIT suggestions per user per hour (a cost and abuse guard)."""
    key = f"senior:suggest:rate:{user_id}"
    if cache.add(key, 1, 3600):
        return True
    try:
        return cache.incr(key) <= HOURLY_LIMIT
    except ValueError:  # the counter expired between the two calls
        cache.set(key, 1, 3600)
        return True


def _server_categories(request):
    """Categories this user can see, with the server's own names and descriptions. VERIFY the attributes."""
    root = ThreadsRootCategory(request)
    categories = []
    for category in root.subcategories:
        if getattr(category, "special_role", None):
            continue
        categories.append(
            {
                "id": category.id,
                "slug": category.slug,
                "name": category.name,
                "description": strip_tags(getattr(category, "description", "") or "")[:200],
            }
        )
    return categories[:30]


def _norm(text):
    return re.sub(r"[^\w]+", " ", str(text or ""), flags=re.UNICODE).strip().lower()


def _match_offered(server_categories, offered):
    """Which of the categories the page offered does the server know and allow?
    Returns (matched server categories, names of offered entries that matched nothing)."""
    by_id = {str(c["id"]): c for c in server_categories}
    by_name = {_norm(c["name"]): c for c in server_categories}
    matched, unmatched, seen = [], [], set()
    for item in offered[:30]:
        if not isinstance(item, dict):
            continue
        found = by_id.get(str(item.get("id", ""))) or by_name.get(_norm(item.get("name")))
        if found is None:
            unmatched.append(str(item.get("name", ""))[:60])
        elif found["id"] not in seen:
            seen.add(found["id"])
            matched.append(found)
    return matched, unmatched


def _debug_print(label, payload):
    """Dev only (LLM_DEBUG=1): shows in `docker compose logs -f misago`. Contains post text."""
    if suggest.DEBUG:
        print(f"[senior:suggest] {label}: {json.dumps(payload, indent=2, default=str)}", file=sys.stderr, flush=True)


def _respond(request, suggestion, debug=None):
    body = {"enabled": True, "suggestion": suggestion}
    # Details go to the browser only in debug mode, and only for superusers
    if debug is not None and suggest.DEBUG and request.user.is_superuser:
        body["debug"] = debug
    return JsonResponse(body)


@require_POST
def suggest_category(request):
    if not request.user.is_authenticated:
        return _error("Sign in to use suggestions.", 403)
    if not suggest.enabled():
        return JsonResponse({"enabled": False, "suggestion": None})

    try:
        data = json.loads(request.body or "{}")
        title = str(data.get("title", "")).strip()[:MAX_TITLE]
        body = str(data.get("body", "")).strip()[:MAX_BODY]
        offered = data.get("categories")
    except (TypeError, ValueError, AttributeError):
        return _error("That request wasn't valid.", 400)

    if len(title) + len(body) < MIN_CHARS:
        return _error("Write a title and some text first.", 400)
    if not _allow_request(request.user.pk):
        return _error("That's a lot of suggestions. Please try again later.", 429)

    server_categories = _server_categories(request)
    page_info = {"page_offered": offered if isinstance(offered, list) else None}

    # The page's own list decides the choices, limited to what the server knows and allows
    categories = []
    if isinstance(offered, list) and offered:
        categories, unmatched = _match_offered(server_categories, offered)
        page_info["unmatched_names"] = unmatched
        if not categories:
            page_info["fallback"] = "nothing on the page matched a server category; used the server's list"
    else:
        page_info["fallback"] = "the page sent no category list; used the server's list"
    if not categories:
        categories = server_categories
    page_info["used_ids"] = [c["id"] for c in categories]

    if not categories:
        return _respond(request, None, page_info)

    # The cache key is a hash, so no post text is ever stored in readable form. Debug mode skips the cache.
    digest = hashlib.sha256(json.dumps([title, body, [c["id"] for c in categories]]).encode()).hexdigest()
    cache_key = f"senior:suggest:{digest}"
    chosen = None if suggest.DEBUG else cache.get(cache_key)
    debug = {}

    if chosen is None:
        try:
            choice_id, debug = suggest.choose(categories, title, body)
        except suggest.SuggestionError as exc:
            debug = {**exc.debug, **page_info}
            cause = exc.__cause__
            status = getattr(getattr(cause, "response", None), "status_code", "n/a")
            # Log the reason only, never the post or the provider's reply
            logger.warning("category suggestion failed: %s (HTTP %s)", type(cause).__name__, status)
            _debug_print("FAILED", debug)
            return _respond(request, None, debug)

        debug.update(page_info)
        _debug_print("OK", debug)
        if choice_id is None:
            return _respond(request, None, debug)
        chosen = next(c for c in categories if str(c["id"]) == choice_id)
        cache.set(cache_key, chosen, CACHE_SECONDS)

    return _respond(request, {"id": chosen["id"], "name": chosen["name"]}, debug)
