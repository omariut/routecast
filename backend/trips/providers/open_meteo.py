"""Open-Meteo hourly forecast and geocoding. Vendor JSON stops here.

Verified against a live response (2026-12-07): with `precipitation_unit=inch`
the `hourly_units` report `snowfall: "inch"`, so no conversion is needed;
`wind_speed_unit=mph` reports `"mp/h"`. `start_hour`/`end_hour` are accepted
as `YYYY-MM-DDTHH:MM` in GMT and the end hour is inclusive. A request with
several coordinates returns a list in request order.

Re-checked live (2026-12-08): units and window unchanged. An `end_hour` past
the provider's forecast range is rejected with HTTP 400 for the whole request
("out of allowed range ... to <today + 15 days>"), not answered with nulls. The
last accepted hour is 23:00 GMT on today + 15 days (16 forecast days). The
request is therefore capped at that hour; hours after it have no row and are
UNKNOWN (SPEC 5).
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from trips.domain.types import Conditions, HourlySeries, LatLng, Place

from .http import get_json

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
HOURLY = "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall"
BATCH_SIZE = 100  # coordinates per request, keeps the URL well under server limits
GEOCODING_LIMIT = 6
FORECAST_DAYS = 16  # provider maximum, counting today (GMT)


def _fmt_hour(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M")


def last_forecast_hour(now: datetime) -> datetime:
    """The latest hour the provider accepts as `end_hour`."""
    today = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return today + timedelta(days=FORECAST_DAYS - 1, hours=23)


def _value(values: list[Any], i: int) -> float | None:
    if i >= len(values) or values[i] is None:
        return None
    return float(values[i])


def parse_series(location: dict[str, Any]) -> HourlySeries:
    hourly = location.get("hourly") or {}
    wind, gust = hourly.get("wind_speed_10m", []), hourly.get("wind_gusts_10m", [])
    rain, showers, snow = (
        hourly.get("rain", []),
        hourly.get("showers", []),
        hourly.get("snowfall", []),
    )
    series: HourlySeries = {}
    for i, stamp in enumerate(hourly.get("time", [])):
        rain_part, shower_part = _value(rain, i), _value(showers, i)
        series[datetime.fromisoformat(stamp).replace(tzinfo=UTC)] = Conditions(
            wind_sustained_mph=_value(wind, i),
            wind_gust_mph=_value(gust, i),
            rain_in_per_hr=None
            if rain_part is None or shower_part is None
            else rain_part + shower_part,
            snow_in_per_hr=_value(snow, i),
        )
    return series


def hourly_forecast(
    points: Sequence[LatLng], start_hour: datetime, end_hour: datetime
) -> dict[LatLng, HourlySeries]:
    """Forecasts for already-snapped, de-duplicated points over an explicit window.

    The window is capped at the provider's forecast range; hours beyond it are absent."""
    end_hour = min(end_hour, last_forecast_hour(datetime.now(UTC)))
    if start_hour > end_hour:
        return {point: {} for point in points}
    result: dict[LatLng, HourlySeries] = {}
    for offset in range(0, len(points), BATCH_SIZE):
        batch = list(points[offset : offset + BATCH_SIZE])
        payload = get_json(
            FORECAST_URL,
            {
                "latitude": ",".join(f"{p.lat:.4f}" for p in batch),
                "longitude": ",".join(f"{p.lng:.4f}" for p in batch),
                "hourly": HOURLY,
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "GMT",
                "start_hour": _fmt_hour(start_hour),
                "end_hour": _fmt_hour(end_hour),
            },
            "Open-Meteo forecast",
        )
        locations = payload if isinstance(payload, list) else [payload]
        for point, location in zip(batch, locations, strict=False):
            result[point] = parse_series(location)
    return result


def parse_geocoding(payload: dict[str, Any]) -> list[Place]:
    places = []
    for r in payload.get("results") or []:
        parts = [r.get("name"), r.get("admin1"), r.get("country_code")]
        label = ", ".join(p for p in parts if p)
        if label and "latitude" in r and "longitude" in r:
            places.append(Place(label, LatLng(r["latitude"], r["longitude"])))
    return places


def search_places(query: str) -> list[Place]:
    payload = get_json(
        GEOCODING_URL,
        {"name": query, "count": GEOCODING_LIMIT, "language": "en", "format": "json"},
        "Open-Meteo geocoding",
    )
    return parse_geocoding(payload)
