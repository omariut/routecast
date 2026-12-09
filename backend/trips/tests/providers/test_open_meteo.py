from datetime import UTC, datetime

from trips.domain.types import LatLng
from trips.providers import open_meteo
from trips.tests.conftest import load_fixture


def test_parses_recorded_forecast_and_adds_showers_to_rain():
    payload = load_fixture("open_meteo_forecast_two_points.json")
    series = open_meteo.parse_series(payload[0])
    first_hour = datetime.fromisoformat(payload[0]["hourly"]["time"][0]).replace(tzinfo=UTC)
    c = series[first_hour]
    assert c.wind_sustained_mph == payload[0]["hourly"]["wind_speed_10m"][0]
    assert c.wind_gust_mph == payload[0]["hourly"]["wind_gusts_10m"][0]
    hourly = payload[0]["hourly"]
    assert c.rain_in_per_hr == hourly["rain"][0] + hourly["showers"][0]
    assert payload[0]["hourly_units"]["snowfall"] == "inch"


def test_null_values_become_none():
    location = {
        "hourly": {
            "time": ["2026-12-08T15:00"],
            "wind_speed_10m": [None],
            "wind_gusts_10m": [20.0],
            "rain": [0.1],
            "showers": [None],
            "snowfall": [0.0],
        }
    }
    c = open_meteo.parse_series(location)[datetime(2026, 12, 8, 15, tzinfo=UTC)]
    assert c.wind_sustained_mph is None
    assert c.rain_in_per_hr is None


def test_requests_name_the_window_and_batch_coordinates(monkeypatch):
    calls = []

    def fake_get_json(url, params, name):
        calls.append(params)
        count = len(params["latitude"].split(","))
        return [{"hourly": {"time": []}}] * count

    monkeypatch.setattr(open_meteo, "get_json", fake_get_json)
    points = [LatLng(30 + i * 0.1, -100) for i in range(250)]
    start, end = datetime(2026, 12, 8, 14, tzinfo=UTC), datetime(2026, 12, 10, 20, tzinfo=UTC)
    result = open_meteo.hourly_forecast(points, start, end)
    assert len(calls) == 3
    assert calls[0]["start_hour"] == "2026-12-08T14:00"
    assert calls[0]["end_hour"] == "2026-12-10T20:00"
    assert calls[0]["precipitation_unit"] == "inch"
    assert calls[0]["wind_speed_unit"] == "mph"
    assert len(result) == 250


def test_parses_geocoding_results():
    places = open_meteo.parse_geocoding(load_fixture("open_meteo_geocoding_kansas_city.json"))
    assert places[0].label == "Kansas City, Missouri, US"
    assert places[0].position == LatLng(39.09973, -94.57857)


def test_last_forecast_hour_is_end_of_day_fifteen_days_ahead():
    now = datetime(2026, 12, 8, 16, 45, tzinfo=UTC)
    assert open_meteo.last_forecast_hour(now) == datetime(2026, 12, 23, 23, tzinfo=UTC)


def test_window_past_the_forecast_range_is_capped(monkeypatch):
    calls = []

    def fake_get_json(url, params, name):
        calls.append(params)
        return [{"hourly": {"time": []}}]

    monkeypatch.setattr(open_meteo, "get_json", fake_get_json)
    monkeypatch.setattr(
        open_meteo, "last_forecast_hour", lambda now: datetime(2026, 12, 23, 23, tzinfo=UTC)
    )
    start, end = datetime(2026, 12, 21, 6, tzinfo=UTC), datetime(2026, 12, 25, 4, tzinfo=UTC)
    open_meteo.hourly_forecast([LatLng(39.7, -105.0)], start, end)
    assert calls[0]["start_hour"] == "2026-12-21T06:00"
    assert calls[0]["end_hour"] == "2026-12-23T23:00"


def test_window_starting_past_the_forecast_range_makes_no_request(monkeypatch):
    def fail(*args):
        raise AssertionError("no request expected")

    monkeypatch.setattr(open_meteo, "get_json", fail)
    monkeypatch.setattr(
        open_meteo, "last_forecast_hour", lambda now: datetime(2026, 12, 23, 23, tzinfo=UTC)
    )
    point = LatLng(39.7, -105.0)
    start, end = datetime(2026, 12, 24, 1, tzinfo=UTC), datetime(2026, 12, 26, 4, tzinfo=UTC)
    assert open_meteo.hourly_forecast([point], start, end) == {point: {}}
