"""Frozen analytical experiment. Run from repo root with installed editable project."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

from uqais.interval import Axis, Interval, finite, route

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RQ = HERE.parent / "rq1-throwaway"
SPEC = importlib.util.spec_from_file_location("draw", RQ / "steps4to7/draw.py")
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)
D.B.PIPE_RULE = "gnielinski-2013"
PAIRS = [(1200, 1800), (2000, 2600), (2600, 3400), (3500, 4500),
         (4000, 6000), (8000, 12000), (1800, 4800)]
AXES = {"Re": Axis(200, 50000, "1", (2300, 4000))}
STATES = sorted(set(sum(PAIRS, ())))
TOL = .15


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    predict = D.pipe_surrogate()
    seen = {(r, p) for r in D.B.logspace(200, 5e4, 14) for p in (.7, 1.5, 3., 7.)}
    records = []

    def sample(phase, re, n):
        rng = np.random.default_rng([phase, re])
        rows = []
        for _ in range(n):
            pr = D.logu(rng, .7, 7.)
            assert (re, pr) not in seen
            seen.add((re, pr))
            rows.append(D.pipe_truth(dict(Re=re, Pr=pr, wall="uniform_heat_flux")))
        out = []
        for row, pred in zip(rows, predict(rows), strict=True):
            truth = row["truth"]
            err = float(abs(pred - truth) / truth)
            records.append((phase, re, row["Pr"], truth, float(pred), err))
            out.append(err)
        return out

    calibration = {r: sample(70701, r, 100) for r in STATES}

    def decide(states):
        return finite(states, calibration, TOL, family_size=2*len(STATES))

    table, evidence = decide(STATES)
    decisions = {pair: decide(pair)[0] for pair in PAIRS}
    grids = {pair: list(range(pair[0], pair[1]+1, (pair[1]-pair[0])//20)) for pair in PAIRS}
    audit = {r: sample(70702, r, 200) for r in sorted(set().union(*grids.values()))}
    for r, row in evidence.items():
        row.update(audit_n=200, within_limit=sum(e <= row["bound"] for e in audit[r]),
                   within_tolerance=sum(e <= TOL for e in audit[r]))
    queries = []
    for pair, grid in grids.items():
        interval = route({"Re": Interval(*pair, "1", "plan.md")}, AXES)
        hits = [sum(e <= TOL for e in audit[r]) for r in grid]
        endpoints = min(hits[0], hits[-1]) >= 180
        midpoint = hits[10] >= 180
        queries.append(dict(Re=pair, continuous=vars(interval), finite=vars(decisions[pair]),
                            grid=grid, within_15pct_of_200=hits, midpoint_pass=midpoint,
                            ends_pass=endpoints, ends_miss=endpoints and min(hits)<180,
                            midpoint_miss=midpoint and min(hits)<180,
                            worst_observed=max(max(audit[r]) for r in grid)))
    with (HERE / "samples.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["phase_seed", "Re", "Pr", "Nu", "prediction", "relative_error"])
        writer.writerows(records)
    files = [HERE / f for f in ("plan.md", "run.py", "requirements.txt", "samples.csv")]
    files += [ROOT / "docs/protocols/uqais-v0.7.md", ROOT / "src/uqais/interval.py",
              RQ / "build.py", Path(D.__file__), RQ / "steps4to7/contracts/pipe-wall-unknown.json",
              ROOT / "src/uqais/route_bound.py"]
    result = dict(protocol="v0.7 candidate", signed=False, sha256={str(p.relative_to(ROOT)): digest(p) for p in files},
                  analytical=D.B.PIPE_RULE, setup=56, calibration=len(STATES)*100, audit=len(audit)*200,
                  response_envelope="unassessed", table=vars(table), conditions=evidence, queries=queries)
    for name, count in dict(routed=sum(bool(d.reason) for d in decisions.values()),
                            table=len(PAIRS)*bool(table.reason), reference=len(PAIRS)).items():
        result[name+"_cost"] = dict(finite_fallback=count, finite_calls=count*2,
                                     continuous_fallback=len(PAIRS), continuous_calls=None)
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
