import json
import math
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_http_methods
from misago.threads.models import Thread
from misago.threads.permissions import exclude_invisible_threads
from misago.threads.search import search_threads
from misago.threads.viewmodels import ThreadsRootCategory

from . import geocoding
from .models import ThreadLocation

RADIUS_CHOICES = (10, 25, 50, 100)  # miles
EARTH_MILES = 3958.8


def ping(request):
    return JsonResponse({"ok": True})


def _error(message, status):
    return JsonResponse({"detail": message}, status=status)


def _visible_threads(request):
    """Threads this user may see, using the same rules as Misago's own thread search."""
    root = ThreadsRootCategory(request)
    categories = [root.unwrap()] + root.subcategories
    return exclude_invisible_threads(request.user_acl, categories, Thread.objects)


# ---------------------------------------------------------------------------
# Save / remove a thread's location
# ---------------------------------------------------------------------------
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
            defaults={"city": place["city"], "region": place["region"],
                      "lat": place["lat"], "lon": place["lon"]},
        )
        thread.plugin_data["senior_forum"] = {"city": place["city"], "region": place["region"]}
        thread.save(update_fields=["plugin_data"])

    return JsonResponse({"ok": True, "city": place["city"], "region": place["region"]})


# ---------------------------------------------------------------------------
# Batch lookup for thread lists
# ---------------------------------------------------------------------------
@require_GET
def thread_locations(request):
    ids = [int(p) for p in request.GET.get("threads", "").split(",")[:100] if p.strip().isdigit()]
    if not ids:
        return JsonResponse({"locations": {}})

    rows = _visible_threads(request).filter(pk__in=ids).values_list("id", "plugin_data")

    locations = {}
    for thread_id, plugin_data in rows:
        place = (plugin_data or {}).get("senior_forum")
        if place:
            locations[str(thread_id)] = {"city": place.get("city", ""), "region": place.get("region", "")}

    response = JsonResponse({"locations": locations})
    response["Cache-Control"] = "private, no-store"
    return response


# ---------------------------------------------------------------------------
# Search by location
# ---------------------------------------------------------------------------
def _miles_between(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_MILES * math.asin(math.sqrt(a))


def _search(request, center, radius, text="", category_id=None):
    visible = _visible_threads(request)
    if category_id:
        visible = visible.filter(category_id=category_id)

    # Bounding box on the indexed columns first, exact distance second.
    dlat = radius / 69.0
    dlon = radius / (69.17 * max(math.cos(math.radians(center["lat"])), 0.01))
    rows = ThreadLocation.objects.filter(
        lat__range=(center["lat"] - dlat, center["lat"] + dlat),
        lon__range=(center["lon"] - dlon, center["lon"] + dlon),
        thread_id__in=visible.values("id"),
    )
    near = {}
    for row in rows[:500]:
        miles = _miles_between(center["lat"], center["lon"], row.lat, row.lon)
        if miles <= radius:
            near[row.thread_id] = round(miles)

    threads = visible.filter(id__in=list(near)).select_related("category")

    if not text:
        # Location only: newest first, then nearest first (the second sort is stable).
        found = sorted(threads, key=lambda t: t.last_post_on, reverse=True)
        found.sort(key=lambda t: near[t.id])
        return [{"thread": t, "miles": near[t.id]} for t in found[:100]]

    # Keywords + location: Misago's own ranked full-text search, limited to nearby threads.
    results, seen = [], set()
    for post in search_threads(request, text, threads).select_related("thread", "thread__category")[:300]:
        if post.thread_id not in seen:
            seen.add(post.thread_id)
            results.append({"thread": post.thread, "miles": near[post.thread_id]})
    return results[:100]


# ---------------------------------------------------------------------------
# Search by location: a form page and a results page
# ---------------------------------------------------------------------------
PER_PAGE = 20


def _radius(raw):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 25
    return value if value in RADIUS_CHOICES else 25


def _form_context(request):
    category_raw = request.GET.get("category", "")
    return {
        "city": request.GET.get("city", "").strip()[:100],
        "region": request.GET.get("region", "").strip()[:100],
        "q": request.GET.get("q", "").strip()[:200],
        "radius": _radius(request.GET.get("radius")),
        "radius_choices": RADIUS_CHOICES,
        "category_id": int(category_raw) if category_raw.isdigit() else None,
        "categories": list(ThreadsRootCategory(request).subcategories),
    }


def location_search_form(request):
    return render(request, "geolocate/search.html", _form_context(request))


def location_results(request):
    context = _form_context(request)
    if not context["city"]:
        return redirect("senior-search")

    city, region, text, radius = context["city"], context["region"], context["q"], context["radius"]
    params = request.GET.copy()
    params.pop("page", None)
    context.update({"candidates": [], "center": None, "page": None, "total": 0,
                    "error": "", "query_string": params.urlencode()})

    center = None
    try:
        if "lat" in request.GET and "lon" in request.GET:
            # A candidate the user picked. It is only the search center and is never stored.
            lat, lon = float(request.GET["lat"]), float(request.GET["lon"])
            if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
                center = {"city": city, "region": region, "lat": lat, "lon": lon}
        if center is None:
            places = geocoding.forward(f"{city}, {region}" if region else city)
            exact = [p for p in places if region and p["region"].lower() == region.lower()]
            if exact:
                center = exact[0]  # tag clicks and "use my location" arrive with a region
            elif len(places) == 1:
                center = places[0]
            elif places:
                base = {"q": text, "radius": radius, "category": context["category_id"] or ""}
                context["candidates"] = [
                    {"city": p["city"], "region": p["region"],
                     "url": "?" + urlencode({**base, "city": p["city"], "region": p["region"],
                                              "lat": p["lat"], "lon": p["lon"]})}
                    for p in places
                ]
            else:
                context["error"] = "We couldn't find that place."
    except ValueError:
        context["error"] = "That search wasn't valid."
    except geocoding.GeocodingError:
        context["error"] = "The location service is unavailable. Please try again."

    if center:
        results = _search(request, center, radius, text, context["category_id"])
        paginator = Paginator(results, PER_PAGE)
        context.update({"center": center, "total": paginator.count,
                        "page": paginator.get_page(request.GET.get("page"))})

    return render(request, "geolocate/results.html", context)