"""One prespecified endpoint's one-sided exact binomial bound (Clopper-Pearson): ``clopper-pearson-one-sided@1``.

Standard library only: no model, no network, no workflow names.

- ``upper`` is for adverse outcomes. k = observed + unknown: every unknown counts as a possible adverse outcome. The
  bound is the p at which P(X <= k | n, p) = alpha. With k = n it is 1.
- ``lower`` is for successes. k = observed: confirmed successes only. The bound is the p at which
  P(X >= k | n, p) = alpha. With k = 0 it is 0.
- n = 0 gives no bound.

``alpha`` is one-sided and belongs to this one criterion. A frozen plan with several joint criteria may give each
criterion its own alpha, such as a prespecified Bonferroni split (the family's alpha divided by the number of
criteria). This calculation applies the alpha it is given and nothing more.

The root is found by bisection on exact tail sums at 80 significant digits. ``bound_decimal`` is rounded outward to
30 decimal places: up for an upper bound, down for a lower bound. It is never better than the exact bound, and at
most one unit in the 30th place away from it.
``bound`` is the nearest binary float to ``bound_decimal``.
"""
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, InvalidOperation, localcontext

CALCULATION = "clopper-pearson-one-sided@1"
DIRECTIONS = ("upper", "lower")
PLACES = 30
_PRECISION = 80
_STEPS = 128  # the bracket ends 2**-128 wide, far below 10**-PLACES
_QUANTUM = Decimal(1).scaleb(-PLACES)
K_RULE = {"upper": "observed + unknown: each unknown counts as a possible adverse outcome",
          "lower": "observed: confirmed successes only; an unknown is not a success"}


def _count(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, not {value!r}")
    return value


def _level(value, name):
    """A probability strictly between 0 and 1, read exactly from its decimal text."""
    if isinstance(value, float) or isinstance(value, bool):
        raise ValueError(f"{name} must be given as decimal text, such as \"0.95\", not a binary float")
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{name} must be a decimal number, not {value!r}") from None
    if not d.is_finite() or not 0 < d < 1:
        raise ValueError(f"{name} must be strictly between 0 and 1, not {value}")
    return d


def _at_most(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), 0 < p < 1, summing the shorter tail term by term."""
    if k < 0:
        return Decimal(0)
    if k >= n:
        return Decimal(1)
    q = 1 - p
    if k + 1 <= n - k:
        term = q ** n
        total = term
        for i in range(k):
            term = term * (n - i) * p / ((i + 1) * q)
            total += term
        return total
    term = p ** n
    total = term
    for i in range(n, k + 1, -1):
        term = term * i * q / ((n - i + 1) * p)
        total += term
    return 1 - total


def _solve(direction, k, n, alpha):
    """The bisection bracket around the root, as (lo, hi)."""
    lo, hi = Decimal(0), Decimal(1)
    for _ in range(_STEPS):
        mid = (lo + hi) / 2
        if direction == "upper":
            # P(X <= k) falls as p rises: above alpha, the root is higher.
            above = _at_most(k, n, mid) > alpha
        else:
            # P(X >= k) rises with p: below alpha, the root is higher.
            above = 1 - _at_most(k - 1, n, mid) < alpha
        lo, hi = (mid, hi) if above else (lo, mid)
    return lo, hi


def compute(direction, n, observed, unknown, confidence=None, alpha=None):
    """The bound and every input, as a JSON-ready dict. Give confidence or alpha as decimal text, not both."""
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be upper or lower, not {direction!r}")
    n, observed, unknown = _count(n, "n"), _count(observed, "observed"), _count(unknown, "unknown")
    if observed + unknown > n:
        raise ValueError(f"observed + unknown ({observed + unknown}) is more than n ({n})")
    if confidence is not None and alpha is not None:
        raise ValueError("give confidence or alpha, not both")
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        if alpha is not None:
            a = _level(alpha, "alpha")
            c = 1 - a
        else:
            c = _level("0.95" if confidence is None else confidence, "confidence")
            a = 1 - c
        k = observed + unknown if direction == "upper" else observed
        out = {"calculation": CALCULATION, "direction": direction, "n": n, "observed": observed, "unknown": unknown,
               "confidence": str(c), "alpha": str(a), "k": k, "k_rule": K_RULE[direction], "bound": None,
               "bound_decimal": None, "rounding": f"outward to {PLACES} decimal places: "
               + ("up, so it is never below the exact bound" if direction == "upper"
                  else "down, so it is never above the exact bound"),
               "no_bound": None}
        if n == 0:
            out["no_bound"] = "n = 0: no eligible tasks, so there is no bound"
            return out
        if direction == "upper" and k == n:
            value = Decimal(1)
        elif direction == "lower" and k == 0:
            value = Decimal(0)
        else:
            lo, hi = _solve(direction, k, n, a)
            value = hi.quantize(_QUANTUM, ROUND_CEILING) if direction == "upper" else lo.quantize(_QUANTUM, ROUND_FLOOR)
        value = value.quantize(_QUANTUM)
        out["bound_decimal"] = str(value)
        out["bound"] = float(value)
    return out
