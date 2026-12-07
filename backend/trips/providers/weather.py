"""Chooses the weather source from the WEATHER_SOURCE setting (SPEC 5)."""

from collections.abc import Callable, Sequence
from datetime import datetime

from django.conf import settings

from trips.domain.types import HourlySeries, LatLng

from . import demo_weather, open_meteo

Forecast = Callable[[Sequence[LatLng], datetime, datetime], dict[LatLng, HourlySeries]]


def is_demo() -> bool:
    return settings.WEATHER_SOURCE == "demo"


def weather_source() -> Forecast:
    return demo_weather.hourly_forecast if is_demo() else open_meteo.hourly_forecast
