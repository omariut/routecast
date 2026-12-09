"""Every rule number and tunable value, defined once (SPEC sections 1-10)."""

from dataclasses import dataclass
from typing import Literal

from .levels import RiskLevel

LOW = RiskLevel.LOW
MODERATE = RiskLevel.MODERATE
HIGH = RiskLevel.HIGH
SEVERE = RiskLevel.SEVERE
NO_TRAVEL = RiskLevel.NO_TRAVEL


@dataclass(frozen=True)
class Band:
    lower: float
    level: RiskLevel
    inclusive: bool = True  # value >= lower when True, value > lower when False


@dataclass(frozen=True)
class LoadRule:
    wind_level: RiskLevel  # applies when wind alone is rated this level
    load_over_lb: int  # strict greater-than
    becomes: RiskLevel


# SPEC 6: rating bands. Below the first band is LOW.
WIND_BANDS = (Band(25, MODERATE), Band(35, HIGH), Band(45, SEVERE), Band(55, NO_TRAVEL))
RAIN_BANDS = (
    Band(0.10, MODERATE),
    Band(0.25, HIGH),
    Band(0.50, SEVERE),
    Band(1.00, NO_TRAVEL, inclusive=False),
)
SNOW_BANDS = (
    Band(0.5, MODERATE),
    Band(1.0, HIGH),
    Band(2.0, SEVERE),
    Band(3.0, NO_TRAVEL, inclusive=False),
)
LOAD_RULES = (LoadRule(SEVERE, 30_000, NO_TRAVEL), LoadRule(HIGH, 40_000, SEVERE))

# SPEC 5: which wind value is rated. "gust" = max(sustained, gust).
WIND_BASIS: Literal["gust", "sustained"] = "gust"

# SPEC 1: inputs.
MIN_LOAD_LB = 0
MAX_LOAD_LB = 80_000
INTERVALS_MILES = (10, 25, 50)
DEFAULT_INTERVAL_MILES = 50
MAX_DEPARTURE_DAYS_AHEAD = 10
DEPARTURE_GRACE_SECONDS = 5 * 60  # a time picked "now" is still valid when submitted
SAME_PLACE_MILES = 0.5  # origin and destination closer than this are the same place

# SPEC 2: routing.
TARE_LB = 33_000
MAX_GROSS_LB = 80_000
MAX_ROUTES = 3
ROUTER_ALTERNATIVES = 2
FALLBACK_MAX_SLOWDOWN_FRACTION = 0.25
DUPLICATE_OVERLAP_FRACTION = 0.9
DUPLICATE_PROXIMITY_MILES = 0.5
DUPLICATE_SAMPLE_MILES = 1.0  # spacing of points compared when testing overlap

# SPEC 3 and 4: checkpoints and arrival times.
DESTINATION_MERGE_MILES = 0.1
CONTINUOUS_DRIVING_NOTICE_SECONDS = 11 * 3600

# SPEC 5: weather.
FORECAST_GRID_DEGREES = 0.1
FORECAST_CACHE_SECONDS = 60 * 60

# SPEC 8: ranking.
AVG_RISK_PRECISION = 1
MILES_RANK_PRECISION = 1  # mile totals compared at 0.1 mile so float noise never decides

# SPEC 10: heatmap.
HEATMAP_HOURS = 48
HEATMAP_CORRIDOR_MILES = 50
HEATMAP_LATTICE_STEPS_DEGREES = (0.2, 0.5, 1.0, 2.0)
HEATMAP_MAX_POINTS = 250
CORRIDOR_SAMPLE_MILES = 5.0  # route thinning used for corridor distance checks

# Presentation: drawn segment lines are simplified to this tolerance. Calculations
# always use the full route geometry.
DRAWN_GEOMETRY_TOLERANCE_MILES = 0.005

# Caching (ARCHITECTURE).
PLACE_CACHE_SECONDS = 24 * 60 * 60
ROUTE_CACHE_SECONDS = 60 * 60
