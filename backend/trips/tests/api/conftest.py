import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from django.test import Client

from trips.providers import tomtom
from trips.tests.conftest import load_fixture

CONTRACTS = Path(__file__).resolve().parents[4] / "contracts"


@pytest.fixture
def client():
    return Client(HTTP_HOST="localhost")


@pytest.fixture
def trip():
    departure = (datetime.now(UTC) + timedelta(hours=3)).replace(minute=0, second=0, microsecond=0)
    return {
        "origin": {"label": "Denver, CO", "position": [-104.9903, 39.7392]},
        "destination": {"label": "Kansas City, MO", "position": [-94.5786, 39.0997]},
        "departure_at": departure.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "load_lb": 42000,
    }


@pytest.fixture
def routing_calls(monkeypatch):
    """Serve the recorded TomTom response; count routing requests."""
    calls = []

    def fake_get_json(url, params, name):
        calls.append(params)
        return load_fixture("tomtom_routes_denver_kc.json")

    monkeypatch.setattr(tomtom, "get_json", fake_get_json)
    return calls


def post(client, url, body):
    return client.post(url, json.dumps(body), content_type="application/json")


def shape(value):
    """A comparable outline of a JSON value: keys, list element shape, scalar kind."""
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(value[0])] if value else []
    if value is None:
        return None
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int | float):
        return "number"
    return "string"


def same_shape(actual, contract) -> bool:
    if actual is None or contract is None:
        return True  # nullable fields
    if isinstance(contract, dict):
        return (
            isinstance(actual, dict)
            and set(actual) == set(contract)
            and all(same_shape(actual[k], contract[k]) for k in contract)
        )
    if isinstance(contract, list):
        return isinstance(actual, list) and (
            not actual or not contract or same_shape(actual[0], contract[0])
        )
    return actual == contract


def assert_matches_contract(body, name):
    contract = json.loads((CONTRACTS / name).read_text())
    assert same_shape(shape(body), shape(contract)), f"response does not match contracts/{name}"
