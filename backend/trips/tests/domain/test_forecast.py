from datetime import UTC, datetime, timedelta

from trips.domain.forecast import (
    conditions_at,
    forecast_hour_for,
    forecast_window,
    snap_to_grid,
)
from trips.domain.types import UNKNOWN_CONDITIONS, Conditions, LatLng


def at(h: int, m: int = 0) -> datetime:
    return datetime(2026, 12, 8, h, m, tzinfo=UTC)


def test_eta_between_hours_uses_the_next_hour_row():
    assert forecast_hour_for(at(14, 20)) == at(15)


def test_eta_on_the_hour_uses_that_hour_row():
    assert forecast_hour_for(at(14)) == at(14)


def test_window_starts_at_departure_hour_and_ends_48h_after_latest_arrival():
    start, end = forecast_window(at(14, 30), [at(18, 10), at(20, 5)])
    assert start == at(14)
    assert end == at(21) + timedelta(hours=48)


def test_window_end_on_the_hour_is_not_rounded_up():
    _, end = forecast_window(at(14), [at(20)])
    assert end == at(20) + timedelta(hours=48)


def test_missing_hour_or_series_is_unknown():
    series = {at(15): Conditions(1, 2, 0, 0)}
    assert conditions_at(series, at(14, 20)) == Conditions(1, 2, 0, 0)
    assert conditions_at(series, at(16, 20)) == UNKNOWN_CONDITIONS
    assert conditions_at(None, at(14, 20)) == UNKNOWN_CONDITIONS


def test_snap_to_tenth_degree_grid():
    assert snap_to_grid(LatLng(39.7392, -104.9903)) == LatLng(39.7, -105.0)
