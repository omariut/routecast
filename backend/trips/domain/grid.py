"""SPEC 10: heatmap points on a fixed global lattice within the route corridor."""

import math
from collections.abc import Sequence

from .geometry import EARTH_RADIUS_MILES, haversine_miles, resample
from .types import LatLng, Route

_MILES_PER_DEGREE = math.pi / 180 * EARTH_RADIUS_MILES


def _corridor_lattice(
    samples: Sequence[LatLng], corridor_miles: float, step: float, limit: int
) -> set[LatLng] | None:
    """Lattice nodes within `corridor_miles` of any sample; None once over `limit`."""
    found: set[LatLng] = set()
    dlat = corridor_miles / _MILES_PER_DEGREE
    for s in samples:
        dlng = dlat / max(0.05, math.cos(math.radians(s.lat)))
        for i in range(math.ceil((s.lat - dlat) / step), math.floor((s.lat + dlat) / step) + 1):
            for j in range(math.ceil((s.lng - dlng) / step), math.floor((s.lng + dlng) / step) + 1):
                node = LatLng(round(i * step, 4), round(j * step, 4))
                if node not in found and haversine_miles(s, node) <= corridor_miles:
                    found.add(node)
                    if len(found) > limit:
                        return None
    return found


def corridor_points(
    routes: Sequence[Route],
    corridor_miles: float,
    steps_degrees: Sequence[float],
    max_points: int,
    sample_miles: float,
) -> tuple[float, tuple[LatLng, ...]]:
    """The finest lattice step whose corridor points fit under `max_points`.

    Distance is measured to route points sampled every `sample_miles`, so the
    corridor edge is accurate to half that spacing.
    """
    samples = [p for r in routes for p in resample(r.points, r.cumulative_miles, sample_miles)]
    for step in steps_degrees:
        nodes = _corridor_lattice(samples, corridor_miles, step, max_points)
        if nodes is not None:
            return step, tuple(sorted(nodes, key=lambda p: (p.lat, p.lng)))
    coarsest = steps_degrees[-1]
    nodes = _corridor_lattice(samples, corridor_miles, coarsest, math.inf) or set()  # type: ignore[arg-type]
    return coarsest, tuple(sorted(nodes, key=lambda p: (p.lat, p.lng)))[:max_points]
