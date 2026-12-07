"""Place suggestions: TomTom Search, or Open-Meteo geocoding when the TomTom key
is not entitled to Search (HTTP 403)."""

import logging

from django.core.cache import cache

from trips.domain import thresholds as t
from trips.domain.errors import ProviderError
from trips.domain.types import Place
from trips.providers import open_meteo, tomtom

log = logging.getLogger(__name__)


def search_places(query: str) -> list[Place]:
    key = f"places:{query.strip().lower()}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        places = tomtom.search_places(query)
    except ProviderError as error:
        if error.status != 403:
            raise
        log.warning("TomTom Search is not enabled for this key; using Open-Meteo geocoding.")
        places = open_meteo.search_places(query)
    cache.set(key, places, t.PLACE_CACHE_SECONDS)
    return places
