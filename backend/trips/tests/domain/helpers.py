"""Builders for test routes and summaries."""

from datetime import UTC, datetime

from trips.domain.levels import RiskLevel
from trips.domain.routes import build_route
from trips.domain.types import LatLng, Rating, RouteSummary

DEPARTURE = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)
MILES_PER_DEGREE_LAT = 69.0934  # along a meridian, for the earth radius used in geometry


def straight_route(miles: float, duration_seconds: float = 3600.0, steps: int = 20):
    """A route due north from (35, -100), `miles` long, with even timing."""
    deg = miles / MILES_PER_DEGREE_LAT
    points = [LatLng(35 + deg * i / steps, -100.0) for i in range(steps + 1)]
    return build_route(points, duration_seconds, [(0.0, 0.0), (1.0, duration_seconds)])


def rating(level: RiskLevel | None) -> Rating:
    label = "Unknown" if level is None else level.label
    return Rating(level, None, f"{label}: test", 10.0)


def summary(
    route_id: str,
    severe: float = 0,
    high: float = 0,
    no_travel: float = 0,
    average: float | None = 0.0,
    duration_seconds: float = 3600,
    distance: float = 500,
) -> RouteSummary:
    miles = dict.fromkeys(RiskLevel, 0.0)
    miles[RiskLevel.SEVERE] = severe
    miles[RiskLevel.HIGH] = high
    miles[RiskLevel.NO_TRAVEL] = no_travel
    miles[RiskLevel.LOW] = distance - severe - high - no_travel
    return RouteSummary(
        route_id=route_id,
        distance_miles=distance,
        duration_seconds=duration_seconds,
        arrival_at=DEPARTURE,
        miles_by_level=miles,
        unknown_miles=0.0,
        average_risk=average,
        worst_checkpoint_index=None,
        worst_reason=None,
    )
