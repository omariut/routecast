"""The only unit conversions in the system."""

METERS_PER_MILE = 1609.344
KG_PER_LB = 0.45359237


def meters_to_miles(meters: float) -> float:
    return meters / METERS_PER_MILE


def lb_to_kg(pounds: float) -> float:
    return pounds * KG_PER_LB


def kmh_to_mph(kmh: float) -> float:
    return kmh * 1000 / METERS_PER_MILE


def cm_to_inches(cm: float) -> float:
    return cm / 2.54
