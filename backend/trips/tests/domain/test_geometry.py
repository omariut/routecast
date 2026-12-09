import math

from trips.domain.geometry import distance_to_line_miles, simplify
from trips.domain.types import LatLng


def test_straight_line_keeps_only_its_ends():
    line = [LatLng(39.0, -100.0 + i * 0.01) for i in range(50)]
    assert simplify(line, 0.005) == (line[0], line[-1])


def test_bend_is_kept():
    line = [LatLng(39.0, -100.0), LatLng(39.0, -99.9), LatLng(39.1, -99.9)]
    assert simplify(line, 0.005) == tuple(line)


def test_every_dropped_point_stays_within_tolerance():
    line = [LatLng(39.0 + 0.002 * math.sin(i / 5), -100.0 + i * 0.002) for i in range(400)]
    simplified = simplify(line, 0.005)
    assert len(simplified) < len(line)
    assert simplified[0] == line[0] and simplified[-1] == line[-1]
    assert max(distance_to_line_miles(p, simplified) for p in line) <= 0.005 + 1e-9


def test_short_lines_are_unchanged():
    two = [LatLng(39.0, -100.0), LatLng(39.0, -99.0)]
    assert simplify(two, 0.005) == tuple(two)
