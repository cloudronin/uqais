"""Does the step 6 bound hold? A clean check for the two examples whose truth is free.

    python -I studies/rq1-throwaway/steps4to7/check_coverage.py

run.py's 500 DrivAerML-size draws are subsets of one 1,450-case pool, so they share cases and are not a
clean test of the 95% confidence. Here every draw is fresh from the population (draw.py's samplers, seeds
below), the derived router runs at DrivAerML's budget, and each accepted route's coverage is measured on a
fresh 20,000-case audit pool. The 95% confidence is a promise about the draw, made before anyone sees whether
the route is accepted: at most 5% of draws should produce a route whose bound covers under 90%. The share among
accepted routes only can be higher, because a route is accepted only when its bound came out under the
tolerance. Both are printed. Writes results/coverage-check.json.
"""
import json
import math
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import draw  # noqa: E402
import run  # noqa: E402

HERE = Path(__file__).resolve().parent
DRAWS, AUDIT_N, SEED = 1000, 20000, 20261224


def fresh(example, rng, counts):
    sampler, truth_fn, surrogate, _ = draw.EXAMPLES[example]
    rows = []
    for stratum, parts in counts.items():
        for part, k in parts.items():
            for _ in range(k):
                rows.append({**truth_fn(sampler(rng, stratum)), "stratum": stratum, "part": part})
    pred = SURR[example]([r for r in rows])
    for r, p in zip(rows, pred):
        r["pred"] = float(p)
    return rows


SURR = {}
out = {}
for name in ("sphere-fluid-known", "pipe-wall-known"):
    contract = json.loads((HERE / "contracts" / f"{name}.json").read_text())
    ex = contract["example"]
    SURR[ex] = draw.EXAMPLES[ex][2]()
    coords, _ = run.readable(contract)
    rng = np.random.default_rng(SEED)
    n_in = round(AUDIT_N * 48 / 145)
    audit = fresh(ex, rng, {"in_range": {"audit": n_in}, "out_of_range": {"audit": AUDIT_N - n_in}})
    prep = lambda rows: [dict(r, err=run.error(r, contract["error"]), cell=run.cell_of(r, coords, contract)) for r in rows]  # noqa: E731
    audit = prep(audit)
    under, routes, draws_with_route, covs, tol_under = 0, 0, 0, [], 0
    for _ in range(DRAWS):
        rows = prep(fresh(ex, rng, run.DRIVAERML))
        parts = {p: [r for r in rows if r["part"] == p] for p in ("build", "bound", "kept_back")}
        res = run.run_method("derived", contract, ex, parts, audit, coords)
        draws_with_route += bool(res["accepted"])
        for v in res["audit"]["coverage_by_route"].values():
            routes += 1
            covs.append(v["coverage"])
            under += v["coverage"] < run.COVERAGE
            tol_under += v["share_under_tolerance"] < run.COVERAGE
    out[name] = {"draws": DRAWS, "seed": SEED, "audit_cases": AUDIT_N, "draws_with_route_accepted": draws_with_route,
                 "accepted_routes": routes, "routes_covering_under_90": under,
                 "share_of_accepted_routes_under_90": under / routes if routes else None,
                 "share_of_draws_with_an_accepted_route_under_90": under / DRAWS,
                 "accepted_routes_with_under_90_percent_of_cases_inside_tolerance": tol_under,
                 "median_route_coverage": float(np.median(covs)) if covs else None}
    print(name, out[name], flush=True)
(HERE / "results" / "coverage-check.json").write_text(json.dumps(out, indent=1) + "\n")
