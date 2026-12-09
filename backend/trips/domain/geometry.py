"""Distances along polylines on the earth's surface, in miles."""

import math
from bisect import bisect_right
from collections.abc import Sequence

from .types import LatLng

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(a: LatLng, b: LatLng) -> float:
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    dlat = lat2 - lat1
    dlng = math.radians(b.lng - a.lng)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(h)))


def cumulative_miles(points: Sequence[LatLng]) -> tuple[float, ...]:
    total = 0.0
    out = [0.0]
    for prev, cur in zip(points, points[1:], strict=False):
        total += haversine_miles(prev, cur)
        out.append(total)
    return tuple(out)


def _lerp(a: LatLng, b: LatLng, f: float) -> LatLng:
    return LatLng(a.lat + (b.lat - a.lat) * f, a.lng + (b.lng - a.lng) * f)


def point_at_mile(points: Sequence[LatLng], cumulative: Sequence[float], mile: float) -> LatLng:
    if mile <= 0:
        return points[0]
    if mile >= cumulative[-1]:
        return points[-1]
    i = bisect_right(cumulative, mile)  # cumulative[i-1] <= mile < cumulative[i]
    span = cumulative[i] - cumulative[i - 1]
    f = 0.0 if span == 0 else (mile - cumulative[i - 1]) / span
    return _lerp(points[i - 1], points[i], f)


def slice_between_miles(
    points: Sequence[LatLng], cumulative: Sequence[float], start: float, end: float
) -> tuple[LatLng, ...]:
    """The part of the line from `start` to `end` miles, with interpolated ends."""
    inner = [p for p, m in zip(points, cumulative, strict=True) if start < m < end]
    return (
        point_at_mile(points, cumulative, start),
        *inner,
        point_at_mile(points, cumulative, end),
    )


def resample(
    points: Sequence[LatLng], cumulative: Sequence[float], spacing_miles: float
) -> tuple[LatLng, ...]:
    """Points every `spacing_miles` along the line, plus the last point."""
    total = cumulative[-1]
    count = max(1, int(total // spacing_miles))
    samples = [point_at_mile(points, cumulative, i * spacing_miles) for i in range(count + 1)]
    if samples[-1] != points[-1]:
        samples.append(points[-1])
    return tuple(samples)


def _to_local_xy(p: LatLng, origin_lat: float) -> tuple[float, float]:
    """Equirectangular projection in miles; accurate at the few-mile scale used here."""
    k = math.pi / 180 * EARTH_RADIUS_MILES
    return p.lng * k * math.cos(math.radians(origin_lat)), p.lat * k


def distance_to_line_miles(p: LatLng, line: Sequence[LatLng]) -> float:
    """Shortest distance from a point to a polyline (approximate, local projection)."""
    px, py = _to_local_xy(p, p.lat)
    best = math.inf
    if len(line) == 1:
        return haversine_miles(p, line[0])
    for a, b in zip(line, line[1:], strict=False):
        ax, ay = _to_local_xy(a, p.lat)
        bx, by = _to_local_xy(b, p.lat)
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        f = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
        cx, cy = ax + f * dx, ay + f * dy
        best = min(best, math.hypot(px - cx, py - cy))
    return best


def _offset_miles(p: LatLng, a: LatLng, b: LatLng) -> float:
    """Distance from `p` to the straight segment a-b (local projection)."""
    px, py = _to_local_xy(p, a.lat)
    ax, ay = _to_local_xy(a, a.lat)
    bx, by = _to_local_xy(b, a.lat)
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    f = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
    return math.hypot(px - (ax + f * dx), py - (ay + f * dy))


def simplify(points: Sequence[LatLng], tolerance_miles: float) -> tuple[LatLng, ...]:
    """Douglas-Peucker: drop points that lie within `tolerance_miles` of the simplified
    line. Both ends are kept. For drawing only; calculations use the full line."""
    if len(points) < 3:
        return tuple(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        best, index = 0.0, -1
        for i in range(first + 1, last):
            d = _offset_miles(points[i], points[first], points[last])
            if d > best:
                best, index = d, i
        if index != -1 and best > tolerance_miles:
            keep[index] = True
            stack.extend(((first, index), (index, last)))
    return tuple(p for p, k in zip(points, keep, strict=True) if k)
