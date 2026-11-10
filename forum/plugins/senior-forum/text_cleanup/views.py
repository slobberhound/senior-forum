import json
import logging
import sys
from datetime import date

from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from . import llm

logger = logging.getLogger(__name__)

HOURLY_LIMIT = 15
MIN_CHARS = 10
MAX_CHARS = 6000


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)


def _allow(key, limit, seconds):
    """Counts one use of `key`; False once `limit` is exceeded inside the time window."""
    if cache.add(key, 1, seconds):
        return True
    try:
        return cache.incr(key) <= limit
    except ValueError:  # the counter expired between the two calls
        cache.set(key, 1, seconds)
        return True


def _daily_limit():
    try:
        return max(0, int(llm.setting(llm.TASK, "DAILY_LIMIT", "300")))
    except ValueError:
        return 300


def _debug_print(label, payload):
    """Dev only (LLM_DEBUG=1): appears in `docker compose logs -f misago`. Contains post text."""
    if llm.debug_enabled():
        print(f"[senior:cleanup] {label}: {json.dumps(payload, indent=2, default=str)}", file=sys.stderr, flush=True)


def _respond(request, cleaned, debug=None):
    body = {"enabled": True, "cleaned": cleaned}
    # Details go to the browser only in debug mode, and only for superusers
    if debug is not None and llm.debug_enabled() and request.user.is_superuser:
        body["debug"] = debug
    return JsonResponse(body)


@require_POST
def clean_text(request):
    if not request.user.is_authenticated:
        return _error("Sign in to use clean-up.", 403)
    if not llm.enabled():
        return JsonResponse({"enabled": False, "cleaned": None})

    try:
        text = json.loads(request.body or "{}").get("text", "")
        if not isinstance(text, str):
            raise ValueError("text must be a string")
    except (TypeError, ValueError, AttributeError):
        return _error("That request wasn't valid.", 400)

    if len(text.strip()) < MIN_CHARS:
        return _error("Write some text first.", 400)
    if len(text) > MAX_CHARS:
        return _error(f"That's too long to clean up at once (limit {MAX_CHARS} characters).", 400)
    if not _allow(f"senior:clean:user:{request.user.pk}", HOURLY_LIMIT, 3600):
        return _error("That's a lot of clean-ups. Please try again later.", 429)
    if not _allow(f"senior:clean:day:{date.today().isoformat()}", _daily_limit(), 90000):
        return _respond(request, None, {"decision": "daily budget reached"})

    # No caching: that would keep readable post text in Redis
    try:
        cleaned, debug = llm.clean(text)
    except llm.LLMError as exc:
        cause = exc.__cause__
        status = getattr(getattr(cause, "response", None), "status_code", "n/a")
        # Log the reason only, never the post or the provider's reply
        logger.warning("text clean-up failed: %s (%s, HTTP %s)", exc, type(cause).__name__, status)
        _debug_print("FAILED", exc.debug)
        return _respond(request, None, exc.debug)

    _debug_print("OK", debug)
    return _respond(request, cleaned, debug)
