from datetime import UTC, datetime

import pytest

from trips.domain.errors import NoRouteFound, ProviderError
from trips.domain.types import LatLng
from trips.providers import tomtom
from trips.tests.conftest import load_fixture

DEPARTURE = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)
DENVER, KC = LatLng(39.7392, -104.9903), LatLng(39.0997, -94.5786)


def test_parses_recorded_truck_routes_into_miles_and_seconds():
    routes = tomtom.parse_routes(load_fixture("tomtom_routes_denver_kc.json"))
    assert len(routes) == 2
    first = routes[0]
    assert first.distance_miles == pytest.approx(607.7, abs=6)  # router says 607.7 mi
    assert first.duration_seconds == 29145
    assert len(first.time_marks) > 10  # intermediate timing from guidance
    seconds = [s for _, s in first.time_marks]
    assert seconds == sorted(seconds)


def test_request_uses_truck_mode_gross_weight_and_fallback_options(monkeypatch):
    seen = {}

    def fake_get_json(url, params, name):
        seen.update(params)
        seen["url"] = url
        return load_fixture("tomtom_routes_denver_kc.json")

    monkeypatch.setattr(tomtom, "get_json", fake_get_json)
    tomtom.truck_routes(DENVER, KC, DEPARTURE, 34019.4, route_type="shortest", avoid="motorways")
    assert seen["travelMode"] == "truck"
    assert seen["vehicleWeight"] == 34019
    assert seen["maxAlternatives"] == 2
    assert seen["departAt"] == "2026-12-08T14:00:00Z"
    assert seen["routeType"] == "shortest"
    assert seen["avoid"] == "motorways"
    assert "39.7392,-104.9903:39.0997,-94.5786" in seen["url"]


def test_no_route_answer_maps_to_no_route_found(monkeypatch):
    def fake_get_json(url, params, name):
        raise ProviderError("bad", 400, {"detailedError": {"code": "NO_ROUTE_FOUND"}})

    monkeypatch.setattr(tomtom, "get_json", fake_get_json)
    with pytest.raises(NoRouteFound):
        tomtom.truck_routes(DENVER, KC, DEPARTURE, 30000)


def test_other_errors_stay_provider_errors(monkeypatch):
    def fake_get_json(url, params, name):
        raise ProviderError("down", 503)

    monkeypatch.setattr(tomtom, "get_json", fake_get_json)
    with pytest.raises(ProviderError) as info:
        tomtom.truck_routes(DENVER, KC, DEPARTURE, 30000)
    assert not isinstance(info.value, NoRouteFound)


def test_parses_search_results_with_poi_names():
    places = tomtom.parse_places(load_fixture("tomtom_search_denver.json"))
    assert [p.label for p in places] == [
        "Denver, CO",
        "Denver International Airport, 8500 Peña Blvd, Denver, CO 80249",
    ]
    assert places[0].position == LatLng(39.74001, -104.99202)
