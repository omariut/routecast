"""SPEC 2, 4 and 5: notices shown with the results. Messages are written here only."""

from collections.abc import Sequence
from typing import Literal

from . import thresholds as t
from .rating import fmt_number
from .types import Notice, RouteSummary

WeatherProblem = Literal["rate_limited", "failed"] | None

DEMO_WEATHER_MESSAGE = "Demo weather: generated sample data, not a real forecast."
HEATMAP_UNAVAILABLE_MESSAGE = "Heatmap temporarily unavailable."
_WEATHER_MESSAGES = {
    "rate_limited": "Weather data limit reached. Weather is shown as Unknown; try again later.",
    "failed": "Weather data is temporarily unavailable. Weather is shown as Unknown.",
}


def trip_notices(
    summaries: Sequence[RouteSummary], weather_problem: WeatherProblem, demo_weather: bool
) -> tuple[Notice, ...]:
    notices: list[Notice] = []
    if weather_problem:
        notices.append(Notice("weather_unavailable", _WEATHER_MESSAGES[weather_problem], "warning"))
    if demo_weather:
        notices.append(Notice("demo_weather", DEMO_WEATHER_MESSAGE, "info"))
    if len(summaries) < t.MAX_ROUTES:
        count = len(summaries)
        noun = "route was" if count == 1 else "routes were"
        notices.append(
            Notice("fewer_routes", f"Only {count} distinct {noun} found for this trip.", "info")
        )
    hours = fmt_number(t.CONTINUOUS_DRIVING_NOTICE_SECONDS / 3600)
    for s in summaries:
        if s.duration_seconds > t.CONTINUOUS_DRIVING_NOTICE_SECONDS:
            notices.append(
                Notice(
                    "continuous_driving",
                    f"Driving time exceeds {hours} hours. Arrival times assume continuous "
                    "driving with no rest stops.",
                    "info",
                    route_id=s.route_id,
                )
            )
    return tuple(notices)
