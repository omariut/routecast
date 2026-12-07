"""Use case: plan a trip (SPEC 2-8). Sequencing only; rules live in domain."""

from datetime import timedelta

from trips.domain import thresholds as t
from trips.domain.checkpoints import place_checkpoints, truck_track
from trips.domain.forecast import conditions_at, forecast_window, snap_to_grid
from trips.domain.notices import trip_notices
from trips.domain.rating import rate
from trips.domain.recommendation import recommend
from trips.domain.segments import build_segments, summarize
from trips.domain.types import LatLng, RoutePlan, TripPlan, TripRequest
from trips.providers.weather import is_demo

from .forecasts import forecasts
from .trip_routes import trip_routes

ROUTE_IDS = "ABCDEFGHIJ"[: t.MAX_ROUTES]


def plan_trip(request: TripRequest) -> TripPlan:
    routes = trip_routes(request)
    departure = request.departure
    checkpoints = [place_checkpoints(r, request.interval_miles, departure) for r in routes]
    start, end = forecast_window(
        departure, (departure + timedelta(seconds=r.duration_seconds) for r in routes)
    )
    series, problem = forecasts((c.position for cps in checkpoints for c in cps), start, end)

    plans = []
    for route_id, route, cps in zip(ROUTE_IDS[: len(routes)], routes, checkpoints, strict=True):
        conditions = tuple(conditions_at(series.get(snap_to_grid(c.position)), c.eta) for c in cps)
        ratings = tuple(rate(c, request.load_lb) for c in conditions)
        segments = build_segments(route, cps, ratings)
        positions, miles = truck_track(route, t.HEATMAP_HOURS)
        plans.append(
            RoutePlan(
                route_id=route_id,
                route=route,
                checkpoints=cps,
                conditions=conditions,
                ratings=ratings,
                segments=segments,
                summary=summarize(route_id, route, departure, segments, ratings),
                truck_positions=positions,
                truck_miles=miles,
            )
        )

    summaries = [p.summary for p in plans]
    all_points = [p for r in routes for p in r.points]
    bounds = (
        LatLng(min(p.lat for p in all_points), min(p.lng for p in all_points)),
        LatLng(max(p.lat for p in all_points), max(p.lng for p in all_points)),
    )
    return TripPlan(
        routes=tuple(plans),
        recommendation=recommend(summaries),
        notices=trip_notices(summaries, problem, is_demo()),
        bounds=bounds,
    )
