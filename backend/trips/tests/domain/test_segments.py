import pytest

from trips.domain.checkpoints import place_checkpoints
from trips.domain.levels import RiskLevel as L
from trips.domain.segments import build_segments, summarize
from trips.domain.types import Checkpoint

from .helpers import DEPARTURE, rating, straight_route


def checkpoints_at(miles):
    return [Checkpoint(i, None, m, DEPARTURE) for i, m in enumerate(miles)]  # type: ignore[arg-type]


def test_each_checkpoint_owns_the_road_nearest_to_it():
    route = straight_route(120)
    cps = checkpoints_at([0, 50, 100, route.distance_miles])
    segments = build_segments(route, cps, [rating(L.LOW)] * 4)
    spans = [(s.from_mile, s.to_mile) for s in segments]
    total = route.distance_miles
    assert total == pytest.approx(120, abs=1e-3)
    expected = [(0, 25), (25, 75), (75, (100 + total) / 2), ((100 + total) / 2, total)]
    assert spans == [pytest.approx(pair) for pair in expected]
    assert spans[3][0] == pytest.approx(110, abs=1e-3)
    assert [s.checkpoint_index for s in segments] == [0, 1, 2, 3]


def test_segment_takes_its_checkpoint_level_and_unknown_stays_unknown():
    route = straight_route(100)
    cps = place_checkpoints(route, 50, DEPARTURE)
    segments = build_segments(route, cps, [rating(L.SEVERE), rating(None), rating(L.LOW)])
    assert [s.level for s in segments] == [L.SEVERE, None, L.LOW]


def test_segment_geometry_covers_its_span():
    route = straight_route(100)
    cps = place_checkpoints(route, 50, DEPARTURE)
    segments = build_segments(route, cps, [rating(L.LOW)] * 3)
    assert segments[0].geometry[0] == route.points[0]
    assert segments[-1].geometry[-1] == route.points[-1]
    assert segments[0].geometry[-1] == segments[1].geometry[0]


def test_level_miles_plus_unknown_equal_distance_and_average_excludes_unknown():
    route = straight_route(100)
    cps = place_checkpoints(route, 25, DEPARTURE)  # 0, 25, 50, 75, 100
    ratings = [rating(L.LOW), rating(L.HIGH), rating(None), rating(L.SEVERE), rating(L.LOW)]
    segments = build_segments(route, cps, ratings)
    s = summarize("A", route, DEPARTURE, segments, ratings)

    assert s.miles_by_level[L.LOW] == pytest.approx(12.5 + 12.5)
    assert s.miles_by_level[L.HIGH] == pytest.approx(25)
    assert s.miles_by_level[L.SEVERE] == pytest.approx(25)
    assert s.unknown_miles == pytest.approx(25)
    assert sum(s.miles_by_level.values()) + s.unknown_miles == pytest.approx(s.distance_miles)
    # (25 x 0 + 25 x 2 + 25 x 3) / 75 known miles
    assert s.average_risk == pytest.approx(125 / 75)
    assert s.worst_checkpoint_index == 3
    assert s.worst_reason == "Severe: test"


def test_all_unknown_has_no_average_and_no_worst():
    route = straight_route(60)
    cps = place_checkpoints(route, 50, DEPARTURE)
    ratings = [rating(None)] * len(cps)
    s = summarize("A", route, DEPARTURE, build_segments(route, cps, ratings), ratings)
    assert s.average_risk is None
    assert s.worst_checkpoint_index is None
    assert s.unknown_miles == pytest.approx(s.distance_miles)


def test_arrival_is_departure_plus_duration():
    route = straight_route(60, duration_seconds=5400)
    cps = place_checkpoints(route, 50, DEPARTURE)
    ratings = [rating(L.LOW)] * len(cps)
    s = summarize("A", route, DEPARTURE, build_segments(route, cps, ratings), ratings)
    assert (s.arrival_at - DEPARTURE).total_seconds() == 5400
