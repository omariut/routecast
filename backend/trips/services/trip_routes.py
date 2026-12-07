"""The cached set of kept routes for a trip (SPEC 2)."""

from datetime import UTC, datetime

from django.core.cache import cache

from trips.domain import thresholds as t
from trips.domain.errors import ProviderError, RateLimited
from trips.domain.routes import add_distinct
from trips.domain.types import Route, TripRequest
from trips.domain.units import lb_to_kg
from trips.providers import tomtom

FALLBACKS: tuple[dict[str, str], ...] = (
    {"route_type": "shortest"},
    {"avoid": "motorways"},
)


def gross_weight_kg(load_lb: int) -> float:
    return lb_to_kg(min(load_lb + t.TARE_LB, t.MAX_GROSS_LB))


def cache_key(request: TripRequest) -> str:
    o, d = request.origin.position, request.destination.position
    return (
        f"routes:{o.lat:.5f},{o.lng:.5f}:{d.lat:.5f},{d.lng:.5f}:"
        f"{request.departure.isoformat()}:{request.load_lb}"
    )


def trip_routes(request: TripRequest) -> tuple[Route, ...]:
    key = cache_key(request)
    cached = cache.get(key)
    if cached is not None:
        return cached

    common = {
        "origin": request.origin.position,
        "destination": request.destination.position,
        "departure": request.departure,
        "gross_weight_kg": gross_weight_kg(request.load_lb),
        "depart_at_future": request.departure > datetime.now(UTC),
    }
    found = tomtom.truck_routes(**common)  # NoRouteFound / ProviderError propagate
    kept = add_distinct((), found, False, min(r.duration_seconds for r in found))

    for extra in FALLBACKS:
        if len(kept) >= t.MAX_ROUTES:
            break
        try:
            batch = tomtom.truck_routes(**common, **extra)
        except RateLimited:
            break
        except ProviderError:
            continue  # a failed fallback only means fewer options
        found += batch
        kept = add_distinct(kept, batch, True, min(r.duration_seconds for r in found))

    cache.set(key, kept, t.ROUTE_CACHE_SECONDS)
    return kept
