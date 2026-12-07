from trips.domain.notices import trip_notices

from .helpers import summary

H = 3600


def codes(notices):
    return [(n.code, n.route_id) for n in notices]


def three(**durations):
    return [summary(rid, duration_seconds=durations.get(rid, H)) for rid in "ABC"]


def test_exactly_11_hours_shows_no_notice():
    assert codes(trip_notices(three(A=11 * H), None, False)) == []


def test_over_11_hours_shows_a_notice_on_that_route():
    notices = trip_notices(three(B=11 * H + 1), None, False)
    assert codes(notices) == [("continuous_driving", "B")]
    assert notices[0].message.startswith("Driving time exceeds 11 hours.")


def test_fewer_than_three_routes():
    notices = trip_notices([summary("A"), summary("B")], None, False)
    assert codes(notices) == [("fewer_routes", None)]
    assert notices[0].message == "Only 2 distinct routes were found for this trip."
    assert trip_notices([summary("A")], None, False)[0].message.startswith(
        "Only 1 distinct route was"
    )


def test_weather_warnings_and_demo_notice():
    limited = trip_notices(three(), "rate_limited", True)
    assert codes(limited) == [("weather_unavailable", None), ("demo_weather", None)]
    assert limited[0].severity == "warning"
    assert limited[0].message.startswith("Weather data limit reached.")
    failed = trip_notices(three(), "failed", False)
    assert failed[0].message.startswith("Weather data is temporarily unavailable.")
