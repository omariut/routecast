from trips.domain import thresholds as t
from trips.domain.geometry import distance_to_line_miles
from trips.domain.grid import corridor_points

from .helpers import straight_route


def grid(route):
    return corridor_points(
        [route],
        t.HEATMAP_CORRIDOR_MILES,
        t.HEATMAP_LATTICE_STEPS_DEGREES,
        t.HEATMAP_MAX_POINTS,
        t.CORRIDOR_SAMPLE_MILES,
    )


def test_points_sit_on_the_lattice_within_the_corridor():
    route = straight_route(150)
    step, points = grid(route)
    assert step == 0.2
    assert 0 < len(points) <= t.HEATMAP_MAX_POINTS
    for p in points:
        assert abs(p.lat / step - round(p.lat / step)) < 1e-6
        assert abs(p.lng / step - round(p.lng / step)) < 1e-6
        assert (
            distance_to_line_miles(p, route.points)
            <= t.HEATMAP_CORRIDOR_MILES + t.CORRIDOR_SAMPLE_MILES / 2
        )


def test_long_trip_uses_a_coarser_step_and_stays_under_the_cap():
    route = straight_route(1500, steps=200)
    step, points = grid(route)
    assert step > 0.2
    assert len(points) <= t.HEATMAP_MAX_POINTS


def test_same_place_always_gives_the_same_points():
    assert grid(straight_route(150)) == grid(straight_route(150))
