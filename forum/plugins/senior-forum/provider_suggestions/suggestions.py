"""Source of suggestions for the resource helper box.

get_suggestions(thread) returns the list the front end draws ([] = show nothing).
"""

import math
import re
from datetime import timedelta
from . import categories as llm_categories
from .models import ProviderListing

from django.utils import timezone

from .models import ProviderListing

MAX_RESULTS = 3
RADIUS_MILES = 25
MIN_CONFIDENCE = 50.0
FRESH_DAYS = {"low": 365, "medium": 180, "high": 90}   # how long a verification counts as current
DROP_AFTER_DAYS = 730                                    # verified longer ago than this: not shown at all
EARTH_MILES = 3958.8

# Forum category slug -> AIRS category numbers (Category.airs_category_number in the directory).
# The numbers below belong to the sample data. Replace them with the real ones.
CATEGORY_MAP = {
    "hospital-recommendations": [900],
    "retirement-home-selection": [910, 930],
    "insurance-issues": [920],
}


def _miles(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_MILES * math.asin(math.sqrt(a))


def _digits(phone):
    """E.164 digits for the tel: link, or "" when the number isn't a plain US number."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        return "+1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        return "+" + digits
    return ""


def _trim(text, limit):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _thread_point(thread):
    """The thread's city center from the geolocate plugin; None when it has no location tag."""
    location = getattr(thread, "location", None)   # reverse one-to-one from geolocate.ThreadLocation
    return (location.lat, location.lon) if location else None


def _shape(row, now):
    fresh = timedelta(days=FRESH_DAYS.get(row.volatility, 180))
    verified = bool(row.last_verified_at and now - row.last_verified_at <= fresh)
    name = row.title if row.title == row.org_name else f"{row.title} ({row.org_name})"
    item = {
        "name": name,
        "description": _trim(row.description, 220),
        "address": row.address,
        "phone": row.phone,
        "phone_digits": _digits(row.phone),
        "verified": verified,
        "updated": row.last_verified_at.strftime("%b %Y") if row.last_verified_at else "",
        # Not drawn by the box yet; carried so showing them later needs no backend change
        "hours": row.hours,
        "cost": row.cost,
        "eligibility": row.eligibility,
        "languages": row.languages,
        "website": row.website,
    }
    if row.is_sample:
        item["is_sample"] = True   # makes the box show its "Sample data" banner
    return item


def get_suggestions(thread):
    """Return a list of suggestion dicts for this thread ([] = show nothing)."""
        point = _thread_point(thread)
    if point is None:
        return []

    # An LLM may choose the directory categories from the post (see categories.py).
    # None means no guidance, so use the forum category's fixed mapping.
    airs = llm_categories.guided_categories(thread)
    if airs is None:
        airs = CATEGORY_MAP.get(thread.category.slug)
    if not airs:
        return []

    lat, lon = point
    dlat = RADIUS_MILES / 69.0
    dlon = RADIUS_MILES / (69.17 * max(math.cos(math.radians(lat)), 0.01))
    now = timezone.now()

    rows = (
        ProviderListing.objects.filter(
            category_airs__in=airs,
            confidence__gte=MIN_CONFIDENCE,
            lat__range=(lat - dlat, lat + dlat),
            lon__range=(lon - dlon, lon + dlon),
        )
        .exclude(last_verified_at__lt=now - timedelta(days=DROP_AFTER_DAYS))
    )

    candidates = []
    for row in rows[:300]:
        miles = _miles(lat, lon, row.lat, row.lon)
        if miles <= RADIUS_MILES:
            item = _shape(row, now)
            candidates.append((not item["verified"], miles, row.org_external_id, item))

    candidates.sort(key=lambda c: (c[0], c[1]))   # verified first, then nearest

    results, seen_orgs = [], set()
    for _, _, org_id, item in candidates:
        if org_id in seen_orgs:   # one result per organization
            continue
        seen_orgs.add(org_id)
        results.append(item)
        if len(results) == MAX_RESULTS:
            break
    return results
