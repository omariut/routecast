"""SPEC 5 (rated wind) and SPEC 6 (checkpoint rating). No numbers live here."""

from collections.abc import Sequence

from . import thresholds as t
from .levels import RiskLevel
from .types import Conditions, Rating


def fmt_number(value: float, decimals: int = 1) -> str:
    """Round for display and drop a trailing .0 (44.9 -> '44.9', 41.0 -> '41')."""
    text = f"{value:.{decimals}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def rated_wind_mph(conditions: Conditions) -> float | None:
    sustained, gust = conditions.wind_sustained_mph, conditions.wind_gust_mph
    if t.WIND_BASIS == "sustained":
        return sustained
    if sustained is None or gust is None:
        return None
    return max(sustained, gust)


def classify(value: float, bands: Sequence[t.Band]) -> RiskLevel:
    level = RiskLevel.LOW
    for band in bands:
        if value > band.lower or (band.inclusive and value == band.lower):
            level = band.level
    return level


def apply_load_rules(wind_level: RiskLevel, load_lb: int) -> RiskLevel:
    for rule in t.LOAD_RULES:
        if wind_level == rule.wind_level and load_lb > rule.load_over_lb:
            return rule.becomes
    return wind_level


def _wind_phrase(conditions: Conditions, wind_mph: float) -> str:
    gust = conditions.wind_gust_mph
    word = "gusts" if t.WIND_BASIS == "gust" and gust is not None and gust >= wind_mph else "wind"
    return f"{word} {fmt_number(wind_mph)} mph"


def rate(conditions: Conditions, load_lb: int) -> Rating:
    wind = rated_wind_mph(conditions)
    rain, snow = conditions.rain_in_per_hr, conditions.snow_in_per_hr
    if wind is None or rain is None or snow is None:
        return Rating(None, None, "Unknown: weather data missing", wind)

    wind_alone = classify(wind, t.WIND_BANDS)
    wind_level = apply_load_rules(wind_alone, load_lb)
    rain_level = classify(rain, t.RAIN_BANDS)
    snow_level = classify(snow, t.SNOW_BANDS)
    level = max(wind_level, rain_level, snow_level)

    if level == RiskLevel.LOW:
        reason = (
            f"Low: {_wind_phrase(conditions, wind)}, rain {fmt_number(rain, 2)} in/h, "
            f"snow {fmt_number(snow, 2)} in/h"
        )
        return Rating(level, None, reason, wind)

    if wind_level == level:
        detail = _wind_phrase(conditions, wind)
        if wind_level != wind_alone:
            detail += f" with {load_lb:,} lb load"
        return Rating(level, "wind", f"{level.label}: {detail}", wind)
    if rain_level == level:
        return Rating(level, "rain", f"{level.label}: rain {fmt_number(rain, 2)} in/h", wind)
    return Rating(level, "snow", f"{level.label}: snow {fmt_number(snow, 2)} in/h", wind)
