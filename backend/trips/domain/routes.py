"""Building routes and choosing route options (SPEC 2)."""

import math
from collections import defaultdict
from collections.abc import Sequence

from . import thresholds as t
from .geometry import EARTH_RADIUS_MILES, cumulative_miles, haversine_miles, resample
from .types import LatLng, Route

_BUCKET_DEGREES = 0.01  # index cell size; lookups widen with latitude (see _reach)
_MILES_PER_DEGREE = math.pi / 180 * EARTH_RADIUS_MILES


def build_route(
    points: Sequence[LatLng],
    duration_seconds: float,
    time_marks: Sequence[tuple[float, float]] = (),
) -> Route:
    """A route from its geometry, total duration and optional intermediate timing.

    Time marks are (fraction of distance, seconds). Without them, time scales
    with distance (SPEC 4).
    """
    marks = sorted({(0.0, 0.0), (1.0, float(duration_seconds)), *time_marks})
    monotone = [marks[0]]
    for fraction, seconds in marks[1:]:
        if fraction > monotone[-1][0] and seconds >= monotone[-1][1]:
            monotone.append((fraction, seconds))
    if monotone[-1] != (1.0, float(duration_seconds)):
        monotone.append((1.0, float(duration_seconds)))
    return Route(
        points=tuple(points),
        cumulative_miles=cumulative_miles(points),
        duration_seconds=float(duration_seconds),
        time_marks=tuple(monotone),
    )


def _bucket(p: LatLng) -> tuple[int, int]:
    return round(p.lat / _BUCKET_DEGREES), round(p.lng / _BUCKET_DEGREES)


def _index(route: Route) -> dict[tuple[int, int], list[LatLng]]:
    index: dict[tuple[int, int], list[LatLng]] = defaultdict(list)
    for p in resample(route.points, route.cumulative_miles, t.DUPLICATE_PROXIMITY_MILES / 2):
        index[_bucket(p)].append(p)
    return index


def _reach(cell_miles: float) -> int:
    """Neighbouring cells to search so every point within the proximity is found."""
    return math.ceil(t.DUPLICATE_PROXIMITY_MILES / cell_miles)


def _near(p: LatLng, index: dict[tuple[int, int], list[LatLng]]) -> bool:
    bi, bj = _bucket(p)
    lat_cell_miles = _BUCKET_DEGREES * _MILES_PER_DEGREE
    lng_cell_miles = lat_cell_miles * max(math.cos(math.radians(p.lat)), 1e-6)
    lat_reach, lng_reach = _reach(lat_cell_miles), _reach(lng_cell_miles)
    return any(
        haversine_miles(p, q) <= t.DUPLICATE_PROXIMITY_MILES
        for di in range(-lat_reach, lat_reach + 1)
        for dj in range(-lng_reach, lng_reach + 1)
        for q in index.get((bi + di, bj + dj), ())
    )


def is_near_duplicate(candidate: Route, kept: Route) -> bool:
    samples = resample(candidate.points, candidate.cumulative_miles, t.DUPLICATE_SAMPLE_MILES)
    index = _index(kept)
    close = sum(1 for p in samples if _near(p, index))
    return close / len(samples) >= t.DUPLICATE_OVERLAP_FRACTION


def is_too_slow(fallback: Route, fastest_seconds: float) -> bool:
    return fallback.duration_seconds > fastest_seconds * (1 + t.FALLBACK_MAX_SLOWDOWN_FRACTION)


def add_distinct(
    kept: Sequence[Route],
    candidates: Sequence[Route],
    from_fallback: bool,
    fastest_seconds: float,
) -> tuple[Route, ...]:
    """Append candidates that are not near-duplicates (and, for fallbacks, not too slow)."""
    result = list(kept)
    for candidate in candidates:
        if len(result) >= t.MAX_ROUTES:
            break
        if from_fallback and is_too_slow(candidate, fastest_seconds):
            continue
        if any(is_near_duplicate(candidate, other) for other in result):
            continue
        result.append(candidate)
    return tuple(result)
