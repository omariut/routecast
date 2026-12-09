"""Domain values to response dictionaries. The only place API field names are written."""

from datetime import UTC, datetime
from typing import Any

from trips.domain import thresholds as t
from trips.domain.geometry import simplify
from trips.domain.notices import HEATMAP_UNAVAILABLE_MESSAGE
from trips.domain.types import Heatmap, LatLng, Level, Place, RoutePlan, TripPlan

COORD_DECIMALS = 5
MILES_DECIMALS = 2


def _pos(p: LatLng) -> list[float]:
    return [round(p.lng, COORD_DECIMALS), round(p.lat, COORD_DECIMALS)]


def _time(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _level(level: Level) -> str | None:
    return None if level is None else level.name


def _miles(value: float) -> float:
    return round(value, MILES_DECIMALS)


def _num(value: float | None, decimals: int = 2) -> float | None:
    return None if value is None else round(value, decimals)


def present_places(places: list[Place]) -> dict[str, Any]:
    return {"places": [{"label": p.label, "position": _pos(p.position)} for p in places]}


def _route(plan: RoutePlan, rank: int) -> dict[str, Any]:
    s = plan.summary
    return {
        "id": plan.route_id,
        "rank": rank,
        "summary": {
            "distance_miles": _miles(s.distance_miles),
            "duration_seconds": round(s.duration_seconds),
            "arrival_at": _time(s.arrival_at),
            "miles_by_level": {lv.name: _miles(m) for lv, m in s.miles_by_level.items()},
            "unknown_miles": _miles(s.unknown_miles),
            "average_risk": _num(s.average_risk),
            "worst_checkpoint_index": s.worst_checkpoint_index,
            "worst_reason": s.worst_reason,
        },
        "checkpoints": [
            {
                "index": c.index,
                "position": _pos(c.position),
                "mile": _miles(c.mile),
                "eta": _time(c.eta),
                "wind_sustained_mph": _num(cond.wind_sustained_mph, 1),
                "wind_gust_mph": _num(cond.wind_gust_mph, 1),
                "wind_mph": _num(rating.wind_mph, 1),
                "rain_in_per_hr": _num(cond.rain_in_per_hr),
                "snow_in_per_hr": _num(cond.snow_in_per_hr),
                "level": _level(rating.level),
                "driver": rating.driver,
                "reason": rating.reason,
            }
            for c, cond, rating in zip(plan.checkpoints, plan.conditions, plan.ratings, strict=True)
        ],
        "segments": [
            {
                "checkpoint_index": seg.checkpoint_index,
                "from_mile": _miles(seg.from_mile),
                "to_mile": _miles(seg.to_mile),
                "miles": _miles(seg.miles),
                "level": _level(seg.level),
                "geometry": [
                    _pos(p) for p in simplify(seg.geometry, t.DRAWN_GEOMETRY_TOLERANCE_MILES)
                ],
            }
            for seg in plan.segments
        ],
        "truck_positions": [_pos(p) for p in plan.truck_positions],
        "truck_miles": [_miles(m) for m in plan.truck_miles],
    }


def present_plan(plan: TripPlan) -> dict[str, Any]:
    rec = plan.recommendation
    ranks = {route_id: i + 1 for i, route_id in enumerate(rec.ranking)}
    ok = rec.status == "ok"
    sw, ne = plan.bounds
    return {
        "status": rec.status,
        "recommended_route_id": rec.route_id if ok else None,
        "least_bad_route_id": None if ok else rec.route_id,
        "reason": rec.reason,
        "bounds": [_pos(sw), _pos(ne)],
        "notices": [
            {"code": n.code, "severity": n.severity, "route_id": n.route_id, "message": n.message}
            for n in plan.notices
        ],
        "routes": [_route(p, ranks[p.route_id]) for p in plan.routes],
    }


def _level_char(level: Level) -> str:
    return "x" if level is None else str(int(level))


def present_heatmap(heatmap: Heatmap) -> dict[str, Any]:
    if not heatmap.available:
        return {"status": "unavailable", "message": HEATMAP_UNAVAILABLE_MESSAGE}
    body: dict[str, Any] = {
        "status": "ok",
        "cell_size_degrees": heatmap.cell_size_degrees,
        "points": [_pos(p) for p in heatmap.points],
        "levels_by_hour": [
            "".join(_level_char(lv) for lv in hour) for hour in heatmap.levels_by_hour
        ],
    }
    if heatmap.notice:
        body["notice"] = heatmap.notice
    return body
