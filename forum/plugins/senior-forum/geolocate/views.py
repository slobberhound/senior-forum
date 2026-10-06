from django.http import JsonResponse

import json
import math

from django.db import transaction
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_GET
from misago.threads.models import Thread

from . import geocoding
from .models import ThreadLocation


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)

@require_GET
def thread_locations(request):
    ids = []
    for part in request.GET.get("threads", "").split(",")[:100]:
        if part.strip().isdigit():
            ids.append(int(part))
    if not ids:
        return JsonResponse({"locations": {}})

    # Only threads in categories this user can browse. If the ACL key doesn't exist,
    # this is empty and nothing is returned (fails closed).  TODO: confirm key name.
    browseable = request.user_acl.get("browseable_categories", [])
    rows = (
        Thread.objects.filter(
            pk__in=ids,
            category_id__in=browseable,
            is_hidden=False,
            is_unapproved=False,
        )
        .exclude(category__special_role="private_threads")
        .values_list("id", "plugin_data")
    )

    locations = {}
    for thread_id, plugin_data in rows:
        place = (plugin_data or {}).get("senior_forum")
        if place:
            locations[str(thread_id)] = {
                "city": place.get("city", ""),
                "region": place.get("region", ""),
            }

    response = JsonResponse({"locations": locations})
    response["Cache-Control"] = "private, no-store"
    return response

@require_http_methods(["POST", "DELETE"])
def thread_location(request, pk):
    user = request.user
    if not user.is_authenticated:
        return _error("Sign in to change a thread's location.", 403)

    thread = Thread.objects.select_related("category").filter(pk=pk).first()
    if thread is None:
        return _error("Thread not found.", 404)
    if thread.category.special_role == "private_threads":
        return _error("Locations can't be added to private threads.", 400)
    # TODO: replace with Misago's ACL (starter, or moderator of this category).
    if not (thread.starter_id == user.id or user.is_superuser):
        return _error("Only the thread starter can change its location.", 403)

    if request.method == "DELETE":
        with transaction.atomic():
            ThreadLocation.objects.filter(thread=thread).delete()
            thread.plugin_data.pop("senior_forum", None)
            thread.save(update_fields=["plugin_data"])
        return JsonResponse({"ok": True})

    try:
        data = json.loads(request.body or "{}")
        city = str(data.get("city", "")).strip()[:100]
        region = str(data.get("region", "")).strip()[:100]
        if not city:
            raise ValueError("city required")
        results = geocoding.forward(f"{city}, {region}" if region else city)
        if not results and region:
            results = geocoding.forward(city)
        place = results[0] if results else None  # TODO: let the user choose between matches
    except (TypeError, ValueError):
        return _error("That location wasn't valid.", 400)
    except geocoding.GeocodingError:
        return _error("The location service is unavailable. Please try again.", 502)

    if not place:
        return _error("We couldn't find a city for that location.", 404)

    with transaction.atomic():
        ThreadLocation.objects.update_or_create(
            thread=thread,
            defaults={"city": place["city"], "region": place["region"], "lat": place["lat"], "lon": place["lon"]},
        )
        thread.plugin_data["senior_forum"] = {"city": place["city"], "region": place["region"]}
        thread.save(update_fields=["plugin_data"])

    return JsonResponse({"ok": True, "city": place["city"], "region": place["region"]})
