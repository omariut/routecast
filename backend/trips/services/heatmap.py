"""Use case: corridor heatmap for hours 0-48 (SPEC 10)."""

from datetime import timedelta

from trips.domain import thresholds as t
from trips.domain.forecast import conditions_at, forecast_window, snap_to_grid
from trips.domain.grid import corridor_points
from trips.domain.notices import DEMO_WEATHER_MESSAGE
from trips.domain.rating import rate
from trips.domain.types import Heatmap, TripRequest
from trips.providers.weather import is_demo

from .forecasts import forecasts
from .trip_routes import trip_routes


def build_heatmap(request: TripRequest) -> Heatmap:
    routes = trip_routes(request)
    departure = request.departure
    start, end = forecast_window(
        departure, (departure + timedelta(seconds=r.duration_seconds) for r in routes)
    )
    step, points = corridor_points(
        routes,
        t.HEATMAP_CORRIDOR_MILES,
        t.HEATMAP_LATTICE_STEPS_DEGREES,
        t.HEATMAP_MAX_POINTS,
        t.CORRIDOR_SAMPLE_MILES,
    )
    series, problem = forecasts(points, start, end)
    if problem:
        return Heatmap(available=False)
    hours = [departure + timedelta(hours=h) for h in range(t.HEATMAP_HOURS + 1)]
    levels = tuple(
        tuple(
            rate(conditions_at(series.get(snap_to_grid(p)), hour), request.load_lb).level
            for p in points
        )
        for hour in hours
    )
    return Heatmap(
        available=True,
        cell_size_degrees=step,
        points=points,
        levels_by_hour=levels,
        notice=DEMO_WEATHER_MESSAGE if is_demo() else None,
    )
