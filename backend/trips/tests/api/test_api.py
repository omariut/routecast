import pytest
from django.test import override_settings

from trips.domain.errors import NoRouteFound, ProviderError, RateLimited
from trips.providers import open_meteo, tomtom

from .conftest import assert_matches_contract, post

PLAN, HEATMAP = "/api/trips/plan", "/api/heatmap"


def test_plan_end_to_end_with_recorded_routes(client, trip, routing_calls):
    response = post(client, PLAN, {**trip, "interval_miles": 25})
    assert response.status_code == 200
    body = response.json()
    assert_matches_contract(body, "plan.json")
    assert body["status"] in {"ok", "do_not_depart"}
    assert [r["id"] for r in body["routes"]] == ["A", "B"]
    assert sorted(r["rank"] for r in body["routes"]) == [1, 2]
    codes = {n["code"] for n in body["notices"]}
    assert {"demo_weather", "fewer_routes"} <= codes
    route = body["routes"][0]
    assert route["checkpoints"][1]["mile"] == 25
    assert len(route["truck_positions"]) == len(route["truck_miles"]) == 49
    summary = route["summary"]
    total = sum(summary["miles_by_level"].values()) + summary["unknown_miles"]
    assert total == pytest.approx(summary["distance_miles"], abs=0.05)
    # three routing requests: default, then both fallbacks while fewer than 3 routes
    assert len(routing_calls) == 3


def test_changing_only_the_interval_makes_no_new_routing_call(client, trip, routing_calls):
    post(client, PLAN, {**trip, "interval_miles": 50})
    count = len(routing_calls)
    response = post(client, PLAN, {**trip, "interval_miles": 10})
    assert response.status_code == 200
    assert len(routing_calls) == count


def test_heatmap_after_plan_reuses_routes(client, trip, routing_calls):
    post(client, PLAN, trip)
    count = len(routing_calls)
    response = post(client, HEATMAP, trip)
    assert response.status_code == 200
    body = response.json()
    assert_matches_contract(body, "heatmap.json")
    assert len(routing_calls) == count
    assert len(body["levels_by_hour"]) == 49
    assert 0 < len(body["points"]) <= 250
    assert all(len(hour) == len(body["points"]) for hour in body["levels_by_hour"])


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"load_lb": 80_001}, "load_lb"),
        ({"load_lb": -1}, "load_lb"),
        ({"departure_at": "2020-01-01T00:00:00Z"}, "departure_at"),
        ({"departure_at": "2099-01-01T00:00:00Z"}, "departure_at"),
        ({"interval_miles": 30}, "interval_miles"),
    ],
)
def test_invalid_input_is_field_specific(client, trip, routing_calls, change, field):
    response = post(client, PLAN, {**trip, **change})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_input"
    assert field in error["fields"]
    assert routing_calls == []


def test_same_origin_and_destination_is_rejected(client, trip, routing_calls):
    response = post(client, PLAN, {**trip, "destination": trip["origin"]})
    assert response.status_code == 400
    body = response.json()
    assert_matches_contract(body, "error.json")
    assert "destination" in body["error"]["fields"]


def test_no_route(client, trip, monkeypatch):
    def fail(**kwargs):
        raise NoRouteFound("none")

    monkeypatch.setattr(tomtom, "truck_routes", fail)
    response = post(client, PLAN, trip)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "no_route"


def test_routing_provider_down(client, trip, monkeypatch):
    def fail(**kwargs):
        raise ProviderError("down", 503)

    monkeypatch.setattr(tomtom, "truck_routes", fail)
    response = post(client, PLAN, trip)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "provider_unavailable"


@pytest.mark.parametrize(
    ("error", "message_start"),
    [
        (RateLimited("limit", 429), "Weather data limit reached."),
        (ProviderError("down", 503), "Weather data is temporarily unavailable."),
    ],
)
@override_settings(WEATHER_SOURCE="open_meteo")
def test_weather_failure_returns_a_plan_with_a_warning(
    client, trip, routing_calls, monkeypatch, error, message_start
):
    def fail(url, params, name):
        raise error

    monkeypatch.setattr(open_meteo, "get_json", fail)
    response = post(client, PLAN, trip)
    assert response.status_code == 200
    body = response.json()
    warnings = [n for n in body["notices"] if n["code"] == "weather_unavailable"]
    assert len(warnings) == 1
    assert warnings[0]["severity"] == "warning"
    assert warnings[0]["message"].startswith(message_start)
    assert all(c["level"] is None for r in body["routes"] for c in r["checkpoints"])
    assert "demo_weather" not in {n["code"] for n in body["notices"]}

    heatmap = post(client, HEATMAP, trip)
    assert heatmap.status_code == 200
    assert heatmap.json() == {
        "status": "unavailable",
        "message": "Heatmap temporarily unavailable.",
    }
    assert_matches_contract(heatmap.json(), "heatmap_unavailable.json")


@override_settings(WEATHER_SOURCE="open_meteo")
def test_real_weather_is_cached_between_plan_and_heatmap(client, trip, routing_calls, monkeypatch):
    calls = []

    def fake(url, params, name):
        calls.append(params)
        return [{"hourly": {"time": []}}] * len(params["latitude"].split(","))

    monkeypatch.setattr(open_meteo, "get_json", fake)
    post(client, PLAN, {**trip, "interval_miles": 50})
    first = len(calls)
    post(client, PLAN, {**trip, "interval_miles": 50})
    assert len(calls) == first  # every cell came from the cache


def test_places_fall_back_to_open_meteo_when_search_is_not_enabled(client, monkeypatch):
    def forbidden(query):
        raise ProviderError("forbidden", 403)

    monkeypatch.setattr(tomtom, "search_places", forbidden)
    monkeypatch.setattr(
        open_meteo,
        "get_json",
        lambda url, params, name: {
            "results": [
                {
                    "name": "Kansas City",
                    "admin1": "Missouri",
                    "country_code": "US",
                    "latitude": 39.1,
                    "longitude": -94.58,
                }
            ]
        },
    )
    response = client.get("/api/places?q=Kansas")
    assert response.status_code == 200
    body = response.json()
    assert_matches_contract(body, "places.json")
    assert body["places"][0] == {"label": "Kansas City, Missouri, US", "position": [-94.58, 39.1]}


def test_short_query_returns_no_places(client):
    assert client.get("/api/places?q=K").json() == {"places": []}


@override_settings(WEATHER_SOURCE="open_meteo")
def test_recorded_429_through_the_http_layer_gives_unknown_weather(
    client, trip, routing_calls, monkeypatch
):
    import httpx

    from trips.providers import http

    def handler(request):
        return httpx.Response(
            429, json={"error": True, "reason": "Daily API request limit exceeded"}
        )

    monkeypatch.setattr(http, "_client", httpx.Client(transport=httpx.MockTransport(handler)))
    body = post(client, PLAN, trip).json()
    assert [n["code"] for n in body["notices"]][0] == "weather_unavailable"
    assert all(c["level"] is None for r in body["routes"] for c in r["checkpoints"])


@override_settings(WEATHER_SOURCE="open_meteo")
def test_failure_after_cached_weather_still_shows_all_unknown(
    client, trip, routing_calls, monkeypatch
):
    def ok(url, params, name):
        count = len(params["latitude"].split(","))
        return [{"hourly": {"time": []}}] * count

    monkeypatch.setattr(open_meteo, "get_json", ok)
    post(client, PLAN, {**trip, "interval_miles": 50})

    def limited(url, params, name):
        raise RateLimited("limit", 429)

    monkeypatch.setattr(open_meteo, "get_json", limited)
    body = post(client, PLAN, {**trip, "interval_miles": 10}).json()
    assert all(c["level"] is None for r in body["routes"] for c in r["checkpoints"])
