"""Generated demo weather for development (SPEC 5, `WEATHER_SOURCE=demo`).

Deterministic: the same place and hour always give the same values. Weather
systems are smooth value-noise fields that drift east over time, so a trip
crosses several levels and the heatmap visibly moves across 48 hours. The
shaping constants below live here because they are not rules.
"""

import hashlib
import math
import struct
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from trips.domain.types import Conditions, HourlySeries, LatLng

CELL_DEGREES = 2.5  # size of one weather system
DRIFT_DEGREES_PER_HOUR = 0.35  # eastward movement (about 20 mph)
EVOLVE_HOURS = 30.0  # how fast systems grow and fade
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


def _hash01(*values: int) -> float:
    digest = hashlib.blake2b(struct.pack(f"{len(values)}q", *values), digest_size=8).digest()
    return int.from_bytes(digest, "big") / 2**64


def _smooth(f: float) -> float:
    return f * f * (3 - 2 * f)


def _noise(x: float, y: float, z: float, channel: int) -> float:
    """Trilinear value noise in [0, 1]."""
    x0, y0, z0 = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = _smooth(x - x0), _smooth(y - y0), _smooth(z - z0)
    total = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                weight = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                total += weight * _hash01(x0 + dx, y0 + dy, z0 + dz, channel)
    return total


def conditions_for(point: LatLng, hour: datetime) -> Conditions:
    hours = (hour - EPOCH).total_seconds() / 3600
    x = (point.lng - DRIFT_DEGREES_PER_HOUR * hours) / CELL_DEGREES
    y = point.lat / CELL_DEGREES
    z = hours / EVOLVE_HOURS

    storm = _noise(x, y, z, 1)
    wet = _noise(x + 17.3, y - 4.1, z, 2)
    cold = _noise(x / 2, y / 2 + 9.7, z / 3, 3) + (point.lat - 38) / 20

    sustained = 4 + 36 * storm**1.8
    gust = sustained * (1.25 + 0.35 * wet)
    precip = max(0.0, (wet - 0.52) * 2.6) * (0.4 + storm)
    is_snow = cold > 0.75
    return Conditions(
        wind_sustained_mph=round(sustained, 1),
        wind_gust_mph=round(gust, 1),
        rain_in_per_hr=0.0 if is_snow else round(precip, 2),
        snow_in_per_hr=round(precip * 2.2, 2) if is_snow else 0.0,
    )


def hourly_forecast(
    points: Sequence[LatLng], start_hour: datetime, end_hour: datetime
) -> dict[LatLng, HourlySeries]:
    hours = []
    moment = start_hour
    while moment <= end_hour:
        hours.append(moment)
        moment += timedelta(hours=1)
    return {p: {h: conditions_for(p, h) for h in hours} for p in points}
