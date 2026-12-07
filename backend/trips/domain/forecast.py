"""SPEC 5: forecast window, hour selection and grid snapping."""

from collections.abc import Iterable
from datetime import datetime, timedelta

from . import thresholds as t
from .types import UNKNOWN_CONDITIONS, Conditions, HourlySeries, LatLng


def floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def ceil_hour(moment: datetime) -> datetime:
    floored = floor_hour(moment)
    return floored if floored == moment else floored + timedelta(hours=1)


def forecast_hour_for(eta: datetime) -> datetime:
    """Hourly values describe the preceding hour: 14:20 uses 15:00, 14:00 uses 14:00."""
    return ceil_hour(eta)


def forecast_window(departure: datetime, arrivals: Iterable[datetime]) -> tuple[datetime, datetime]:
    latest = max(arrivals, default=departure)
    return floor_hour(departure), ceil_hour(latest + timedelta(hours=t.HEATMAP_HOURS))


def conditions_at(series: HourlySeries | None, eta: datetime) -> Conditions:
    if not series:
        return UNKNOWN_CONDITIONS
    return series.get(forecast_hour_for(eta), UNKNOWN_CONDITIONS)


def snap_to_grid(point: LatLng, step_degrees: float = t.FORECAST_GRID_DEGREES) -> LatLng:
    return LatLng(
        round(round(point.lat / step_degrees) * step_degrees, 4),
        round(round(point.lng / step_degrees) * step_degrees, 4),
    )
