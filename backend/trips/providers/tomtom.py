"""TomTom Search and classic Routing API (truck mode). Vendor JSON stops here."""

from datetime import datetime
from typing import Any
from urllib.parse import quote

from django.conf import settings

from trips.domain import thresholds as t
from trips.domain.errors import NoRouteFound, ProviderError
from trips.domain.routes import build_route
from trips.domain.types import LatLng, Place, Route

from .http import get_json

SEARCH_URL = "https://api.tomtom.com/search/2/search/{query}.json"
ROUTE_URL = "https://api.tomtom.com/routing/1/calculateRoute/{locations}/json"
SEARCH_LIMIT = 6


def _key() -> str:
    if not settings.TOMTOM_API_KEY:
        raise ProviderError("TomTom key is not configured")
    return settings.TOMTOM_API_KEY


def parse_places(payload: dict[str, Any]) -> list[Place]:
    places = []
    for result in payload.get("results", []):
        position = result.get("position") or {}
        label = (result.get("address") or {}).get("freeformAddress")
        if result.get("type") == "POI":
            name = (result.get("poi") or {}).get("name")
            label = f"{name}, {label}" if name and label else name or label
        if label and "lat" in position and "lon" in position:
            places.append(Place(label, LatLng(position["lat"], position["lon"])))
    return places


def search_places(query: str) -> list[Place]:
    payload = get_json(
        SEARCH_URL.format(query=quote(query, safe="")),
        {"key": _key(), "typeahead": "true", "limit": SEARCH_LIMIT},
        "TomTom search",
    )
    return parse_places(payload)


def parse_routes(payload: dict[str, Any]) -> list[Route]:
    routes = []
    for raw in payload.get("routes", []):
        summary = raw["summary"]
        length_m = float(summary["lengthInMeters"])
        duration_s = float(summary["travelTimeInSeconds"])
        points = [
            LatLng(p["latitude"], p["longitude"])
            for leg in raw.get("legs", [])
            for p in leg.get("points", [])
        ]
        if len(points) < 2 or length_m <= 0:
            continue
        marks = [
            (min(1.0, i["routeOffsetInMeters"] / length_m), float(i["travelTimeInSeconds"]))
            for i in (raw.get("guidance") or {}).get("instructions", [])
            if "routeOffsetInMeters" in i and "travelTimeInSeconds" in i
        ]
        routes.append(build_route(points, duration_s, marks))
    return routes


def _is_no_route(error: ProviderError) -> bool:
    body = error.body if isinstance(error.body, dict) else {}
    detailed = (body.get("detailedError") or {}).get("code", "")
    description = (body.get("error") or {}).get("description", "")
    return detailed in {"NO_ROUTE_FOUND", "MAP_MATCHING_FAILURE"} or "no route" in (
        description.lower()
    )


def truck_routes(
    origin: LatLng,
    destination: LatLng,
    departure: datetime,
    gross_weight_kg: float,
    route_type: str | None = None,
    avoid: str | None = None,
    depart_at_future: bool = True,
) -> list[Route]:
    params: dict[str, Any] = {
        "key": _key(),
        "travelMode": "truck",
        "vehicleCommercial": "true",
        "vehicleWeight": round(gross_weight_kg),
        "maxAlternatives": t.ROUTER_ALTERNATIVES,
        "instructionsType": "coded",
    }
    if depart_at_future:
        params["departAt"] = departure.strftime("%Y-%m-%dT%H:%M:%SZ")
    if route_type:
        params["routeType"] = route_type
    if avoid:
        params["avoid"] = avoid
    locations = f"{origin.lat},{origin.lng}:{destination.lat},{destination.lng}"
    try:
        payload = get_json(ROUTE_URL.format(locations=locations), params, "TomTom routing")
    except ProviderError as error:
        if error.status == 400 and _is_no_route(error):
            raise NoRouteFound("No truck route was found", 400, error.body) from error
        raise
    routes = parse_routes(payload)
    if not routes:
        raise NoRouteFound("No truck route was found")
    return routes
