"""The bound for one route (refactor step R5 of docs/shared-split-spec.md), learned on bound cases only.

A distribution-free upper tolerance bound on the error (Wilks 1941): with n bound cases, the bound
is the m-th smallest error, where m is the smallest rank with P(Binomial(n, coverage) <= m - 1) >=
confidence. Then, with that confidence, the bound covers at least `coverage` of the route's cases.
At 90 % coverage and 95 % confidence this needs n >= 29 (for n = 29 the bound is the largest error).
A route with fewer bound cases is unbounded: it gets no bound and its cases go to the solver.

rule="conformal" is the starting rule the race car experiment design names for the Jan 2 dev rehearsal:
the error at rank ceil(coverage * (n + 1)), no finite bound when that rank exceeds n. It covers a new case
with probability at least `coverage` on average, with no confidence statement over the draw of bound cases.
The Jan 30 freeze names the rule chosen on dev.

It assumes the route's future cases are exchangeable with its bound cases. Nothing here can check
that; the kept-back score is where it shows.
"""
import math
from fractions import Fraction

from scipy.stats import binom

from .splits import MIN_ROUTE_CASES  # noqa: F401  (rank(MIN_ROUTE_CASES) is MIN_ROUTE_CASES; a test holds it)

COVERAGE = 0.90
CONFIDENCE = 0.95
UNBOUNDED = "unbounded"
ERRORS = ("abs", "rel")
RULES = ("tolerance", "conformal")


def rank(n, coverage=COVERAGE, confidence=CONFIDENCE):
    """The 1-based rank (from the smallest) of the order statistic that bounds, or None if n is too small."""
    for m in range(1, n + 1):
        if binom.cdf(m - 1, n, coverage) >= confidence:
            return m
    return None


def conformal_rank(n, coverage=COVERAGE):
    """ceil(coverage * (n + 1)), or None when it exceeds n. Exact arithmetic, so 0.9 * 30 is 27."""
    m = math.ceil(Fraction(str(coverage)) * (n + 1))
    return m if m <= n else None


def error(case, kind="abs"):
    """The surrogate's error on one case: |predicted - reference|, or that over |reference| for kind rel."""
    e = abs(float(case["qoi_predicted"]) - float(case["qoi_reference"]))
    if kind == "rel":
        return e / abs(float(case["qoi_reference"]))
    if kind != "abs":
        raise ValueError(f"error kind must be one of {ERRORS}")
    return e


def bound(errors, coverage=COVERAGE, confidence=CONFIDENCE, rule="tolerance"):
    """{"n", "status": "bounded" or "unbounded", "bound", "rank", "confidence", "rule"} for one route's
    bound-case errors. confidence is None under the conformal rule."""
    if rule not in RULES:
        raise ValueError(f"rule must be one of {RULES}")
    n = len(errors)
    m = rank(n, coverage, confidence) if rule == "tolerance" else conformal_rank(n, coverage)
    if m is None:
        return {"n": n, "status": UNBOUNDED, "bound": None, "rank": None, "confidence": None, "rule": rule}
    return {"n": n, "status": "bounded", "bound": sorted(errors)[m - 1], "rank": m,
            "confidence": float(binom.cdf(m - 1, n, coverage)) if rule == "tolerance" else None, "rule": rule}


def route_bounds(bound_cases, route_of, kind="abs", coverage=COVERAGE, confidence=CONFIDENCE, rule="tolerance"):
    """Learn every route's bound from bound-part cases. route_of(case) names the case's route."""
    by_route = {}
    for case in bound_cases:
        if case.get("part") not in (None, "bound"):
            raise ValueError(f"{case['case_id']} is a {case['part']} case: bounds are learned on bound cases only")
        by_route.setdefault(route_of(case), []).append(error(case, kind))
    out = {r: {**bound(e, coverage, confidence, rule), "error": kind, "coverage": coverage}
           for r, e in sorted(by_route.items())}
    return out
