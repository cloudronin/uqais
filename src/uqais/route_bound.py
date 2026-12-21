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

from scipy.stats import beta, binom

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


def cases_needed(coverage=COVERAGE, confidence=CONFIDENCE, over=0):
    """The fewest bound cases n for which a route gets a tolerance bound when `over` of them may sit above it.

    The bound is then the (n - over)-th smallest error, so this is the smallest n with rank(n) <= n - over,
    equivalently P(Binomial(n, 1 - coverage) <= over) <= 1 - confidence. It uses rank()'s own expression,
    so at over = 0 it is the smallest n for which rank(n) is not None (29 at 90 % and 95 %).
    """
    if not 0 < coverage < 1 or not 0 < confidence < 1:
        raise ValueError("coverage and confidence must be strictly between 0 and 1")
    if over < 0:
        raise ValueError("cases over the bound must be 0 or more")

    def enough(n):
        return binom.cdf(n - over - 1, n, coverage) >= confidence

    lo, hi = over, over + 1      # enough(over) is False: the cdf at -1 is 0
    while not enough(hi):
        lo, hi = hi, 2 * hi
        if hi > 10**9:
            raise ValueError("no case count up to 10^9 reaches that coverage and confidence")
    while hi - lo > 1:           # enough() rises with n, so bisect between a False lo and a True hi
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if enough(mid) else (mid, hi)
    return hi


def split_confidence(confidence=CONFIDENCE, candidates=1, routes=1):
    """The confidence each route's bound needs when the miss chance 1 - confidence is shared evenly.

    Selection rule v0.6 (keep the one-entry table as a candidate) learns a bound for two candidate routers on the
    same bound cases and keeps the cheaper one. To keep every bound of both honest at once, the miss chance is
    split in two, one half per candidate, and each candidate's half is split again across its routes (a union,
    or Bonferroni, bound). So each route is bounded at 1 - (1 - confidence) / (candidates * routes): 97.5 % for
    the one-entry table and for a one-route router, 98.75 % for each route of a two-route router, and so on.
    With candidates = routes = 1 this is the confidence itself (the v0.5 rule).
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between 0 and 1")
    if candidates < 1 or routes < 1:
        raise ValueError("candidates and routes must each be 1 or more")
    return 1 - (1 - confidence) / (candidates * routes)


def strongest_coverage(n, confidence=CONFIDENCE, over=0):
    """The largest coverage that n bound cases support at `confidence`, with `over` of them above the bound.

    The coverage of the m-th smallest of n is Beta(m, n - m + 1), m = n - over, so this is its
    (1 - confidence) quantile. None when n <= over (no case is left to bound with).
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between 0 and 1")
    m = n - over
    if m < 1:
        return None
    return float(beta.ppf(1 - confidence, m, n - m + 1))


def budget(total, share, coverage=COVERAGE, confidence=CONFIDENCE, over=0):
    """What a budget of `total` bound cases buys when the smallest route gets `share` of them.

    {"needed": cases one route needs, "routes": routes the budget can bound if split evenly (total // needed),
     "smallest": cases in the smallest route (floor(total * share)), "bounded": whether that is enough,
     "budget_needed": the total that gives the smallest route enough (ceil(needed / share)),
     "strongest_coverage": what the smallest route's cases support at `confidence`}
    """
    if total < 0:
        raise ValueError("the case budget must be 0 or more")
    if not 0 < share <= 1:
        raise ValueError("the smallest route's share must be above 0 and at most 1")
    exact = Fraction(str(share))
    needed = cases_needed(coverage, confidence, over)
    smallest = math.floor(total * exact)
    return {"needed": needed, "routes": total // needed, "smallest": smallest, "bounded": smallest >= needed,
            "budget_needed": math.ceil(needed / exact),
            "strongest_coverage": strongest_coverage(smallest, confidence, over)}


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
