"""One interface for every method (refactor step R4 of docs/shared-split-spec.md).

A method learns on the build and bound parts, then decides each kept-back case from its inputs alone:

    method.fit(build, bound)            # cases with answers (uqais.splits.load)
    method.decide(kept_back)            # inputs only -> [{"case_id", "route", "to_solver", "bound"}]

`run` does this on the shared split and writes the predictions file that uqais.splits.score hashes
before it joins any answer. The derived router, the tree-based learner, the learned error predictor,
the random search control, the Luminary rebuild and the random-runs reference all plug in here.
This file has the first: the one-entry table.
"""
import json
from pathlib import Path

from . import route_bound, splits


class OneEntryTable:
    """One route for every case. Its bound is learned on all bound cases; under 29 it is unbounded."""

    name = "one-entry-table"

    def __init__(self, error="abs"):
        self.error = error
        self.table = None

    def fit(self, build, bound):
        self.table = route_bound.route_bounds(bound, lambda case: "all", self.error)
        return self.table

    def decide(self, kept_back):
        if self.table is None:
            raise RuntimeError("fit first")
        entry = self.table.get("all", {"status": route_bound.UNBOUNDED, "bound": None})
        bounded = entry["status"] == "bounded"
        return [{"case_id": c["case_id"], "route": "all", "to_solver": not bounded,
                 "bound": entry["bound"] if bounded else None} for c in kept_back]


def run(method, source, cases_csv, out_path, root=None):
    """Fit on build and bound, decide kept-back from inputs only, write the predictions file (JSONL)."""
    from .cases import read

    table = read(cases_csv)
    build = splits.load(source, "build", table, root)
    bound = splits.load(source, "bound", table, root)
    kept_back = splits.load(source, "kept_back", table, root)
    if any(splits.is_answer(k) for c in kept_back for k in c):
        raise splits.SplitError("a kept-back case carries an answer field")
    learned = method.fit(build, bound)
    decisions = method.decide(kept_back)
    Path(out_path).write_text("".join(json.dumps(d) + "\n" for d in decisions))
    return {"method": method.name, "source": source, "learned": learned, "n": len(decisions)}
