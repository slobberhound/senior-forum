import hashlib
import os

import requests
from django.core.cache import cache

BASE_URL = "https://nominatim.openstreetmap.org"
# Nominatim's usage policy requires an identifying User-Agent (and max 1 request/second).
# Set GEOCODER_USER_AGENT in the environment; this placeholder is only for local testing.
USER_AGENT = os.environ.get("GEOCODER_USER_AGENT", "senior-forum-dev/0.1 (set GEOCODER_USER_AGENT)")
TIMEOUT = 5
CACHE_SECONDS = 24 * 60 * 60


class GeocodingError(Exception):
    pass

def _place_name(address):
    for key in ("city", "town", "village", "hamlet", "municipality", "county"):
        if address.get(key):
            return address[key]
    return None

def _request(path, params):
    try:
        response = requests.get(
            BASE_URL + path,
            params={"format": "jsonv2", "addressdetails": 1, **params},
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise GeocodingError(str(exc)) from exc

def _place(item):
    city = _place_name(item.get("address", {}))
    if not city:
        return None
    return {
        "city": city,
        "region": item["address"].get("state", ""),
        # The matched place's own position, never the user's coordinates.
        "lat": float(item["lat"]),
        "lon": float(item["lon"]),
    }

def forward(query):
    digest = hashlib.sha1(query.strip().lower().encode()).hexdigest()
    key = f"senior:fwd:{digest}"
    places = cache.get(key)
    if places is None:
        data = _request("/search", {"q": query, "limit": 5})
        places = [p for p in map(_place, data) if p]
        if places:
            cache.set(key, places, CACHE_SECONDS)
    return places
