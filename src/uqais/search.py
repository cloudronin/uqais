"""The search harness (refactor step R9 of docs/shared-split-spec.md): it scores candidate procedures on
dev surrogates only, inside a budget fixed before the run.

What it guarantees:

- **Dev only.** A pool holds sources whose role in studies/splits/rules.json is "dev" (the pipe and
  DrivAerML) and variants of them (uqais.variants). It refuses a test or holdout source, and a variant of
  one. Nothing here reads a test or holdout case.
- **Predictions before answers.** For each surrogate, the candidate fits on build and bound cases,
  decides the kept-back cases from inputs alone, and the decisions are hashed before any answer is joined.
- **A fixed budget.** `run` evaluates at most `budget` candidates, logs every one (JSONL), and stops.
- **The stop line.** It scores the tree-based learner on the same pool first. At the end it says whether
  any candidate beat it; if none did, the search reports "not possible".
- **Closed after the freeze.** Once studies/splits/freeze.json exists, `run` refuses: a change after the
  freeze needs a new holdout.

Variants' kept-back cases are never the parent's kept-back cases (uqais.variants keeps those out), so a
pool of variants reads no parent kept-back answer. A parent source's own kept-back answers are read only
with include_parents=True; the spec allows dev kept-back cases as search fitness, and the pool logs that
read in touched.jsonl.

The default fitness, a guess fixed before the run: for each surrogate and threshold, the share of
kept-back cases accepted on routes whose kept-back coverage reaches 90% (other accepted cases count as
solver runs, so a route cannot win with bounds that miss), averaged over the thresholds; averaged over each
parent's surrogates; then over parents, so variants count as repeats, not sources.

What proposes candidates is the search itself. `random_proposer` is the random search control: give it
the same space and budget as the evolutionary run. `baseline_space` is a placeholder space.
"""
import hashlib
import json
import random
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import domain, splits
from .score import accepted

COVERAGE = 0.90


class NotDev(splits.SplitError):
    """A test or holdout source, or a variant of one, was offered to the search."""


def roles(root=None):
    return {s: e.get("role") for s, e in splits.rules(root)["sources"].items()}


def require_open(root=None):
    path = Path(root or splits.splits_dir()) / "freeze.json"
    if path.exists():
        raise splits.SplitError(f"{path} exists: the procedure is frozen, and a change needs a new holdout")


class Surrogate:
    """One dev surrogate: its build and bound cases with answers, its kept-back inputs, and where its
    kept-back answers are. The answers are read only by `evaluate`, after the decisions are hashed."""

    def __init__(self, name, parent, build, bound, kept_back, answers):
        if any(splits.is_answer(k) for c in kept_back for k in c):
            raise splits.SplitError(f"{name}: a kept-back case carries an answer field")
        self.name, self.parent, self.build, self.bound, self.kept_back = name, parent, build, bound, kept_back
        self._answers = answers

    def answers(self):
        a = self._answers
        rows = splits._read_table(a) if not isinstance(a, list) else a
        return {r["case_id"]: r for r in rows}


class DevPool:
    """Dev surrogates for the search: parent sources (only with include_parents=True) and variant folders."""

    def __init__(self, parents=(), variant_dirs=(), include_parents=False, root=None):
        from . import cases, variants

        dev = {s for s, role in roles(root).items() if role == "dev"}
        for p in parents:
            if p not in dev:
                raise NotDev(f"{p} is not a dev source (role {roles(root).get(p)!r}); the search loads dev only")
        if parents and not include_parents:
            raise splits.SplitError("a parent source's kept-back answers are read only with include_parents=True")
        self.surrogates = []
        self._tmp = tempfile.TemporaryDirectory() if parents else None
        for p in parents:
            folder = Path(self._tmp.name) / p
            cases.write(p, folder, root)
            table = cases.read(folder / "cases.csv")
            parts = {part: splits.load(p, part, table, root) for part in splits.PARTS}
            self.surrogates.append(Surrogate(p, p, parts["build"], parts["bound"], parts["kept_back"],
                                             folder / "kept_back_answers.csv"))
            if root is None:
                splits.log_touch(p, "kept_back", count=len(parts["kept_back"]),
                                 purpose="search fitness on dev kept-back (the spec allows it)")
        for d in variant_dirs:
            doc = json.loads((Path(d) / "split.json").read_text())
            if doc.get("source") not in dev:
                raise NotDev(f"{d}: a variant of {doc.get('source')!r}, which is not a dev source")
            problems = variants.check(d, root)
            if problems:
                raise splits.SplitError(f"{d}: {'; '.join(problems)}")
            self.surrogates.append(Surrogate(doc["variant"], doc["source"], variants.load(d, "build"),
                                             variants.load(d, "bound"), variants.load(d, "kept_back"),
                                             Path(d) / "kept_back_answers.csv"))

    @classmethod
    def of(cls, surrogates):
        """A pool of ready-made surrogates (for tests and made-up data)."""
        pool = cls.__new__(cls)
        pool.surrogates, pool._tmp = list(surrogates), None
        return pool

    def names(self):
        return [s.name for s in self.surrogates]


def coverage_share(decisions, truth, threshold, coverage=COVERAGE):
    """The share of cases accepted at `threshold` on routes whose accepted cases stay within their bound
    at least `coverage` of the time."""
    by_route = {}
    for d in decisions:
        if accepted(d, threshold):
            a = truth[d["case_id"]]
            err = abs(float(a["qoi_predicted"]) - float(a["qoi_reference"]))
            by_route.setdefault(d["route"], []).append(err <= float(d["bound"]))
    held = [w for w in by_route.values() if sum(w) / len(w) >= coverage]
    return sum(len(w) for w in held) / len(decisions) if decisions else 0.0


def pool_thresholds(pool, thresholds=None):
    """{parent: {tier: T}}: the given thresholds, or each parent's tiers from its domain file."""
    if thresholds is not None:
        return thresholds
    return {p: domain.tiers(p) for p in sorted({s.parent for s in pool.surrogates})}


def evaluate(make, pool, thresholds=None, coverage=COVERAGE):
    """Fitness of one candidate on the pool. make(surrogate) returns a fresh method. thresholds:
    {parent: {name: T}}, by default each parent's tiers from its domain file. Returns {"fitness",
    "by_parent", "surrogates": [...]}."""
    thresholds = pool_thresholds(pool, thresholds)
    rows, by_parent = [], {}
    for s in pool.surrogates:
        if s.parent not in thresholds:
            raise ValueError(f"no thresholds for {s.parent}")
        for part, cases in (("build", s.build), ("bound", s.bound), ("kept-back", s.kept_back)):
            domain.refuse_hidden(cases, f"{s.name} {part} case")
        method = make(s)
        method.fit(s.build, s.bound)
        decisions = method.decide(s.kept_back)
        text = "".join(json.dumps(d, sort_keys=True) + "\n" for d in decisions)
        sha = hashlib.sha256(text.encode()).hexdigest()
        truth = s.answers()
        shares = {n: coverage_share(decisions, truth, t, coverage) for n, t in thresholds[s.parent].items()}
        f = sum(shares.values()) / len(shares)
        rows.append({"surrogate": s.name, "parent": s.parent, "predictions_sha256": sha, "n": len(decisions),
                     "to_solver": sum(1 for d in decisions if d["to_solver"]), "share_served": shares,
                     "fitness": f})
        by_parent.setdefault(s.parent, []).append(f)
    means = {p: sum(v) / len(v) for p, v in by_parent.items()}
    return {"fitness": sum(means.values()) / len(means) if means else 0.0, "by_parent": means, "surrogates": rows}


def reference_tree(surrogate):
    from .baselines import TreeLearner

    return TreeLearner()


def run(propose, pool, thresholds, budget, seed, log_path, reference=reference_tree, coverage=COVERAGE,
        root=None):
    """Evaluate candidates from propose(history, rng) until `budget` have been scored. thresholds=None
    takes each parent's tiers from its domain file; the start record logs the values used.

    A candidate is {"id", "describe", "make"}: make(surrogate) returns a fresh method. history is a list of
    (candidate, fitness). Every evaluation goes to log_path as one JSON line. Returns the summary."""
    require_open(root)
    if budget < 1:
        raise ValueError("the budget is fixed before the run and must be at least 1")
    rng = random.Random(seed)
    log = Path(log_path)
    thresholds = pool_thresholds(pool, thresholds)
    units = {}
    for p in thresholds:
        try:
            units[p] = domain.describe(p)["unit"]
        except domain.DomainError:
            units[p] = None
    ref = evaluate(reference, pool, thresholds, coverage)

    def write(rec):
        with log.open("a") as f:
            f.write(json.dumps(rec) + "\n")

    write({"kind": "start", "time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "budget": budget,
           "seed": seed, "pool": pool.names(), "thresholds": thresholds, "units": units, "coverage": coverage,
           "split": {"version": splits.VERSION}, "reference": {"name": "tree-learner", **ref}})
    history, best, n, generation = [], None, 0, 0
    while n < budget:
        candidates = propose(history, rng)
        if not candidates:
            break
        for c in candidates:
            if n >= budget:
                break
            res = evaluate(c["make"], pool, thresholds, coverage)
            n += 1
            history.append((c, res["fitness"]))
            write({"kind": "candidate", "generation": generation, "n": n, "id": c["id"], "describe": c["describe"],
                   **res})
            if best is None or res["fitness"] > best[1]:
                best = (c, res["fitness"])
        generation += 1
    summary = {"kind": "end", "evaluated": n, "generations": generation, "budget": budget,
               "best": {"id": best[0]["id"], "describe": best[0]["describe"], "fitness": best[1]} if best else None,
               "reference_fitness": ref["fitness"],
               "beats_reference": bool(best and best[1] > ref["fitness"]),
               "stop_line": None if best and best[1] > ref["fitness"]
               else "no candidate beat the tree-based learner on dev: report not possible"}
    write(summary)
    return summary


def baseline_space(rule="tolerance"):
    """A placeholder space: the R7 baselines with a few settings each. The evolutionary run brings its own."""
    from . import baselines
    from .methods import OneEntryTable

    def sample(rng):
        kind = rng.choice(["one-entry", "tree", "error-predictor"])
        if kind == "one-entry":
            return {"kind": kind}, lambda s: OneEntryTable(rule=rule)
        if kind == "tree":
            depth = rng.choice([1, 2, 3])
            return {"kind": kind, "max_depth": depth}, lambda s: baselines.TreeLearner(max_depth=depth, rule=rule)
        ridge = rng.choice([0.1, 1.0, 10.0])
        return {"kind": kind, "ridge": ridge}, lambda s: baselines.ErrorPredictor(rule=rule, ridge=ridge)

    return sample


def random_proposer(space, per_generation=10):
    """The random search control: each generation draws per_generation candidates from `space` at random,
    ignoring history. Run it with the evolutionary run's space, budget and fitness."""
    def propose(history, rng):
        out = []
        for _ in range(per_generation):
            describe, make = space(rng)
            cid = hashlib.sha256(json.dumps(describe, sort_keys=True).encode()).hexdigest()[:10]
            out.append({"id": cid, "describe": describe, "make": make})
        return out

    return propose
