"""Batched, cached forecasts for a set of points over one window (SPEC 5).

Shared by the trip plan and the heatmap, so both use the same window and cache.
"""

from collections.abc import Iterable
from datetime import datetime

from django.core.cache import cache

from trips.domain import thresholds as t
from trips.domain.errors import ProviderError, RateLimited
from trips.domain.forecast import snap_to_grid
from trips.domain.notices import WeatherProblem
from trips.domain.types import HourlySeries, LatLng
from trips.providers.weather import is_demo, weather_source


def _key(cell: LatLng, start: datetime, end: datetime) -> str:
    return f"wx:{cell.lat:.1f},{cell.lng:.1f}:{start:%Y%m%d%H}:{end:%Y%m%d%H}"


def forecasts(
    points: Iterable[LatLng], start: datetime, end: datetime
) -> tuple[dict[LatLng, HourlySeries], WeatherProblem]:
    """Series keyed by snapped grid cell. If the weather request fails, no series is
    returned at all, so every point is UNKNOWN (SPEC 5), cached cells included."""
    cells = sorted({snap_to_grid(p) for p in points}, key=lambda c: (c.lat, c.lng))
    fetch = weather_source()
    if is_demo():
        return fetch(cells, start, end), None

    result: dict[LatLng, HourlySeries] = {}
    missing = []
    cached = cache.get_many([_key(c, start, end) for c in cells])
    for cell in cells:
        series = cached.get(_key(cell, start, end))
        if series is None:
            missing.append(cell)
        else:
            result[cell] = series
    if not missing:
        return result, None
    try:
        fresh = fetch(missing, start, end)
    except RateLimited:
        return {}, "rate_limited"
    except ProviderError:
        return {}, "failed"
    cache.set_many({_key(c, start, end): s for c, s in fresh.items()}, t.FORECAST_CACHE_SECONDS)
    result.update(fresh)
    return result, None
