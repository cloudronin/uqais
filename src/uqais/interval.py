"""Opt-in v0.7 numeric box sidecar. No inference from REMIT validity or knownAtUse."""
from bisect import bisect_right
from dataclasses import dataclass
from itertools import product
from math import isfinite

from uqais.route_bound import bound


@dataclass(frozen=True)
class Interval:
    lo: float
    hi: float
    units: str
    source: str
    status: str = "epistemic"


@dataclass(frozen=True)
class Axis:
    low: float
    high: float
    units: str
    cuts: tuple = ()


@dataclass(frozen=True)
class Decision:
    scope: str
    cells: tuple = ()
    reason: str = ""
    limit: float | None = None


def point_cell(row, coords, contract, scalar):
    """Dispatch exact inputs (including categorical guards) to the original learner."""
    values = {}
    for key, x in row.items():
        if isinstance(x, Interval):
            if not valid(x) or x.lo != x.hi:
                raise ValueError("expected a point")
            x = x.lo
        values[key] = x
    return scalar(values, coords, contract)


def number(x):
    return type(x) in (int, float) and isfinite(x)


def valid(x):
    return (isinstance(x, Interval) and x.status in ("exact", "epistemic")
            and (x.status != "exact" or x.lo == x.hi)
            and number(x.lo) and number(x.hi) and x.lo <= x.hi
            and isinstance(x.source, str) and x.source.strip()
            and isinstance(x.units, str) and bool(x.units.strip()))


def route(box, axes, *, unsupported=()):
    """Closed box in declared axis order. List unresolved guards, groups or edges in unsupported."""
    if unsupported or not axes or box.keys() != axes.keys():
        return Decision("unassessed", reason="unresolved or missing coordinate")
    ranges = []
    for name, axis in axes.items():
        x = box[name]
        if (not isinstance(axis, Axis) or not valid(x) or x.units != axis.units
                or not all(map(number, (axis.low, axis.high, *axis.cuts)))
                or sorted(axis.cuts) != list(axis.cuts)
                or not axis.low <= x.lo <= x.hi <= axis.high):
            return Decision("unassessed", reason=f"invalid or outside domain: {name}")
        ranges.append(range(bisect_right(axis.cuts, x.lo), bisect_right(axis.cuts, x.hi) + 1))
    cells = tuple(product(*ranges))
    if all(x.lo == x.hi for x in box.values()):
        return Decision("population", cells, "dispatch to legacy scalar")
    return Decision("continuous", cells, "no uniform proof")


def finite(states, errors, tolerance, *, family_size, content=.9, confidence=.95):
    """One predeclared route per fixed state, iid conditional calibration errors.

    family_size includes all tested candidate/state pairs. Caller owns independence,
    exhaustive finite support and the sampling contract. Never pass a continuous box.
    """
    if (not states or not number(tolerance) or tolerance < 0
            or type(family_size) is not int or family_size < len(states)
            or not 0 < content < 1 or not 0 < confidence < 1):
        return Decision("unassessed", reason="invalid design"), {}
    evidence = {}
    for state in states:
        sample = errors.get(state, [])
        if not all(number(e) and e >= 0 for e in sample):
            return Decision("unassessed", reason="invalid errors"), {}
        evidence[state] = bound(sample, content, 1 - (1-confidence)/family_size)
    limits = [r["bound"] for r in evidence.values()]
    if None in limits:
        return Decision("finite", reason="missing conditional support"), evidence
    worst = max(limits)
    return Decision("finite", reason="over tolerance" if worst > tolerance else "", limit=worst), evidence
