from trips.domain.routes import add_distinct, build_route, is_near_duplicate, is_too_slow
from trips.domain.types import LatLng

H = 3600


def line(lng: float, duration: float = 10 * H, lat0: float = 35.0, length_deg: float = 3.0):
    points = [LatLng(lat0 + length_deg * i / 30, lng) for i in range(31)]
    return build_route(points, duration)


def test_same_road_is_a_near_duplicate():
    assert is_near_duplicate(line(-100.0), line(-100.0))


def test_road_within_half_a_mile_is_a_near_duplicate():
    assert is_near_duplicate(line(-100.005), line(-100.0))  # about 0.28 mile apart


def test_parallel_road_two_miles_away_is_distinct():
    assert not is_near_duplicate(line(-100.035), line(-100.0))


def test_route_sharing_less_than_90_percent_is_distinct():
    shared = [LatLng(35 + 3 * i / 30, -100.0) for i in range(25)]
    branch = [LatLng(shared[-1].lat + 0.1 * i, -100.0 + 0.1 * i) for i in range(1, 7)]
    candidate = build_route(shared + branch, 10 * H)
    assert not is_near_duplicate(candidate, line(-100.0))


def test_fallback_at_exactly_25_percent_slower_is_kept():
    assert not is_too_slow(line(-99, duration=12.5 * H), fastest_seconds=10 * H)


def test_fallback_just_over_25_percent_slower_is_dropped():
    assert is_too_slow(line(-99, duration=12.5 * H + 1), fastest_seconds=10 * H)


def test_slow_default_alternative_is_kept_but_slow_fallback_is_not():
    fast, slow = line(-100, duration=10 * H), line(-98, duration=20 * H)
    assert add_distinct((), [fast, slow], from_fallback=False, fastest_seconds=10 * H) == (
        fast,
        slow,
    )
    assert add_distinct((fast,), [slow], from_fallback=True, fastest_seconds=10 * H) == (fast,)


def test_near_duplicates_are_dropped_and_selection_stops_at_three():
    a, dup, b, c, d = line(-100), line(-100.001), line(-99), line(-98), line(-97)
    assert add_distinct((), [a, dup, b, c, d], False, 10 * H) == (a, b, c)


def test_build_route_adds_end_marks_and_drops_non_monotone_ones():
    route = build_route([LatLng(35, -100), LatLng(36, -100)], 100, [(0.5, 60), (0.4, 70)])
    assert route.time_marks[0] == (0.0, 0.0)
    assert route.time_marks[-1] == (1.0, 100.0)
    seconds = [s for _, s in route.time_marks]
    assert seconds == sorted(seconds)


def test_road_just_under_half_a_mile_east_is_a_near_duplicate_at_high_latitude():
    # At 47 degrees N one longitude index cell is narrower than 0.5 mile; these two
    # roads are 0.48 mile apart and sit two cells apart in the index.
    kept = line(-99.9951, lat0=47.0, length_deg=1.0)
    candidate = line(-99.984913, lat0=47.0, length_deg=1.0)
    assert is_near_duplicate(candidate, kept)
