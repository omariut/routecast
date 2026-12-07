from datetime import UTC, datetime, timedelta

import pytest

from trips.domain.errors import ProviderError
from trips.domain.routes import build_route
from trips.domain.types import LatLng, Place, TripRequest
from trips.providers import tomtom
from trips.services.trip_routes import gross_weight_kg, trip_routes

H = 3600


def line(lng, duration=10 * H):
    return build_route([LatLng(35 + i * 0.1, lng) for i in range(31)], duration)


def request(load=42_000):
    departure = datetime.now(UTC) + timedelta(hours=2)
    return TripRequest(
        Place("O", LatLng(35, -100)), Place("D", LatLng(38, -100)), departure, load, 50
    )


def fake_router(monkeypatch, batches):
    calls = []

    def truck_routes(**kwargs):
        calls.append(kwargs)
        batch = batches[len(calls) - 1]
        if isinstance(batch, Exception):
            raise batch
        return batch

    monkeypatch.setattr(tomtom, "truck_routes", truck_routes)
    return calls


def test_three_default_routes_need_no_fallback(monkeypatch):
    calls = fake_router(monkeypatch, [[line(-100), line(-99), line(-98)]])
    assert len(trip_routes(request())) == 3
    assert len(calls) == 1


def test_fallbacks_run_in_order_and_stop_at_three(monkeypatch):
    calls = fake_router(
        monkeypatch,
        [[line(-100)], [line(-100.001), line(-99)], [line(-98), line(-97)]],
    )
    routes = trip_routes(request())
    assert len(routes) == 3
    assert [c.get("route_type") for c in calls] == [None, "shortest", None]
    assert [c.get("avoid") for c in calls] == [None, None, "motorways"]


def test_slow_fallback_routes_are_dropped(monkeypatch):
    fake_router(monkeypatch, [[line(-100)], [line(-99, duration=13 * H)], [line(-98, 12 * H)]])
    routes = trip_routes(request())
    assert [r.duration_seconds for r in routes] == [10 * H, 12 * H]


def test_failed_fallback_only_means_fewer_routes(monkeypatch):
    fake_router(monkeypatch, [[line(-100)], ProviderError("down", 503), [line(-98)]])
    assert len(trip_routes(request())) == 2


def test_routes_are_cached(monkeypatch):
    calls = fake_router(monkeypatch, [[line(-100), line(-99), line(-98)]])
    trip_routes(request_fixed := request())
    trip_routes(request_fixed)
    assert len(calls) == 1


def test_router_receives_load_plus_tare_capped_in_kg():
    assert gross_weight_kg(42_000) == pytest.approx(75_000 * 0.45359237)
    assert gross_weight_kg(60_000) == pytest.approx(80_000 * 0.45359237)
