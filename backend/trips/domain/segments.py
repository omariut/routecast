"""SPEC 7: each checkpoint owns the road nearest to it; route summary."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from .geometry import slice_between_miles
from .levels import RiskLevel
from .types import Checkpoint, Rating, Route, RouteSummary, Segment


def build_segments(
    route: Route, checkpoints: Sequence[Checkpoint], ratings: Sequence[Rating]
) -> tuple[Segment, ...]:
    miles = [c.mile for c in checkpoints]
    bounds = [0.0]
    bounds += [(a + b) / 2 for a, b in zip(miles, miles[1:], strict=False)]
    bounds.append(route.distance_miles)
    return tuple(
        Segment(
            checkpoint_index=checkpoint.index,
            from_mile=bounds[i],
            to_mile=bounds[i + 1],
            level=rating.level,
            geometry=slice_between_miles(
                route.points, route.cumulative_miles, bounds[i], bounds[i + 1]
            ),
        )
        for i, (checkpoint, rating) in enumerate(zip(checkpoints, ratings, strict=True))
    )


def summarize(
    route_id: str,
    route: Route,
    departure: datetime,
    segments: Sequence[Segment],
    ratings: Sequence[Rating],
) -> RouteSummary:
    miles_by_level = dict.fromkeys(RiskLevel, 0.0)
    unknown = 0.0
    for segment in segments:
        if segment.level is None:
            unknown += segment.miles
        else:
            miles_by_level[segment.level] += segment.miles
    known = sum(miles_by_level.values())
    weighted = sum(level.value * miles for level, miles in miles_by_level.items())
    average = weighted / known if known > 0 else None

    worst_index: int | None = None
    for i, rating in enumerate(ratings):
        if rating.level is not None and (
            worst_index is None or rating.level > ratings[worst_index].level
        ):
            worst_index = i

    return RouteSummary(
        route_id=route_id,
        distance_miles=route.distance_miles,
        duration_seconds=route.duration_seconds,
        arrival_at=departure + timedelta(seconds=route.duration_seconds),
        miles_by_level=miles_by_level,
        unknown_miles=unknown,
        average_risk=average,
        worst_checkpoint_index=worst_index,
        worst_reason=None if worst_index is None else ratings[worst_index].reason,
    )
