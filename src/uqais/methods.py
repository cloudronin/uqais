"""One interface for every method (refactor step R4 of docs/shared-split-spec.md).

A method learns on the build and bound parts, then decides each kept-back case from its inputs alone:

    method.fit(build, bound)            # cases with answers (uqais.splits.load)
    method.decide(kept_back)            # inputs only -> [{"case_id", "route", "to_solver", "bound"}]

`run` does this on the shared split and writes the predictions file that uqais.splits.score hashes
before it joins any answer. The derived router, the tree-based learner, the learned error predictor,
the random search control, the Luminary rebuild and the random-runs reference all plug in here.
This file has the first two: the one-entry table and the random-runs reference. uqais.baselines has the
other four (R7). Run any of them on a source's shared split with

    python -m uqais.methods <method> <source> <folder> [--threshold NAME=T ...] [--rule conformal] [--random-runs]

It writes the case table into <folder> (cases.csv without kept-back answers, kept_back_answers.csv for the
scorer only) and the predictions file <folder>/<method>.jsonl. It never reads a kept-back answer.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import domain, route_bound, splits


class OneEntryTable:
    """One route for every case. Its bound is learned on all bound cases; under 29 it is unbounded."""

    name = "one-entry-table"

    def __init__(self, error="abs", rule="tolerance"):
        self.error = error
        self.rule = rule
        self.table = None

    def fit(self, build, bound):
        self.table = route_bound.route_bounds(bound, lambda case: "all", self.error, rule=self.rule)
        return self.table

    def decide(self, kept_back):
        if self.table is None:
            raise RuntimeError("fit first")
        entry = self.table.get("all", {"status": route_bound.UNBOUNDED, "bound": None})
        bounded = entry["status"] == "bounded"
        return [{"case_id": c["case_id"], "route": "all", "to_solver": not bounded,
                 "bound": entry["bound"] if bounded else None} for c in kept_back]


class RandomRuns:
    """The random-runs reference for one method: the same number of kept-back cases go to the solver as that
    method sends, chosen at random. The rest keep the one-entry bound learned on all bound cases.

    The choice is fixed by a logged seed, derived from the source and the method's name unless given:
    cases are ordered by SHA-256 of "<seed>:<case_id>" and the first k go to the solver. It is scored on the
    same kept-back cases as the method. Not the random search control, which is a same-budget random search
    over procedures for the evolutionary search."""

    SEED_STRING = "uqais-random-runs-v1"

    def __init__(self, method, source, seed=None, error="abs"):
        self.method = method
        self.name = f"random-runs[{method.name}]"
        self.seed = self.derive_seed(source, method.name) if seed is None else int(seed)
        self.table = OneEntryTable(error)
        self.matched = None

    @classmethod
    def derive_seed(cls, source, method_name):
        return int(hashlib.sha256(f"{cls.SEED_STRING}:{source}:{method_name}".encode()).hexdigest()[:8], 16)

    def fit(self, build, bound):
        return {"method": self.method.fit(build, bound), "one_entry": self.table.fit(build, bound), "seed": self.seed}

    def decide(self, kept_back):
        k = sum(1 for d in self.method.decide(kept_back) if d["to_solver"])
        self.matched = k
        ranked = sorted(kept_back, key=lambda c: hashlib.sha256(f"{self.seed}:{c['case_id']}".encode()).hexdigest())
        chosen = {c["case_id"] for c in ranked[:k]}
        rest = {d["case_id"]: d for d in self.table.decide(kept_back)}
        return [{"case_id": c["case_id"], "route": "random" if c["case_id"] in chosen else "all",
                 "to_solver": c["case_id"] in chosen or rest[c["case_id"]]["to_solver"],
                 "bound": None if c["case_id"] in chosen else rest[c["case_id"]]["bound"]} for c in kept_back]


def run(method, source, cases_csv, out_path, root=None):
    """Fit on build and bound, decide kept-back from inputs only, write the predictions file (JSONL).

    Also writes <out_path>.run.json: what was learned, the count sent to the solver, the predictions' SHA-256,
    and for the random-runs reference its seed and the count it matched."""
    from .cases import read

    table = read(cases_csv)
    build = splits.load(source, "build", table, root)
    bound = splits.load(source, "bound", table, root)
    kept_back = splits.load(source, "kept_back", table, root)
    return write_predictions(method, build, bound, kept_back, out_path, source)


def write_predictions(method, build, bound, kept_back, out_path, source):
    """Fit, decide, write the predictions file and its run.json. Refuses a kept-back case with an answer."""
    if any(splits.is_answer(k) for c in kept_back for k in c):
        raise splits.SplitError("a kept-back case carries an answer field")
    for part, cases in (("build", build), ("bound", bound), ("kept-back", kept_back)):
        domain.refuse_hidden(cases, f"{part} case")
    learned = method.fit(build, bound)
    decisions = method.decide(kept_back)
    Path(out_path).write_text("".join(json.dumps(d) + "\n" for d in decisions))
    info = {"method": method.name, "source": source, "learned": learned, "n": len(decisions),
            "to_solver": sum(1 for d in decisions if d["to_solver"]),
            "predictions_sha256": hashlib.sha256(Path(out_path).read_bytes()).hexdigest()}
    for attr in ("seed", "matched"):
        if getattr(method, attr, None) is not None:
            info[attr] = getattr(method, attr)
    Path(str(out_path) + ".run.json").write_text(json.dumps(info, indent=1) + "\n")
    return info


METHODS = ("one-entry-table", "tree-learner", "error-predictor", "luminary-rebuild", "random-search")


def make(name, source, thresholds=None, rule="tolerance"):
    """A method by name, with its defaults. Only the random search needs thresholds (for its fitness); by
    default it takes the tiers in the source's domain file."""
    from . import baselines

    if name == "one-entry-table":
        return OneEntryTable(rule=rule)
    if name == "tree-learner":
        return baselines.TreeLearner(rule=rule)
    if name == "error-predictor":
        return baselines.ErrorPredictor(rule=rule)
    if name == "luminary-rebuild":
        return baselines.LuminaryRebuild(source, rule=rule)
    if name == "random-search":
        return baselines.RandomSearch(source, thresholds or domain.tiers(source), rule=rule)
    raise ValueError(f"method must be one of {METHODS}")


def main(argv=None):
    from . import cases

    p = argparse.ArgumentParser(prog="python -m uqais.methods", description=__doc__.split("\n")[0])
    p.add_argument("method", choices=METHODS)
    p.add_argument("source")
    p.add_argument("folder")
    p.add_argument("--threshold", action="append", default=[], metavar="NAME=T",
                   help="a threshold for the random search's fitness; repeat for each "
                        "(default: the tiers in studies/domains/<source>.json)")
    p.add_argument("--rule", choices=route_bound.RULES, default="tolerance")
    p.add_argument("--random-runs", action="store_true", help="also write the random-runs reference for it")
    a = p.parse_args(argv)
    thresholds = dict(t.split("=", 1) for t in a.threshold)
    folder = Path(a.folder)
    hashes = cases.write(a.source, folder)
    method = make(a.method, a.source, {k: float(v) for k, v in thresholds.items()}, a.rule)
    runs = [method] + ([RandomRuns(method, a.source)] if a.random_runs else [])
    for m in runs:
        out = folder / f"{m.name.replace('[', '_').replace(']', '')}.jsonl"
        info = run(m, a.source, folder / "cases.csv", out)
        print(json.dumps({"method": info["method"], "source": a.source, "n": info["n"],
                          "to_solver": info["to_solver"], "predictions": str(out),
                          "predictions_sha256": info["predictions_sha256"],
                          "cases_csv_sha256": hashes["cases.csv"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
