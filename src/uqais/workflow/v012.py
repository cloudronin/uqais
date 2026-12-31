"""UQAIS v0.12 as six parts: the default in every slot.

The rule is docs/protocols/uqais-v0.12.md. The frozen file is studies/tacr-bakeoff-2/methods/fix3.py. This is the same
arithmetic cut at the step boundaries. tests/test_steps.py checks that both give the same decisions.
"""
import collections
from functools import cache

import numpy as np

from .engine import CannotRun

WRONG, RISK = .1, .05


@cache
def most_wrong(m, tries):
    """The most wrong answers among m fresh checks that still pass, -1 if none do."""
    from scipy.stats import binom
    ks = np.arange(m + 1)
    z = ks[binom.cdf(ks, m, WRONG) <= RISK / tries]
    return int(z.max()) if len(z) else -1


@cache
def pass_chance(rate, m, tries):
    from scipy.stats import binom
    top = most_wrong(m, tries)
    return 0. if top < 0 else float(binom.cdf(top, m, rate))


class Group:
    """The declared group, and for each input whether the case is below, inside or above the training range."""

    def group(self, cases, learn, job):
        cells = [c["cell"] if isinstance(c.get("cell"), tuple) else (c.get("cell", c["group"]),) for c in cases]
        train = np.array([c["role"] == "train" for c in cases])
        if train.any() and "cell" not in cases[0]:
            x = np.array([c["x"] for c in cases])
            lo, hi = x[train].min(0), x[train].max(0)
            hi = hi + 1e-9 * np.maximum(1, np.abs(hi))
            codes = (x >= lo).astype(int) + (x >= hi)
            cells = [(c["group"], *map(int, row)) for c, row in zip(cases, codes)]
        return [str(cell) for cell in cells]


def table(cases):
    """Inputs and the fast answer, as the score reads them."""
    return np.column_stack([np.array([c["x"] for c in cases]).reshape(len(cases), -1), [c["pred"] for c in cases]])


class Score:
    """A random forest that learns the size of the error. Learning cases are scored by forests that did not see them."""

    def score(self, learn, cases, job):
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import KFold, cross_val_predict
        fit = [c for c in learn if c["role"] == "learn"]
        if len(fit) < 5:
            raise CannotRun("needs at least five build cases and one certification case")
        X, y, seed = table(fit), np.array([c["error"] for c in fit]), job["seed"]
        forest = lambda: RandomForestRegressor(40, min_samples_leaf=5, random_state=seed)
        own = iter(cross_val_predict(forest(), X, y, cv=KFold(5, shuffle=True, random_state=seed)).tolist())
        rest = forest().fit(X, y).predict(table(cases)).tolist() if cases else []
        return dict(learn=[next(own) if c["role"] == "learn" else 0. for c in learn], cases=rest)


class Regions:
    """The best cutoff in each group, and how many groups to try. Reads the proof cases only as a count for each group."""

    def regions(self, learn, cases, job):
        fit = [c for c in learn if c["role"] == "learn"]
        count = collections.Counter(c["label"] for c in cases if c["role"] == "proof")
        label, score = np.array([c["label"] for c in fit]), np.array([c["score"] for c in fit])
        bad = np.array([c["bad"] for c in fit], bool)

        def best(z, tries):
            m = label == z
            s, w = score[m], bad[m]
            o = np.argsort(s, kind="stable")
            cw, v = np.cumsum(w[o]), (0., None)
            for j in range(len(o)):
                if j + 1 < len(o) and s[o[j + 1]] == s[o[j]]:
                    continue
                share = (j + 1) / len(o)
                mm = int(round(share * count[z]))
                worth = mm * pass_chance(round((cw[j] + .5) / (j + 2), 6), mm, tries)
                if worth > v[0]:
                    v = (worth, float(s[o[j]]) if j + 1 < len(o) else None, True)
            return v

        names = [z for z in sorted(count) if (label == z).any()]
        top = (0., [], 1)
        for tries in range(1, len(names) + 1):
            r = sorted(((best(z, tries), z) for z in names), key=lambda t: -t[0][0])[:tries]
            total = sum(t[0][0] for t in r)
            if total > top[0]:
                top = (total, [dict(label=z, cutoff=v[1]) for v, z in r if len(v) == 3], tries)
        return dict(regions=top[1], tries=top[2])


class Checks:
    """Every learning case, then every proof case, all at once."""

    def learn_checks(self, cases, budget, job):
        ids = [c["case_id"] for c in cases if c["role"] == "learn"]
        if len(ids) < 5 or not any(c["role"] == "proof" for c in cases):
            raise CannotRun("needs at least five build cases and one certification case")
        return ids

    def proof_checks(self, plan, state, budget, job):
        return "all"


class Prove:
    """An exact binomial test in each region, once, with the 5% miss chance shared over the regions tried."""

    rounds = False
    promise = dict(wrong=WRONG, confidence=1 - RISK)

    def prove(self, plan, proof, job):
        return ["trust" if p and sum(c["bad"] for c in p) <= most_wrong(len(p), plan["tries"]) else "refuse" for p in proof]

    def fewest(self, tries):
        """The fewest clean checks with which a region can pass."""
        return next(m for m in range(1, 10 ** 6) if most_wrong(m, tries) >= 0)


class Act:
    """Keep the answer in a proved region. Send every other case to the solver."""

    def act(self, cases, plan, job):
        return ["keep" if c["proved"] else "solver" for c in cases]
