"""SPEC 3 (checkpoint placement) and SPEC 4 (arrival times)."""

from bisect import bisect_right
from datetime import datetime, timedelta

from . import thresholds as t
from .geometry import point_at_mile
from .types import Checkpoint, LatLng, Route


def checkpoint_miles(total_miles: float, interval_miles: float) -> tuple[float, ...]:
    miles = [0.0]
    mile = float(interval_miles)
    while mile < total_miles - t.DESTINATION_MERGE_MILES:
        miles.append(mile)
        mile += interval_miles
    miles.append(total_miles)
    return tuple(miles)


def seconds_at_mile(route: Route, mile: float) -> float:
    """Router travel time to `mile`, interpolated between the route's time marks."""
    total = route.distance_miles
    fraction = 0.0 if total == 0 else min(1.0, max(0.0, mile / total))
    marks = route.time_marks
    i = bisect_right([f for f, _ in marks], fraction)
    if i >= len(marks):
        return marks[-1][1]
    (f0, s0), (f1, s1) = marks[i - 1], marks[i]
    return s0 if f1 == f0 else s0 + (s1 - s0) * (fraction - f0) / (f1 - f0)


def eta_at_mile(route: Route, mile: float, departure: datetime) -> datetime:
    return departure + timedelta(seconds=seconds_at_mile(route, mile))


def mile_at_seconds(route: Route, seconds: float) -> float:
    """Inverse of `seconds_at_mile`; clamps to the destination once arrived."""
    marks = route.time_marks
    if seconds <= 0:
        return 0.0
    if seconds >= marks[-1][1]:
        return route.distance_miles
    i = bisect_right([s for _, s in marks], seconds)
    (f0, s0), (f1, s1) = marks[i - 1], marks[i]
    fraction = f0 if s1 == s0 else f0 + (f1 - f0) * (seconds - s0) / (s1 - s0)
    return fraction * route.distance_miles


def truck_track(route: Route, hours: int) -> tuple[tuple[LatLng, ...], tuple[float, ...]]:
    """Truck position and mile at each whole hour 0..hours after departure (SPEC 10)."""
    miles = tuple(mile_at_seconds(route, h * 3600) for h in range(hours + 1))
    positions = tuple(point_at_mile(route.points, route.cumulative_miles, m) for m in miles)
    return positions, miles


def place_checkpoints(
    route: Route, interval_miles: float, departure: datetime
) -> tuple[Checkpoint, ...]:
    return tuple(
        Checkpoint(
            index=i,
            position=point_at_mile(route.points, route.cumulative_miles, mile),
            mile=mile,
            eta=eta_at_mile(route, mile, departure),
        )
        for i, mile in enumerate(checkpoint_miles(route.distance_miles, interval_miles))
    )
