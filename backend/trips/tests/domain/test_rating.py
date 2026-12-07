import pytest

from trips.domain import thresholds
from trips.domain.levels import RiskLevel as L
from trips.domain.rating import rate
from trips.domain.types import Conditions


def calm(**overrides) -> Conditions:
    values = {"wind_sustained_mph": 5.0, "wind_gust_mph": 5.0, "rain_in_per_hr": 0.0}
    values["snow_in_per_hr"] = 0.0
    values.update(overrides)
    return Conditions(**values)


def wind(mph: float) -> Conditions:
    return calm(wind_sustained_mph=mph, wind_gust_mph=mph)


@pytest.mark.parametrize(
    ("mph", "expected"),
    [
        (24.9, L.LOW),
        (25, L.MODERATE),
        (34.9, L.MODERATE),
        (35, L.HIGH),
        (44.9, L.HIGH),
        (45, L.SEVERE),
        (54.9, L.SEVERE),
        (55, L.NO_TRAVEL),
    ],
)
def test_wind_boundaries(mph, expected):
    assert rate(wind(mph), load_lb=0).level == expected


@pytest.mark.parametrize(
    ("rain", "expected"),
    [
        (0.09, L.LOW),
        (0.10, L.MODERATE),
        (0.25, L.HIGH),
        (0.50, L.SEVERE),
        (1.00, L.SEVERE),
        (1.01, L.NO_TRAVEL),
    ],
)
def test_rain_boundaries(rain, expected):
    assert rate(calm(rain_in_per_hr=rain), load_lb=0).level == expected


@pytest.mark.parametrize(
    ("snow", "expected"),
    [
        (0.49, L.LOW),
        (0.5, L.MODERATE),
        (1.0, L.HIGH),
        (2.0, L.SEVERE),
        (3.0, L.SEVERE),
        (3.01, L.NO_TRAVEL),
    ],
)
def test_snow_boundaries(snow, expected):
    assert rate(calm(snow_in_per_hr=snow), load_lb=0).level == expected


@pytest.mark.parametrize(
    ("mph", "load", "expected"),
    [
        # 45-54 band: > 30,000 lb becomes NO_TRAVEL
        (45, 30_000, L.SEVERE),
        (45, 30_001, L.NO_TRAVEL),
        (54.9, 30_000, L.SEVERE),
        (54.9, 30_001, L.NO_TRAVEL),
        # 35-44 band: > 40,000 lb becomes SEVERE
        (35, 40_000, L.HIGH),
        (35, 40_001, L.SEVERE),
        (44.9, 40_000, L.HIGH),
        (44.9, 40_001, L.SEVERE),
        # the 35-44 band ignores the 30,000 lb rule
        (40, 30_001, L.HIGH),
        # other bands are unaffected by load
        (30, 80_000, L.MODERATE),
        (24.9, 80_000, L.LOW),
        (55, 0, L.NO_TRAVEL),
        (55, 80_000, L.NO_TRAVEL),
    ],
)
def test_load_rules(mph, load, expected):
    assert rate(wind(mph), load_lb=load).level == expected


def test_load_rule_reason_names_the_load():
    rating = rate(calm(wind_sustained_mph=30, wind_gust_mph=41), load_lb=42_000)
    assert rating.level == L.SEVERE
    assert rating.driver == "wind"
    assert rating.reason == "Severe: gusts 41 mph with 42,000 lb load"


def test_worst_of_three_wins():
    rating = rate(calm(wind_sustained_mph=26, rain_in_per_hr=0.3, snow_in_per_hr=0.6), 0)
    assert rating.level == L.HIGH
    assert rating.driver == "rain"
    assert rating.reason == "High: rain 0.3 in/h"


def test_snow_can_be_the_driver():
    rating = rate(calm(snow_in_per_hr=2.5), 0)
    assert (rating.level, rating.driver) == (L.SEVERE, "snow")


@pytest.mark.parametrize(
    "missing",
    ["wind_sustained_mph", "wind_gust_mph", "rain_in_per_hr", "snow_in_per_hr"],
)
def test_any_missing_value_is_unknown(missing):
    rating = rate(calm(**{missing: None}), load_lb=0)
    assert rating.level is None
    assert rating.level != L.LOW


def test_gust_basis_rates_the_higher_value():
    rating = rate(calm(wind_sustained_mph=30, wind_gust_mph=40), 0)
    assert rating.level == L.HIGH
    assert rating.wind_mph == 40


def test_sustained_basis_rates_sustained_wind(monkeypatch):
    monkeypatch.setattr(thresholds, "WIND_BASIS", "sustained")
    rating = rate(calm(wind_sustained_mph=30, wind_gust_mph=40), 0)
    assert rating.level == L.MODERATE
    assert rating.wind_mph == 30


def test_sustained_basis_does_not_need_gust(monkeypatch):
    monkeypatch.setattr(thresholds, "WIND_BASIS", "sustained")
    assert rate(calm(wind_sustained_mph=10, wind_gust_mph=None), 0).level == L.LOW


def test_gust_lower_than_sustained_uses_sustained():
    rating = rate(calm(wind_sustained_mph=36, wind_gust_mph=20), 0)
    assert rating.level == L.HIGH
    assert rating.reason == "High: wind 36 mph"


BAND_SPEEDS = {"LOW": 10, "MODERATE": 30, "HIGH": 40, "SEVERE": 50, "NO_TRAVEL": 60}
RAISED = {("SEVERE", 30_001): L.NO_TRAVEL, ("HIGH", 40_001): L.SEVERE}


@pytest.mark.parametrize("band", list(BAND_SPEEDS))
@pytest.mark.parametrize("load", [30_000, 30_001, 40_000, 40_001])
def test_load_rules_in_every_wind_band(band, load):
    base = L[band]
    expected = RAISED.get((band, load), base)
    if band == "SEVERE" and load > 30_000:
        expected = L.NO_TRAVEL
    if band == "HIGH" and load > 40_000:
        expected = L.SEVERE
    assert rate(wind(BAND_SPEEDS[band]), load_lb=load).level == expected
