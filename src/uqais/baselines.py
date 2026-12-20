"""The remaining baselines (refactor step R7 of docs/shared-split-spec.md), on the method interface of
uqais.methods: fit(build, bound), then decide(kept_back) from inputs alone.

- TreeLearner, the tree-based learner. A regression tree on the build cases' errors. Each leaf is a route.
  Each route's bound is learned on its own bound cases (uqais.route_bound). A leaf with too few bound cases
  is unbounded, and its cases go to the solver.
- ErrorPredictor, the learned error predictor: the plain version of learning to defer. A model of the
  error, fitted on build cases. On bound cases, the bound rule picks a multiplier q over the scores
  |error| / predicted error. Each case's bound is q times its predicted error. One route.
- LuminaryRebuild: what Luminary describes, an out-of-range score, then a calibrated 90% error bar, with
  flagged cases sent to the solver. The out-of-range rule is declared per source, not learned. The bar is
  the model's own spread where the source has one, else the error predictor's. It is calibrated on
  in-range bound cases with the error predictor's step. Their models are not public, so a win counts
  against this method, not their product.
- RandomSearch, the random search control: a same-budget random search over procedures, picked on build
  cases only. Its routes' bounds are then learned on bound cases. The space, the fitness and the budget
  here are placeholders: the evolutionary search (R9) fixes its own, and the control must use those.

Every method picks routes and fits models on build cases only, and learns bounds on bound cases only, so
a bound is never learned on the cases that chose its route. Every default below is a guess fixed before
any kept-back case is scored. Each method writes its choices into what fit() returns (run.json).
"""
import hashlib
import math
import random

from . import route_bound, splits
from .cases import CORE

ERROR_FLOOR = 1e-12


def features(cases):
    """The numeric columns every case has, other than the core columns and any answer column."""
    keys = None
    for c in cases:
        mine = {k for k, v in c.items() if k not in CORE and not splits.is_answer(k)
                and isinstance(v, (int, float)) and math.isfinite(v)}
        keys = mine if keys is None else keys & mine
    return sorted(keys or ())


def min_route(rule="tolerance", coverage=route_bound.COVERAGE, confidence=route_bound.CONFIDENCE):
    """The fewest bound cases a route needs for a finite bound under this rule: 29 for the tolerance rule
    at 90% and 95%, 9 for the conformal rule at 90%."""
    for n in range(1, 10_000):
        m = route_bound.rank(n, coverage, confidence) if rule == "tolerance" else route_bound.conformal_rank(n, coverage)
        if m is not None:
            return n
    raise ValueError("no route size gives a bound")


def default_min_leaf(n_build, n_bound, rule="tolerance"):
    """The fewest build cases a leaf may hold, so that it can expect enough bound cases for a bound:
    min_route scaled by the build-to-bound ratio. It uses the parts' sizes only, never an answer."""
    if n_bound == 0:
        return max(n_build, 1)
    return max(1, math.ceil(min_route(rule) * n_build / n_bound))


class Tree:
    """Axis-aligned splits. A case goes left when its value is at most the threshold. A leaf's name is its
    path, and that name is its route."""

    def __init__(self, name="all", feature=None, threshold=None, left=None, right=None):
        self.name, self.feature, self.threshold, self.left, self.right = name, feature, threshold, left, right

    def leaf(self, case):
        node = self
        while node.feature is not None:
            node = node.left if float(case[node.feature]) <= node.threshold else node.right
        return node.name

    def leaves(self):
        return [self.name] if self.feature is None else self.left.leaves() + self.right.leaves()

    def to_dict(self):
        if self.feature is None:
            return {"route": self.name}
        return {"feature": self.feature, "threshold": self.threshold,
                "left": self.left.to_dict(), "right": self.right.to_dict()}

    @staticmethod
    def child(path, feature, op, threshold):
        return " & ".join(path + (f"{feature}{op}{threshold:.6g}",))


def _cuts(cases, feature, min_leaf):
    """Midpoints between neighbouring distinct values that leave at least min_leaf cases on each side."""
    xs = sorted(float(c[feature]) for c in cases)
    return [(xs[k - 1] + xs[k]) / 2 for k in range(min_leaf, len(xs) - min_leaf + 1) if xs[k - 1] < xs[k]]


def _sse(ys):
    if not ys:
        return 0.0
    mean = sum(ys) / len(ys)
    return sum((y - mean) ** 2 for y in ys)


def grow(cases, ys, feats, depth, min_leaf, path=()):
    """CART on the errors: at each node, the split with the largest drop in squared error, if it drops."""
    node = Tree(" & ".join(path) or "all")
    if depth <= 0 or len(cases) < 2 * min_leaf:
        return node
    best, total = None, _sse(ys)
    for f in feats:
        for t in _cuts(cases, f, min_leaf):
            left = [y for c, y in zip(cases, ys) if float(c[f]) <= t]
            right = [y for c, y in zip(cases, ys) if float(c[f]) > t]
            s = _sse(left) + _sse(right)
            if best is None or s < best[0]:
                best = (s, f, t)
    if best is None or best[0] >= total * (1 - 1e-12):
        return node
    _, f, t = best
    on_left = [float(c[f]) <= t for c in cases]
    lc = [c for c, l in zip(cases, on_left) if l]
    rc = [c for c, l in zip(cases, on_left) if not l]
    ly = [y for y, l in zip(ys, on_left) if l]
    ry = [y for y, l in zip(ys, on_left) if not l]
    node.feature, node.threshold = f, t
    node.left = grow(lc, ly, feats, depth - 1, min_leaf, path + (f"{f}<={t:.6g}",))
    node.right = grow(rc, ry, feats, depth - 1, min_leaf, path + (f"{f}>{t:.6g}",))
    return node


def _route_decisions(kept_back, route_of, table):
    out = []
    for c in kept_back:
        r = route_of(c)
        entry = table.get(r, {"status": route_bound.UNBOUNDED, "bound": None})
        bounded = entry["status"] == "bounded"
        out.append({"case_id": c["case_id"], "route": r, "to_solver": not bounded,
                    "bound": entry["bound"] if bounded else None})
    return out


class TreeLearner:
    """The tree-based learner: a regression tree on build errors; leaves are routes; bounds per route."""

    name = "tree-learner"

    def __init__(self, max_depth=2, min_leaf=None, error="abs", rule="tolerance"):
        self.max_depth, self.min_leaf, self.error, self.rule = max_depth, min_leaf, error, rule
        self.tree = self.table = None

    def fit(self, build, bound):
        feats = features(build)
        ys = [route_bound.error(c, self.error) for c in build]
        min_leaf = self.min_leaf or default_min_leaf(len(build), len(bound), self.rule)
        self.tree = grow(build, ys, feats, self.max_depth, min_leaf)
        self.table = route_bound.route_bounds(bound, self.tree.leaf, self.error, rule=self.rule)
        return {"features": feats, "max_depth": self.max_depth, "min_leaf": min_leaf, "rule": self.rule,
                "fitted_on": "build", "tree": self.tree.to_dict(), "routes": self.table}

    def decide(self, kept_back):
        if self.tree is None:
            raise RuntimeError("fit first")
        return _route_decisions(kept_back, self.tree.leaf, self.table)


class LogLinear:
    """log(error + eps) as a ridge-regularised linear function of standardised features. Its prediction,
    exp(...), is always positive, so it can scale a bound. eps is 1% of the median build error."""

    def __init__(self, feats, mean, std, coef, intercept, eps):
        self.feats, self.mean, self.std, self.coef, self.intercept, self.eps = feats, mean, std, coef, intercept, eps

    @classmethod
    def fit(cls, cases, feats, ys, ridge=1.0):
        import numpy as np

        if not cases:
            return cls([], [], [], [], 0.0, 0.0)
        X = np.array([[float(c[f]) for f in feats] for c in cases], dtype=float).reshape(len(cases), len(feats))
        mean, std = X.mean(axis=0), X.std(axis=0)
        keep = [i for i in range(len(feats)) if std[i] > 0]
        med = float(np.median(ys))
        eps = 0.01 * med if med > 0 else ERROR_FLOOR
        t = np.log(np.asarray(ys, dtype=float) + eps)
        if not keep:
            return cls([], [], [], [], float(t.mean()), eps)
        Z = (X[:, keep] - mean[keep]) / std[keep]
        coef = np.linalg.solve(Z.T @ Z + ridge * np.eye(len(keep)), Z.T @ (t - t.mean()))
        return cls([feats[i] for i in keep], [float(mean[i]) for i in keep], [float(std[i]) for i in keep],
                   [float(v) for v in coef], float(t.mean()), eps)

    def predict(self, case):
        z = sum(w * (float(case[f]) - m) / s for f, m, s, w in zip(self.feats, self.mean, self.std, self.coef))
        return math.exp(self.intercept + z)

    def to_dict(self):
        return {"form": "log(error + eps) ~ ridge on standardised features", "features": self.feats,
                "mean": self.mean, "std": self.std, "coef": self.coef, "intercept": self.intercept, "eps": self.eps}


class ErrorPredictor:
    """The learned error predictor. scale=None fits LogLinear on build cases; scale="<column>" takes the
    case's own spread from that column instead (the Luminary rebuild uses this for a model's error bar).
    One route, "all". Each case's bound is q times its scale; q comes from the bound rule on bound cases."""

    name = "error-predictor"

    def __init__(self, error="abs", rule="tolerance", ridge=1.0, scale=None, route="all"):
        self.error, self.rule, self.ridge, self.scale, self.route = error, rule, ridge, scale, route
        self.model = self.q = None

    def scale_of(self, case):
        s = float(case[self.scale]) if self.scale else self.model.predict(case)
        if not s > 0:
            raise ValueError(f"{case['case_id']}: scale {s} is not positive")
        return s

    def fit(self, build, bound):
        if self.scale is None:
            feats = features(build)
            self.model = LogLinear.fit(build, feats, [route_bound.error(c, self.error) for c in build], self.ridge)
        for c in bound:
            if c.get("part") not in (None, "bound"):
                raise ValueError(f"{c['case_id']} is a {c['part']} case: q is learned on bound cases only")
        scores = [route_bound.error(c, self.error) / self.scale_of(c) for c in bound]
        self.q = {**route_bound.bound(scores, rule=self.rule), "score": "|error| / scale"}
        return {"rule": self.rule, "scale": self.scale or "learned on build",
                "model": self.model.to_dict() if self.model else None, "q": self.q}

    def bound_of(self, case):
        return self.q["bound"] * self.scale_of(case) if self.q["status"] == "bounded" else None

    def decide(self, kept_back):
        if self.q is None:
            raise RuntimeError("fit first")
        out = []
        for c in kept_back:
            b = self.bound_of(c)
            out.append({"case_id": c["case_id"], "route": self.route, "to_solver": b is None, "bound": b})
        return out


#: The out-of-range score per source, declared, not learned: (column, flagged at or above, where it comes from).
OUT_OF_RANGE = {
    "drivaerml": ("guard_isolation_score", 0.008298,
                  "the dataset authors' isolation envelope: in range <= 0.008292, out of range >= 0.008298 "
                  "(studies/drivaerml/gate-report.md); it matches the split's strata on all 145 cars"),
    "pipe": ("guard_closure_fired", 1, "PhysMAP's closure-validity flag; it fires on every entrance row"),
}
#: The model's own error bar per source, where it has one. Elsewhere the error predictor's is used.
SPREAD = {"pipe": "guard_predicted_std"}


class LuminaryRebuild:
    """An out-of-range score, then a calibrated 90% error bar on the cases it does not flag. Flagged cases
    go to the solver on route "out-of-range". The bar is fitted and calibrated on in-range cases only."""

    name = "luminary-rebuild"

    def __init__(self, source, out_of_range=None, spread="default", error="abs", rule="tolerance", ridge=1.0):
        if out_of_range is None:
            if source not in OUT_OF_RANGE:
                raise ValueError(f"{source}: no out-of-range score is declared; pass out_of_range=(column, threshold)")
            out_of_range = OUT_OF_RANGE[source][:2]
        self.column, self.threshold = out_of_range
        self.spread = SPREAD.get(source) if spread == "default" else spread
        self.bar = ErrorPredictor(error, rule, ridge, scale=self.spread, route="in-range")
        self.fitted = False

    def flagged(self, case):
        return float(case[self.column]) >= self.threshold

    def fit(self, build, bound):
        inside_build = [c for c in build if not self.flagged(c)]
        inside_bound = [c for c in bound if not self.flagged(c)]
        learned = self.bar.fit(inside_build, inside_bound)
        self.fitted = True
        return {"out_of_range": {"column": self.column, "flagged_at_or_above": self.threshold},
                "flagged": {"build": len(build) - len(inside_build), "bound": len(bound) - len(inside_bound)},
                "error_bar": learned}

    def decide(self, kept_back):
        if not self.fitted:
            raise RuntimeError("fit first")
        inside = {d["case_id"]: d for d in self.bar.decide([c for c in kept_back if not self.flagged(c)])}
        return [inside.get(c["case_id"]) or {"case_id": c["case_id"], "route": "out-of-range", "to_solver": True,
                                             "bound": None} for c in kept_back]


class RandomSearch:
    """The random search control: `budget` random procedures, each scored on build cases only; the best is
    kept and its routes' bounds are learned on bound cases.

    Placeholder space: trees of depth at most max_depth, with random features and random cuts, every leaf
    holding at least min_leaf build cases (the tree learner's space, searched at random). Placeholder
    fitness: the share of build cases on leaves whose 90% conformal error on build is at most T, averaged
    over the thresholds. Ties keep the first found. The seed is derived from the source unless given."""

    name = "random-search"
    SEED_STRING = "uqais-random-search-v1"

    def __init__(self, source, thresholds, budget=500, max_depth=2, min_leaf=None, seed=None, error="abs",
                 rule="tolerance"):
        values = list(thresholds.values()) if isinstance(thresholds, dict) else list(thresholds)
        if not values:
            raise ValueError("the random search needs the thresholds its fitness is scored at")
        self.thresholds = [float(t) for t in values]
        self.budget, self.max_depth, self.min_leaf, self.error, self.rule = budget, max_depth, min_leaf, error, rule
        self.seed = self.derive_seed(source) if seed is None else int(seed)
        self.tree = self.table = None

    @classmethod
    def derive_seed(cls, source):
        return int(hashlib.sha256(f"{cls.SEED_STRING}:{source}".encode()).hexdigest()[:8], 16)

    def sample(self, rng, cases, feats, depth, min_leaf, path=()):
        node = Tree(" & ".join(path) or "all")
        options = [(f, cuts) for f in feats for cuts in [_cuts(cases, f, min_leaf)] if cuts] if depth > 0 else []
        if not options:
            return node
        f, cuts = rng.choice(options)
        t = rng.choice(cuts)
        node.feature, node.threshold = f, t
        node.left = self.sample(rng, [c for c in cases if float(c[f]) <= t], feats, depth - 1, min_leaf,
                                path + (f"{f}<={t:.6g}",))
        node.right = self.sample(rng, [c for c in cases if float(c[f]) > t], feats, depth - 1, min_leaf,
                                 path + (f"{f}>{t:.6g}",))
        return node

    def fitness(self, tree, build, ys):
        by_leaf = {}
        for c, y in zip(build, ys):
            by_leaf.setdefault(tree.leaf(c), []).append(y)
        est = {r: route_bound.bound(e, rule="conformal")["bound"] for r, e in by_leaf.items()}
        shares = [sum(len(by_leaf[r]) for r, b in est.items() if b is not None and b <= t) / len(build)
                  for t in self.thresholds]
        return sum(shares) / len(shares)

    def fit(self, build, bound):
        if not build:
            raise ValueError("the random search needs build cases")
        rng = random.Random(self.seed)
        feats = features(build)
        ys = [route_bound.error(c, self.error) for c in build]
        min_leaf = self.min_leaf or default_min_leaf(len(build), len(bound), self.rule)
        best = None
        for i in range(self.budget):
            tree = self.sample(rng, build, feats, rng.randint(0, self.max_depth), min_leaf)
            f = self.fitness(tree, build, ys)
            if best is None or f > best[0]:
                best = (f, i, tree)
        self.tree = best[2]
        self.table = route_bound.route_bounds(bound, self.tree.leaf, self.error, rule=self.rule)
        return {"seed": self.seed, "budget": self.budget, "thresholds": self.thresholds, "features": feats,
                "max_depth": self.max_depth, "min_leaf": min_leaf, "rule": self.rule, "picked_on": "build",
                "best_fitness": best[0], "best_index": best[1], "tree": self.tree.to_dict(), "routes": self.table,
                "placeholder": "space, fitness and budget wait on the evolutionary search (R9)"}

    def decide(self, kept_back):
        if self.tree is None:
            raise RuntimeError("fit first")
        return _route_decisions(kept_back, self.tree.leaf, self.table)
