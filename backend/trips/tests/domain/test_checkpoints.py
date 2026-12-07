from datetime import timedelta

import pytest

from trips.domain.checkpoints import (
    checkpoint_miles,
    eta_at_mile,
    place_checkpoints,
    truck_track,
)
from trips.domain.routes import build_route
from trips.domain.types import LatLng

from .helpers import DEPARTURE, straight_route


def test_exact_multiple_ends_on_the_destination_without_duplicate():
    assert checkpoint_miles(100, 50) == (0, 50, 100)


def test_short_final_segment_keeps_destination():
    assert checkpoint_miles(120, 50) == (0, 50, 100, 120)


def test_route_shorter_than_interval_has_two_checkpoints():
    assert checkpoint_miles(30, 50) == (0, 30)


def test_destination_within_a_tenth_of_a_mile_of_a_multiple_is_not_duplicated():
    assert checkpoint_miles(100.05, 50) == (0, 50, 100.05)
    assert checkpoint_miles(100.2, 50) == (0, 50, 100, 100.2)


@pytest.mark.parametrize("interval", [10, 25, 50])
def test_checkpoints_are_placed_along_the_geometry(interval):
    route = straight_route(120)
    cps = place_checkpoints(route, interval, DEPARTURE)
    assert cps[0].position == route.points[0]
    assert cps[-1].position == route.points[-1]
    assert [c.index for c in cps] == list(range(len(cps)))
    assert cps[1].mile == interval
    # straight north: latitude grows linearly with mile
    assert cps[1].position.lat - 35 == pytest.approx(interval / 69.0934, rel=1e-3)


def test_eta_scales_with_distance_without_intermediate_timing():
    route = straight_route(100, duration_seconds=7200)
    eta = eta_at_mile(route, route.distance_miles / 2, DEPARTURE)
    assert (eta - DEPARTURE).total_seconds() == pytest.approx(3600)


def test_eta_follows_router_timing_marks():
    points = [LatLng(35 + i * 0.1, -100) for i in range(11)]
    # first half slow (2 h), second half fast (1 h)
    route = build_route(points, 3 * 3600, [(0.5, 2 * 3600)])
    half = route.distance_miles / 2
    assert eta_at_mile(route, half, DEPARTURE) == DEPARTURE + timedelta(hours=2)
    quarter = route.distance_miles / 4
    assert eta_at_mile(route, quarter, DEPARTURE) == DEPARTURE + timedelta(hours=1)


def test_truck_track_stops_at_destination():
    route = straight_route(100, duration_seconds=2 * 3600)
    positions, miles = truck_track(route, 48)
    assert len(positions) == len(miles) == 49
    assert miles[0] == 0
    assert miles[1] == pytest.approx(route.distance_miles / 2)
    assert miles[2] == miles[48] == pytest.approx(route.distance_miles)
    assert positions[48] == route.points[-1]
