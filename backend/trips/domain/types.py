"""Plain, immutable domain values. Units are in field names; times are UTC."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from . import thresholds as t
from .levels import RiskLevel

Level = RiskLevel | None  # None means UNKNOWN


@dataclass(frozen=True)
class LatLng:
    lat: float
    lng: float


@dataclass(frozen=True)
class Place:
    label: str
    position: LatLng


@dataclass(frozen=True)
class TripRequest:
    origin: Place
    destination: Place
    departure: datetime  # UTC
    load_lb: int
    interval_miles: int = t.DEFAULT_INTERVAL_MILES


@dataclass(frozen=True)
class Route:
    """A route as the domain sees it.

    `cumulative_miles[i]` is the distance along the geometry to `points[i]`.
    `time_marks` are (fraction of distance, seconds from departure) pairs,
    ascending, starting at (0, 0) and ending at (1, duration_seconds).
    """

    points: tuple[LatLng, ...]
    cumulative_miles: tuple[float, ...]
    duration_seconds: float
    time_marks: tuple[tuple[float, float], ...]

    @property
    def distance_miles(self) -> float:
        return self.cumulative_miles[-1]


@dataclass(frozen=True)
class Conditions:
    wind_sustained_mph: float | None
    wind_gust_mph: float | None
    rain_in_per_hr: float | None
    snow_in_per_hr: float | None


UNKNOWN_CONDITIONS = Conditions(None, None, None, None)

HourlySeries = dict[datetime, Conditions]


@dataclass(frozen=True)
class Rating:
    level: Level
    driver: Literal["wind", "rain", "snow"] | None
    reason: str
    wind_mph: float | None  # the rated wind value under WIND_BASIS


@dataclass(frozen=True)
class Checkpoint:
    index: int
    position: LatLng
    mile: float
    eta: datetime


@dataclass(frozen=True)
class Segment:
    checkpoint_index: int
    from_mile: float
    to_mile: float
    level: Level
    geometry: tuple[LatLng, ...]

    @property
    def miles(self) -> float:
        return self.to_mile - self.from_mile


@dataclass(frozen=True)
class RouteSummary:
    route_id: str
    distance_miles: float
    duration_seconds: float
    arrival_at: datetime
    miles_by_level: dict[RiskLevel, float]
    unknown_miles: float
    average_risk: float | None
    worst_checkpoint_index: int | None
    worst_reason: str | None


@dataclass(frozen=True)
class Recommendation:
    status: Literal["ok", "do_not_depart"]
    route_id: str  # recommended, or least bad when status is do_not_depart
    ranking: tuple[str, ...]  # route ids, best first
    reason: str


@dataclass(frozen=True)
class Notice:
    code: Literal["fewer_routes", "continuous_driving", "weather_unavailable", "demo_weather"]
    message: str
    severity: Literal["info", "warning"]
    route_id: str | None = None


@dataclass(frozen=True)
class RoutePlan:
    route_id: str
    route: Route
    checkpoints: tuple[Checkpoint, ...]
    conditions: tuple[Conditions, ...]
    ratings: tuple[Rating, ...]
    segments: tuple[Segment, ...]
    summary: RouteSummary
    truck_positions: tuple[LatLng, ...]
    truck_miles: tuple[float, ...]


@dataclass(frozen=True)
class TripPlan:
    routes: tuple[RoutePlan, ...]
    recommendation: Recommendation
    notices: tuple[Notice, ...]
    bounds: tuple[LatLng, LatLng]  # south-west, north-east


@dataclass(frozen=True)
class Heatmap:
    available: bool
    cell_size_degrees: float = 0.0
    points: tuple[LatLng, ...] = ()
    levels_by_hour: tuple[tuple[Level, ...], ...] = field(default_factory=tuple)
    notice: str | None = None
