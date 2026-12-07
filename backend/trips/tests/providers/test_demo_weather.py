from datetime import UTC, datetime, timedelta

from trips.domain.rating import rate
from trips.domain.types import LatLng
from trips.providers.demo_weather import conditions_for, hourly_forecast

HOUR = datetime(2026, 12, 8, 15, tzinfo=UTC)


def test_same_place_and_hour_give_the_same_values():
    p = LatLng(39.7, -105.0)
    assert conditions_for(p, HOUR) == conditions_for(p, HOUR)


def test_sample_trip_shows_at_least_three_levels():
    # Denver to Kansas City, a checkpoint every 25 miles at about 50 mph
    levels = set()
    for i in range(25):
        point = LatLng(39.74 - 0.026 * i, -104.99 + 0.42 * i)
        levels.add(rate(conditions_for(point, HOUR + timedelta(minutes=30 * i)), 42_000).level)
    assert len(levels) >= 3


def test_values_change_across_48_hours():
    p = LatLng(39.0, -98.0)
    values = {conditions_for(p, HOUR + timedelta(hours=h)) for h in range(0, 49, 6)}
    assert len(values) > 1


def test_hourly_forecast_covers_the_window_inclusive():
    end = HOUR + timedelta(hours=3)
    series = hourly_forecast([LatLng(39.0, -98.0)], HOUR, end)[LatLng(39.0, -98.0)]
    assert sorted(series) == [HOUR + timedelta(hours=h) for h in range(4)]
