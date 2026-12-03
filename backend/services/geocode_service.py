"""
Free on-demand geocoding service using OpenStreetMap Nominatim.

Complies with the Nominatim Usage Policy:
- On-demand single-query lookups only (no bulk geocoding or live autocomplete).
- Enforces <= 1 request per second across the application.
- Sends a clear identifying User-Agent header.
- Caches responses in memory to avoid repeated lookups.
- Includes OpenStreetMap ODbL attribution.
"""

import threading
import time
from typing import Dict

import httpx

from models import GeocodeResult

NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_USER_AGENT = "EstateFinder/1.0 (local-real-estate-platform)"
OSM_ATTRIBUTION = "Data © OpenStreetMap contributors (ODbL)"
MIN_REQUEST_INTERVAL_SECONDS = 1.1

_rate_lock = threading.Lock()
_last_request_ts = 0.0
_geocode_cache: Dict[str, GeocodeResult] = {}


class GeocodeNotFoundError(LookupError):
    """Raised when Nominatim finds no matching coordinates for a query."""


class GeocodeServiceUnavailableError(RuntimeError):
    """Raised when Nominatim is unreachable or returns an upstream error."""


def geocode_indian_location(query: str) -> GeocodeResult:
    """Resolve an Indian locality or address string into WGS84 coordinates."""
    normalized = " ".join(query.strip().split())
    if len(normalized) < 2:
        raise ValueError("Location query must be at least 2 characters.")

    cache_key = normalized.lower()
    if cache_key in _geocode_cache:
        return _geocode_cache[cache_key]

    global _last_request_ts
    with _rate_lock:
        # Re-check cache after acquiring lock
        if cache_key in _geocode_cache:
            return _geocode_cache[cache_key]

        elapsed = time.monotonic() - _last_request_ts
        if elapsed < MIN_REQUEST_INTERVAL_SECONDS:
            time.sleep(MIN_REQUEST_INTERVAL_SECONDS - elapsed)

        try:
            response = httpx.get(
                NOMINATIM_SEARCH_URL,
                params={
                    "q": normalized,
                    "format": "jsonv2",
                    "limit": 1,
                    "countrycodes": "in",
                },
                headers={
                    "User-Agent": NOMINATIM_USER_AGENT,
                    "Accept": "application/json",
                },
                timeout=8.0,
            )
            _last_request_ts = time.monotonic()
        except httpx.HTTPError as exc:
            _last_request_ts = time.monotonic()
            raise GeocodeServiceUnavailableError(
                "Unable to reach OpenStreetMap Nominatim geocoding service."
            ) from exc

    if response.status_code == 429:
        raise GeocodeServiceUnavailableError(
            "Geocoding rate limit reached. Please wait a moment and try again, or pick a point directly on the map."
        )
    if response.status_code >= 400:
        raise GeocodeServiceUnavailableError(
            "OpenStreetMap Nominatim returned an error while looking up that location."
        )

    results = response.json()
    if not results:
        raise GeocodeNotFoundError(
            "No matching Indian coordinates found for that location. Try adding city/state or click the map."
        )

    top = results[0]
    geocode_result = GeocodeResult(
        query=normalized,
        latitude=round(float(top["lat"]), 6),
        longitude=round(float(top["lon"]), 6),
        display_name=top.get("display_name", normalized),
        attribution=OSM_ATTRIBUTION,
    )
    _geocode_cache[cache_key] = geocode_result
    return geocode_result
