"""SPEC 8: ranking key, recommendation and the one-sentence reason.

Sorting and the reason both read `rank_key`, so they cannot disagree.
"""

import math
from collections.abc import Sequence

from . import thresholds as t
from .levels import RiskLevel
from .types import Recommendation, RouteSummary

_MILE_KEYS = (RiskLevel.NO_TRAVEL, RiskLevel.SEVERE, RiskLevel.HIGH)
_AVG_STEP = len(_MILE_KEYS)
_DURATION_STEP = _AVG_STEP + 1


def rank_key(summary: RouteSummary, provider_index: int) -> tuple[float, ...]:
    miles = tuple(round(summary.miles_by_level[lv], t.MILES_RANK_PRECISION) for lv in _MILE_KEYS)
    average = (
        math.inf
        if summary.average_risk is None
        else round(summary.average_risk, t.AVG_RISK_PRECISION)
    )
    return (*miles, average, summary.duration_seconds, provider_index)


def format_duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return f"{rest} minute" + ("" if rest == 1 else "s")
    return f"{hours} h {rest} min" if rest else f"{hours} h"


def _fmt_miles(miles: float) -> str:
    return f"{miles:,.0f}" if miles >= 10 else f"{miles:,.1f}".rstrip("0").rstrip(".")


def _level_phrase(level: RiskLevel) -> str:
    return "miles rated No Travel" if level == RiskLevel.NO_TRAVEL else f"{level.label} miles"


def _join(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _clause(step: int, mine: tuple, others: list[tuple[str, tuple]]) -> str:
    """One clause for all routes beaten at the same step of the key."""
    if step < _AVG_STEP:
        phrase = _level_phrase(_MILE_KEYS[step])
        if mine[step] == 0:
            has = ", ".join(f"Route {rid} has {_fmt_miles(k[step])}" for rid, k in others)
            return f"No {phrase} ({has})"
        against = _join([f"{_fmt_miles(k[step])} on Route {rid}" for rid, k in others])
        return f"{_fmt_miles(mine[step])} {phrase} against {against}"
    if step == _AVG_STEP:
        names = _join(
            [
                f"Route {rid} ({'unknown' if math.isinf(k[step]) else f'{k[step]:.1f}'})"
                for rid, k in others
            ]
        )
        return f"Lower average risk ({mine[step]:.1f}) than {names}"
    if step == _DURATION_STEP:
        return _join(
            [
                f"{format_duration(k[step] - mine[step])} faster than Route {rid}"
                for rid, k in others
            ]
        )
    return (
        f"Equal to {_join([f'Route {rid}' for rid, _ in others])} on every measure and listed first"
    )


def reason(winner: RouteSummary, others: Sequence[RouteSummary], keys: dict[str, tuple]) -> str:
    if not others:
        return "Only one route was found."
    mine = keys[winner.route_id]
    by_step: dict[int, list[tuple[str, tuple]]] = {}
    for other in others:
        theirs = keys[other.route_id]
        step = next(i for i, (a, b) in enumerate(zip(mine, theirs, strict=True)) if a != b)
        by_step.setdefault(step, []).append((other.route_id, theirs))
    clauses = [_clause(step, mine, by_step[step]) for step in sorted(by_step)]
    return "; ".join([clauses[0], *(c[0].lower() + c[1:] for c in clauses[1:])]) + "."


def recommend(summaries: Sequence[RouteSummary]) -> Recommendation:
    """`summaries` in provider order (A, B, C)."""
    keys = {s.route_id: rank_key(s, i) for i, s in enumerate(summaries)}
    ordered = sorted(summaries, key=lambda s: keys[s.route_id])
    winner, others = ordered[0], ordered[1:]
    because = reason(winner, others, keys)
    all_no_travel = all(s.miles_by_level[RiskLevel.NO_TRAVEL] > 0 for s in summaries)
    if all_no_travel:
        because = f"Every route has No Travel miles. Least bad: {because[0].lower()}{because[1:]}"
    return Recommendation(
        status="do_not_depart" if all_no_travel else "ok",
        route_id=winner.route_id,
        ranking=tuple(s.route_id for s in ordered),
        reason=because,
    )
