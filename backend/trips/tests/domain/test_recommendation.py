from trips.domain.recommendation import recommend

from .helpers import summary

H = 3600


def test_spec_fixture_ranks_b_then_c_then_a():
    a = summary("A", severe=25, high=0, average=0.4, duration_seconds=8 * H + 10 * 60)
    b = summary("B", severe=0, high=75, average=0.6, duration_seconds=8 * H + 40 * 60)
    c = summary("C", severe=0, high=75, average=0.6, duration_seconds=9 * H + 5 * 60)
    result = recommend([a, b, c])
    assert result.status == "ok"
    assert result.ranking == ("B", "C", "A")
    assert result.route_id == "B"
    assert result.reason == "No Severe miles (Route A has 25); 25 minutes faster than Route C."


def test_averages_that_tie_after_rounding_fall_through_to_duration():
    a = summary("A", average=0.612, duration_seconds=2 * H)
    b = summary("B", average=0.608, duration_seconds=1 * H)
    result = recommend([a, b])
    assert result.ranking == ("B", "A")
    assert result.reason == "1 h faster than Route A."


def test_average_decides_when_it_differs_after_rounding():
    a = summary("A", average=0.65, duration_seconds=1 * H)
    b = summary("B", average=0.4, duration_seconds=2 * H)
    result = recommend([a, b])
    assert result.ranking == ("B", "A")
    assert result.reason == "Lower average risk (0.4) than Route A (0.7)."


def test_all_clear_fastest_wins():
    routes = [
        summary("A", duration_seconds=3 * H),
        summary("B", duration_seconds=2 * H),
        summary("C", duration_seconds=4 * H),
    ]
    result = recommend(routes)
    assert result.ranking == ("B", "A", "C")
    assert result.status == "ok"


def test_no_travel_miles_rank_first():
    a = summary("A", no_travel=10, duration_seconds=1 * H)
    b = summary("B", severe=200, duration_seconds=5 * H)
    result = recommend([a, b])
    assert result.ranking == ("B", "A")
    assert result.reason == "No miles rated No Travel (Route A has 10)."


def test_all_no_travel_means_do_not_depart_with_least_bad():
    a = summary("A", no_travel=50)
    b = summary("B", no_travel=20)
    result = recommend([a, b])
    assert result.status == "do_not_depart"
    assert result.route_id == "B"
    assert result.reason.startswith("Every route has No Travel miles. Least bad:")


def test_high_miles_decide_after_severe():
    a = summary("A", high=50, duration_seconds=1 * H)
    b = summary("B", high=25, duration_seconds=2 * H)
    assert recommend([a, b]).ranking == ("B", "A")


def test_identical_routes_keep_provider_order():
    result = recommend([summary("A"), summary("B")])
    assert result.ranking == ("A", "B")
    assert result.reason == "Equal to Route B on every measure and listed first."


def test_single_route():
    result = recommend([summary("A")])
    assert result.ranking == ("A",)
    assert result.reason == "Only one route was found."


def test_float_noise_in_miles_does_not_decide():
    a = summary("A", high=75.00000001, duration_seconds=1 * H)
    b = summary("B", high=75.0, duration_seconds=2 * H)
    assert recommend([a, b]).ranking == ("A", "B")


def test_routes_beaten_at_the_same_step_share_one_clause():
    a = summary("A", no_travel=0, duration_seconds=1 * H)
    b = summary("B", no_travel=75, duration_seconds=1 * H)
    c = summary("C", no_travel=50, duration_seconds=1 * H)
    result = recommend([a, b, c])
    assert result.ranking == ("A", "C", "B")
    assert result.reason == "No miles rated No Travel (Route C has 50, Route B has 75)."
