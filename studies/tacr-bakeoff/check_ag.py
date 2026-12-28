"""Checks of ag.py: the worked numbers the paper prints, and its promise on made-up cases with known miss rates.

    python check_ag.py        about half a minute

The paper's experiments cannot be rerun here: they need its trained language, image and tool-calling models, and its made-up study does not state
the rates or traffic it drew. So no row of its result tables is checked."""
import numpy as np
from scipy.stats import binom

import ag


def smallest(r, gamma, want=.8, alpha=.1):
    """Fewest served cases from which a certificate at least `want` likely. "From": it stays so for every larger count / the first count."""
    e = -1; first = None; last = 0
    for n in range(1, 16000):
        while binom.cdf(e + 1, n, alpha) <= gamma:
            e += 1
        while e >= 0 and binom.cdf(e, n, alpha) > gamma:
            e -= 1
        if e >= 0 and binom.cdf(e, n, r) >= want:
            first = first or n
        else:
            last = n
    return first, last + 1


def promise(draws=1000):
    """Four classes whose score says nothing: 4%, 8%, 11% and 14% wrong. How often does some certified unit truly miss 10% or more?"""
    rate = np.array([.04, .08, .11, .14]); broken = passed = 0
    for d in range(draws):
        r = np.random.default_rng([5, d]); cls = r.integers(0, 4, 1200); right = r.uniform(size=1200) >= rate[cls]
        _, o = ag.run(r.normal(size=(1200, 2)), right, cls, np.arange(400), np.arange(400, 1200), 3, seed=d)
        # class shares are equal and the features are noise, but the score also reads the class, so weigh each unit by who is served
        for j, k in enumerate(o["kept"]):
            if k is None:
                continue
            passed += 1; on = (o["unit"] == j) & (o["score"] >= k); broken_here = rate[cls[on]].mean() >= .1
            if broken_here:
                broken += 1; break
    return broken, passed


if __name__ == "__main__":
    for text, r, g, want in (("one group, true miss rate 0.05", .05, .05, 179), ("fifty groups, 0.05", .05, .001, 450), ("fifty groups, 0.09", .09, .001, 13407)):
        a, b = smallest(r, g); print(f"{text}: cases for an 80% chance to certify: first {a}, for good from {b}. Printed {want}: {'match' if want in (a, b) else 'NO MATCH'}")
    m = np.arange(59); v = float((binom.pmf(m, 58, .5) * ag.availability(m, 0., .05)).sum()) * .5
    print(f"N 58, half served, no misses: expected coverage {v:.4f}. Printed 0.2761: {'match' if round(v, 4) == .2761 else 'NO MATCH'}")
    b, n = promise(); print(f"made-up cases: some certified unit truly 10% wrong or more in {b} of 1000 draws (allowed 100); {n} units certified"); assert b <= 100
