"""Made-up problems with a known answer, for compare.py --made-up. Written, committed and hashed before any method was scored on them.

They show how the methods behave. They say nothing about how the methods do on real engineering data.

The surrogate's answer f(x) is a fixed smooth function of four inputs and the group. The reference answer is f(x) plus normal noise whose size
depends on the group and the inputs. So the chance that a case is bad is known exactly for every case, and every rate reported is
that known chance, not a count. The tolerance is 0.1. Answers spread by about 0.35.

Every method gets the same solved cases, 35% to build and 65% to certify, and is judged on the same 4,000 new cases. TACR also gets 400 training cases
of the surrogate, with errors drawn like those of new cases. A real surrogate errs less on its own training cases, so this helps TACR."""
from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.stats import norm

T, TRAIN, TEST = .1, 400, 4000
SIZES = (100, 300, 1000, 3000)          # solved cases, to show where each method starts to pay
DEALS = 100                             # independent draws of each problem at each size


@dataclass(frozen=True)
class Problem:
    name: str
    groups: int
    chance: Callable                    # (inputs, group) -> chance that the error is over the tolerance
    why: str
    expect: str                         # written before any score
    hidden: tuple = ()                  # (low, high): the case has one of these two chances at random, and no input tells which
    question: str = "tolerance"
    patch: Callable | None = None       # a bad patch that nobody declared


def flat(*p):
    return lambda x, g: np.array(p)[g]


PROBLEMS = (
    Problem("good everywhere", 3, flat(.01, .01, .01), "Nothing to catch. What does the checking cost?",
            "Trust everything wins. Every method loses its proof runs, v0.12 too."),
    Problem("poor everywhere", 3, flat(.6, .6, .6), "Nothing to trust.",
            "Send everything wins. Every method loses its proof runs."),
    Problem("one bad group", 3, flat(.02, .02, .35), "What declared groups are for.",
            "v0.12 and Available Guardrails level, well ahead of trusting everything. TACR sees the group too and may keep up."),
    Problem("many small groups", 12, flat(*[.02] * 10, .25, .25), "Few cases in each group.",
            "v0.12 loses to Available Guardrails until each group holds about 40 certifying cases, because it never joins groups."),
    Problem("undeclared bad patch", 3, lambda x, g: np.where(x[:, 0] < .08, .7, .01), "8% of cases are 70% wrong and nobody declared them.",
            "Every group is under 10% wrong as a whole, so a method can keep its promise and still trust the patch. With few cases all methods do.",
            patch=lambda x: x[:, 0] < .08),
    Problem("errors can be ranked", 3, lambda x, g: .003 + .5 / (1 + np.exp(-12 * (x[:, 0] - .6))), "One input tells good from bad, in every group.",
            "All three find the good part. Whose score ranks best is open. The logistic score fits this shape, so Available Guardrails may win."),
    Problem("errors cannot be ranked", 3, flat(.04, .08, .14), "Groups at 4%, 8% and 14% wrong, and inside a group no input says which case is bad.",
            "The 4% group passes with a few hundred cases, the 8% group only with thousands. v0.12's forest wastes effort looking for a pattern.",
            hidden=(.01, .6)),
    Problem("over or under a limit", 3, flat(.3, .3, .6), "TACR's own question. Most errors are over the tolerance, but few change the side of the limit.",
            "TACR wins. v0.12 has no answer. Available Guardrails can answer it, because right or wrong side is what it was built to certify.",
            question="limit"),
)


def sigma(p):
    return T / norm.isf(np.asarray(p) / 2)


def draw(problem, n, deal):
    """One table in the shape compare.py uses, with the known law of each case beside it."""
    k = [p.name for p in PROBLEMS].index(problem.name); r = np.random.default_rng([2027, k, n, deal]); m = TRAIN + n + TEST
    x = r.uniform(size=(m, 4)); g = r.integers(0, problem.groups, m)
    f = 1 + .6 * x[:, 1] + .5 * np.sin(3 * x[:, 2]) + .4 * x[:, 3] * x[:, 1] + .1 * (g % 3)
    p = problem.chance(x, g)
    if problem.hidden:
        lo, hi = problem.hidden; w = (p - lo) / (hi - lo); law = [(1 - w, np.full(m, sigma(lo))), (w, np.full(m, sigma(hi)))]
        s = np.where(r.uniform(size=m) < w, sigma(hi), sigma(lo))
    else:
        s = sigma(p); law = [(np.ones(m), s)]
    truth = f + s * r.normal(size=m); nb = (35 * n + 50) // 100
    at = dict(train=np.arange(TRAIN), build=np.arange(TRAIN, TRAIN + nb), certify=np.arange(TRAIN + nb, TRAIN + n), test=np.arange(TRAIN + n, m))
    X = np.column_stack([x, *(g == j for j in range(problem.groups))]).astype(float); group = np.array([f"group {j + 1:02d}" for j in range(problem.groups)])[g]
    t = dict(g=truth, p=f, err=np.abs(truth - f), X=X, H=np.column_stack([X, f]), group=group, cell=[(z,) for z in group], at=at, rel=False)
    return t, law, x


def chance_outside(law, h):
    """Known chance that the reference answer lies more than h from the surrogate's."""
    return sum(w * 2 * norm.sf(h / s) for w, s in law)


def chance_other_side(law, f, limit):
    return sum(w * norm.sf(np.abs(f - limit) / s) for w, s in law)
