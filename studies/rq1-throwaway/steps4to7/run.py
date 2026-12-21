"""Steps 4 to 7 (Estimate, Route, Bound, Total) on the three throwaway examples, read from the declarations.

    python -I studies/rq1-throwaway/steps4to7/run.py            # the hand-typed contracts
    python -I studies/rq1-throwaway/steps4to7/run.py --forms    # the same contracts, built from REMIT files

Reads contracts/*.json (what steps 1 to 3 declared, transcribed) and cases/<example>.csv (draw.py). Writes
results/<contract>.json and results/results.md. Deterministic: every random choice has a recorded seed.
With --forms it builds each contract from a Surrogate REMIT in forms/ (UofA's form for steps 1 to 3, checked
by uofa_cli.remit) with no hand step, and writes results-from-forms/ instead.

Two budgets per contract:
- plenty: the full method pool, 1,450 cases (500 build, 600 bound, 350 kept back).
- drivaerml: 145 cases cut exactly like DrivAerML split v1 (in range 17/20/11, out of range 33/40/24),
  drawn at random from the method pool. One fixed draw is reported route by route; 500 more draws give the spread.

Every accepted route is also checked on a fresh audit pool the method never sees, to measure the coverage it
actually reaches.

The steps, as coded here (defaults that are not in the declarations are labeled in DEFAULTS):

4 Estimate: per-case error of the surrogate against the truth, as the contract's error kind (rel or abs).
5 Route: the router may split only where the declaration lets it:
  - a variable varied in training and known at use: cuts at its declared regime edges and validity edges;
  - a group (e.g. Re = U D / nu): the same, only if every variable it needs is known at use;
  - a variable not varied in training but known at use, with a held value: a guard (at the held value or not);
  - anything not known at use: nothing (only the bound and the fall back to the full calculation cover it).
  The cuts make cells. A cell is a leaf. On build cases, a leaf passes if its 90th-percentile error is under the
  tolerance. A leaf over the tolerance goes to the full calculation. A leaf under it but with fewer than 29
  bound cases merges with the neighbouring leaf (one cut step away) that keeps the merged build error lowest,
  as long as the merge still passes; this repeats until no merge is possible. Cells with no build case go
  to the full calculation.
6 Bound: per route, the Wilks 90 % coverage, 95 % confidence bound from its bound cases (uqais.route_bound).
  Under 29 bound cases: unbounded, to the full calculation, and the coverage its cases do support at 95 %
  confidence is printed. A bound over the tolerance: to the full calculation. Then the route is checked on its
  kept-back cases: it fails if a one-sided binomial test rejects 90 % coverage at the 5 % level.
7 Total: route bound plus the solver's numerical error, if declared. Cost: the share of kept-back (and audit)
  cases on the full calculation.

Two reference methods on the same cases: the one-entry table (one route = inside the training box on the
surrogate's own inputs) and plain CART on the surrogate's inputs (tree on per-case error, no declaration).
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import binom
from sklearn.tree import DecisionTreeRegressor

from uqais import route_bound
from uofa_cli.expr import evaluate as evaluate_formula   # the REMIT formula grammar; Python eval is never called

HERE = Path(__file__).resolve().parent
COVERAGE, CONFIDENCE, MIN_BOUND = 0.90, 0.95, 29
SUBSAMPLE_SEED, RESAMPLES = 1, 500
DRIVAERML = {"in_range": {"build": 17, "bound": 20, "kept_back": 11},
             "out_of_range": {"build": 33, "bound": 40, "kept_back": 24}}
SURROGATE_INPUTS = {"sphere": ["D", "U"], "airfoil": ["alpha", "Re"], "pipe": ["Re", "Pr"]}
LOG_INPUTS = {"D", "U", "Re", "Pr"}
DEFAULTS = {
    "leaf error statistic": "90th percentile of the leaf's build-case errors (numpy 'higher' quantile)",
    "leaf over the tolerance": "goes to the full calculation; it does not merge (README allows merge or CFD)",
    "merge": "only leaves under the tolerance but short of 29 bound cases merge, with the neighbour one cut step away",
    "kept-back check": "one-sided binomial test of 90% coverage at the 5% level",
    "group readable": "a group is readable when every variable it needs is known at use",
    "CART baseline": "sklearn DecisionTreeRegressor on the surrogate's inputs (log10 for positive scales), "
                     "max_leaf_nodes 8, min_samples_leaf max(3, build/20), random_state 0",
}


# ---------------------------------------------------------------- data

def load_cases(example):
    rows = list(csv.DictReader((HERE / "cases" / f"{example}.csv").open()))
    for r in rows:
        for k, v in list(r.items()):
            try:
                r[k] = float(v)
            except ValueError:
                pass
    return rows


def error(r, kind):
    e = abs(r["pred"] - r["truth"])
    return e / abs(r["truth"]) if kind == "rel" else e


def q90(errs):
    return float(np.quantile(errs, 0.9, method="higher"))


def supported_coverage(n):
    """Coverage that the largest of n errors supports at 95 % confidence: 1 - c^n = 0.95."""
    return (1 - CONFIDENCE) ** (1 / n) if n > 0 else 0.0


# ---------------------------------------------------------------- step 5: what the declaration lets the router read

def readable(contract):
    """[(name, kind, how, cuts)] the router may split on, and [(name, why)] it may not."""
    coords, refused = [], []
    known = {v["name"]: v for v in contract["variables"]}
    reg, val = contract.get("regimes", {}), contract.get("validity", {})
    for v in contract["variables"]:
        n = v["name"]
        if v["column"] is None:
            refused.append((n, "no case column: nothing to read (only the bound and the fallback cover it)"))
        elif v["varied_in_training"] and v["known_at_use"]:
            coords.append((n, "input", v["column"], sorted(set(reg.get(n, []) + val.get(n, [])))))
        elif v["known_at_use"] and v.get("held_value") is not None:
            if n == "Mach":
                refused.append((n, "held and known, but every case is at the held value"))
            else:
                coords.append((n, "guard", v["column"], v["held_value"]))
        elif not v["known_at_use"]:
            refused.append((n, "not known at use: no route can split on it"))
        else:
            refused.append((n, "known at use but no held value declared, so no guard can compare"))
    for g in contract.get("groups", []):
        missing = [x for x in g["needs"] if not known.get(x, {}).get("known_at_use")]
        no_column = [x for x in g["needs"] if x not in missing and not known.get(x, {}).get("column")]
        if missing:
            refused.append((g["name"], f"group needs {', '.join(missing)}, not known at use"))
        elif no_column:
            refused.append((g["name"], f"group needs {', '.join(no_column)}, which the data does not carry"))
        else:
            coords.append((g["name"], "group", g["expr"], sorted(set(reg.get(g["name"], []) + val.get(g["name"], [])))))
    return coords, refused


def coord_value(r, kind, how, contract):
    if kind == "input":
        return r[how]
    if kind == "group":   # the contract's own formula, e.g. "U * D / nu", over each variable's data column
        values = {v["name"]: r[v["column"]] for v in contract["variables"] if v.get("column") in r}
        return evaluate_formula(how, values)
    raise ValueError(kind)


def at_held(v, held, match):
    """Whether a case value counts as at the held condition, by the declared match rule."""
    if match["kind"] == "exact" or isinstance(held, str):
        return v == held
    if match["kind"] == "relative":
        return abs(v / held - 1) <= match["within"]
    return abs(v - held) <= match["within"]


def cell_of(r, coords, contract):
    out = []
    rules = {v["name"]: v.get("held_match") for v in contract["variables"]}
    for name, kind, how, cuts in coords:
        if kind == "guard":
            # a form declares the match rule per variable; a hand contract has one relative rule for all
            match = rules.get(name) or {"kind": "relative", "within": contract.get("held_match_rel", 0.1)}
            out.append(0 if at_held(r[how], cuts, match) else 1)
        else:
            out.append(int(np.searchsorted(cuts, coord_value(r, kind, how, contract), side="right")))
    return tuple(out)


def describe_cell(cell, coords):
    parts = []
    for i, (name, kind, how, cuts) in zip(cell, coords):
        if kind == "guard":
            parts.append(f"{name} {'at' if i == 0 else 'not at'} held")
        else:
            lo = f"{cuts[i - 1]:g}" if i > 0 else "-inf"
            hi = f"{cuts[i]:g}" if i < len(cuts) else "inf"
            parts.append(f"{name} [{lo}, {hi})")
    return ", ".join(parts)


def describe_route(cells, coords):
    """Exact: a box per coordinate when the cells form one box, otherwise the boxes joined with 'or'."""
    cells = sorted(cells)
    per = [sorted({c[k] for c in cells}) for k in range(len(coords))]
    if math.prod(len(p) for p in per) != len(cells):
        # split on the first coordinate that varies, until each piece is a box
        k = next(i for i, p in enumerate(per) if len(p) > 1)
        pieces = {}
        for c in cells:
            pieces.setdefault(c[k], []).append(c)
        merged = []   # join neighbouring pieces whose other coordinates are identical
        for v in sorted(pieces):
            rest = sorted(c[:k] + c[k + 1:] for c in pieces[v])
            if merged and merged[-1][1] == rest:
                merged[-1][0].extend(pieces[v])
            else:
                merged.append((list(pieces[v]), rest))
        if len(merged) > 1:
            return "; or ".join(describe_route(m[0], coords) for m in merged)
    return _box(cells, coords)


def _box(cells, coords):
    parts = []
    for k, (name, kind, how, cuts) in enumerate(coords):
        bins = sorted({c[k] for c in cells})
        if kind == "guard":
            parts.append(f"{name} " + ("at held" if bins == [0] else "not at held" if bins == [1] else "any"))
            continue
        edges = [-math.inf] + list(cuts) + [math.inf]
        runs, start = [], bins[0]
        for a, b in zip(bins, bins[1:] + [None]):
            if b != a + 1:
                runs.append((edges[start], edges[a + 1]))
                start = b
        if runs == [(-math.inf, math.inf)]:
            continue
        parts.append(f"{name} " + " or ".join(f"{lo:g} to {hi:g}" for lo, hi in runs))
    return ", ".join(parts) or "everything"


def adjacent(a, b):
    d = [abs(x - y) for x, y in zip(a, b)]
    return sum(d) == 1


def derived_router(build, bound_cells, contract, coords):
    """Step 5. Returns {route_id: set(cells)} and a log. bound_cells: Counter-like {cell: n bound cases}."""
    err_by_cell = {}
    for r in build:
        err_by_cell.setdefault(r["cell"], []).append(r["err"])
    tol, log = contract["tolerance"], []
    routes = {}
    for c, e in sorted(err_by_cell.items()):
        if q90(e) <= tol:
            routes[c] = {c}
        else:
            log.append(f"leaf {describe_cell(c, coords)}: build q90 {q90(e):.3g} over {tol:g}, to the full calculation")

    def nb(cells):
        return sum(bound_cells.get(c, 0) for c in cells)

    def berr(cells):
        return [e for c in cells for e in err_by_cell.get(c, [])]

    changed = True
    while changed:
        changed = False
        short = sorted((k for k in routes if nb(routes[k]) < MIN_BOUND), key=lambda k: (nb(routes[k]), k))
        for k in short:
            best = None
            for j in routes:
                if j == k or not any(adjacent(a, b) for a in routes[k] for b in routes[j]):
                    continue
                merged = routes[k] | routes[j]
                m = q90(berr(merged))
                if m <= tol and (best is None or m < best[0]):
                    best = (m, j)
            if best:
                routes[best[1]] |= routes.pop(k)
                log.append(f"merged a leaf with {nb(routes[best[1]]) } bound cases after merge (build q90 {best[0]:.3g})")
                changed = True
                break
    return {i: cells for i, cells in enumerate(sorted(routes.values(), key=lambda s: sorted(s)))}, log


# ---------------------------------------------------------------- reference methods

def surrogate_inputs(contract, ex):
    """A form states the surrogate's inputs; a hand contract leaves them to this file's table."""
    return contract.get("surrogate_inputs") or SURROGATE_INPUTS[ex]


def x_visible(rows, inputs):
    return np.array([[math.log10(r[c]) if c in LOG_INPUTS else r[c] for c in inputs] for r in rows])


def cart_router(build, inputs, tol):
    tree = DecisionTreeRegressor(max_leaf_nodes=8, min_samples_leaf=max(3, len(build) // 20), random_state=0)
    tree.fit(x_visible(build, inputs), [r["err"] for r in build])
    leaves = tree.apply(x_visible(build, inputs))
    ok = set()
    for leaf in set(leaves):
        e = [r["err"] for r, l in zip(build, leaves) if l == leaf]
        if q90(e) <= tol:
            ok.add(int(leaf))
    return lambda rows: [int(l) if int(l) in ok else None for l in tree.apply(x_visible(rows, inputs))]


def one_entry_router(contract, ex):
    name_of = {v["column"]: v["name"] for v in contract["variables"] if v.get("column")}
    box = {c: contract["validity"][name_of.get(c, c)] for c in surrogate_inputs(contract, ex)}
    return lambda rows: [0 if all(box[c][0] <= r[c] <= box[c][1] for c in box) else None for r in rows]


# ---------------------------------------------------------------- steps 6 and 7

def bound_and_check(route_of, bound, kept, contract):
    """route_of(rows) -> list of route id or None. Returns per-route results and the accepted set."""
    tol, out = contract["tolerance"], {}
    rb, rk = route_of(bound), route_of(kept)
    ids = sorted({x for x in rb + rk if x is not None})
    for rid in ids:
        eb = [r["err"] for r, x in zip(bound, rb) if x == rid]
        ek = [r["err"] for r, x in zip(kept, rk) if x == rid]
        b = route_bound.bound(eb, COVERAGE, CONFIDENCE)
        res = {"n_bound": len(eb), "n_kept": len(ek), "bound": b["bound"], "rank": b["rank"]}
        if b["status"] != "bounded":
            res["status"] = "unbounded"
            res["supports"] = (f"{len(eb)} bound cases support {supported_coverage(len(eb)):.0%} coverage at 95% "
                               f"confidence" if eb else "no bound cases")
        elif b["bound"] > tol:
            res["status"] = "bound over tolerance"
        else:
            k = sum(e <= b["bound"] for e in ek)
            res["kept_coverage"] = k / len(ek) if ek else None
            p = binom.cdf(k, len(ek), COVERAGE) if ek else 1.0
            res["kept_p"] = float(p)
            res["status"] = "accepted" if p >= 0.05 else "failed kept-back check"
            if not ek:
                res["status"] = "accepted (no kept-back case to check it)"
        sn = contract.get("solver_numerical_error")
        if res["status"].startswith("accepted"):
            res["total"] = b["bound"] + sn if sn is not None else None
        out[rid] = res
    accepted = {rid for rid, r in out.items() if r["status"].startswith("accepted")}
    return out, accepted


def evaluate(route_of, accepted, results, rows, tol):
    """Cost, misses and coverage on a set of cases (kept-back or audit)."""
    ro = route_of(rows)
    on = [(r, x) for r, x in zip(rows, ro) if x in accepted]
    cov = {}
    for rid in accepted:
        e = [r["err"] for r, x in on if x == rid]
        if e:
            cov[rid] = {"n": len(e), "coverage": sum(v <= results[rid]["bound"] for v in e) / len(e),
                        "share_under_tolerance": sum(v <= tol for v in e) / len(e)}
    return {"n": len(rows), "to_full_calculation": 1 - len(on) / len(rows),
            "accepted_over_tolerance": sum(r["err"] > tol for r, _ in on),
            "oracle_share_under_tolerance": sum(r["err"] <= tol for r in rows) / len(rows),
            "coverage_by_route": cov}


def run_method(name, contract, ex, parts, audit, coords):
    tol = contract["tolerance"]
    build, bound, kept = parts["build"], parts["bound"], parts["kept_back"]
    log = []
    if name == "derived":
        bc = {}
        for r in bound:
            bc[r["cell"]] = bc.get(r["cell"], 0) + 1
        routes, log = derived_router(build, bc, contract, coords)
        cell_route = {c: rid for rid, cells in routes.items() for c in cells}
        route_of = lambda rows: [cell_route.get(r["cell"]) for r in rows]   # noqa: E731
        names = {rid: describe_route(cells, coords) for rid, cells in routes.items()}
        cells_json = {rid: [describe_cell(c, coords) for c in sorted(cells)] for rid, cells in routes.items()}
    else:
        cells_json = {}
    if name == "one_entry":
        route_of = one_entry_router(contract, ex)
        names = {0: "inside the training box on " + ", ".join(SURROGATE_INPUTS[ex])}
    elif name == "cart":
        route_of = cart_router(build, surrogate_inputs(contract, ex), tol)
        names = {}
    results, accepted = bound_and_check(route_of, bound, kept, contract)
    for rid in results:
        results[rid]["route"] = names.get(rid, f"CART leaf {rid}")
        if rid in cells_json:
            results[rid]["cells"] = cells_json[rid]
    n_leaf_cfd = sum(1 for line in log if "to the full calculation" in line)
    return {"routes": results, "accepted": sorted(accepted), "log": log, "leaves_over_tolerance_at_step5": n_leaf_cfd,
            "kept_back": evaluate(route_of, accepted, results, kept, tol),
            "audit": evaluate(route_of, accepted, results, audit, tol)}


def subsample(method_pool, seed):
    rng = np.random.default_rng(seed)
    parts = {p: [] for p in ("build", "bound", "kept_back")}
    for stratum, counts in DRIVAERML.items():
        for part, k in counts.items():
            pool = [r for r in method_pool if r["stratum"] == stratum and r["part"] == part]
            idx = rng.choice(len(pool), size=k, replace=False)
            parts[part] += [pool[i] for i in sorted(idx)]
    return parts


def run_contract(path_or_contract, results_dir=None):
    contract = (path_or_contract if isinstance(path_or_contract, dict)
                else json.loads(path_or_contract.read_text()))
    results_dir = results_dir or HERE / "results"
    ex = contract["example"]
    coords, refused = readable(contract)
    rows = load_cases(ex)
    for r in rows:
        r["err"] = error(r, contract["error"])            # step 4
        r["cell"] = cell_of(r, coords, contract)
    method_pool = [r for r in rows if r["pool"] == "method"]
    audit = [r for r in rows if r["pool"] == "audit"]
    plenty = {p: [r for r in method_pool if r["part"] == p] for p in ("build", "bound", "kept_back")}
    out = {"contract": contract["contract"], "example": ex, "tolerance": contract["tolerance"],
           "error": contract["error"], "router_reads": [(n, k, str(h), c) for n, k, h, c in coords],
           "router_may_not_read": refused, "defaults": DEFAULTS,
           "case_counts": {"plenty": {p: len(v) for p, v in plenty.items()}, "audit": len(audit)},
           "budgets": {}}
    for budget, parts in (("plenty", plenty), ("drivaerml", subsample(method_pool, SUBSAMPLE_SEED))):
        out["budgets"][budget] = {m: run_method(m, contract, ex, parts, audit, coords)
                                  for m in ("derived", "one_entry", "cart")}
    # spread over many 145-case draws
    spread = {m: {"any_route_accepted": 0, "to_full_calculation": [], "audit_over_tol_accepted_share": [],
                  "accepted_route_audit_coverage_under_90": 0, "accepted_routes": 0} for m in ("derived", "one_entry", "cart")}
    for s in range(SUBSAMPLE_SEED + 1, SUBSAMPLE_SEED + 1 + RESAMPLES):
        parts = subsample(method_pool, s)
        for m in spread:
            r = run_method(m, contract, ex, parts, audit, coords)
            a = r["audit"]
            spread[m]["any_route_accepted"] += bool(r["accepted"])
            spread[m]["to_full_calculation"].append(a["to_full_calculation"])
            spread[m]["audit_over_tol_accepted_share"].append(a["accepted_over_tolerance"] / a["n"])
            spread[m]["accepted_routes"] += len(r["accepted"])
            spread[m]["accepted_route_audit_coverage_under_90"] += sum(
                v["coverage"] < COVERAGE for v in a["coverage_by_route"].values())
    for m, v in spread.items():
        out.setdefault("drivaerml_spread", {})[m] = {
            "draws": RESAMPLES, "seeds": [SUBSAMPLE_SEED + 1, SUBSAMPLE_SEED + RESAMPLES],
            "draws_with_any_route_accepted": v["any_route_accepted"],
            "median_audit_to_full_calculation": float(np.median(v["to_full_calculation"])),
            "mean_audit_accepted_over_tolerance_share": float(np.mean(v["audit_over_tol_accepted_share"])),
            "accepted_routes": v["accepted_routes"],
            "accepted_routes_with_audit_coverage_under_90": v["accepted_route_audit_coverage_under_90"]}
    (results_dir / f"{contract['contract']}.json").write_text(
        json.dumps(out, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o)) + "\n")
    return out


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def markdown(all_out):
    L = ["# Steps 4 to 7: results", "",
         "Written by `run.py`. Coverage target 90% at 95% confidence, 29 bound cases a route. "
         "\"Full calc\" is the share of cases sent to the full calculation (the cost). \"Over tol, accepted\" counts "
         "cases the surrogate kept whose true error is over the tolerance. The audit pool is fresh cases the method "
         "never saw.", ""]
    for o in all_out:
        L += [f"## {o['contract']} (tolerance {o['tolerance']:g}, {o['error']} error)", ""]
        L += ["Router may read: " + "; ".join(f"{n} ({k}{', cuts ' + ', '.join(f'{x:g}' for x in c) if k != 'guard' else ', held ' + str(c)})"
                                               for n, k, h, c in o["router_reads"]) + "."]
        L += ["Router may not read: " + "; ".join(f"{n}: {w}" for n, w in o["router_may_not_read"]) + ".", ""]
        for budget in ("plenty", "drivaerml"):
            L += [f"### Budget: {budget}", ""]
            d = o["budgets"][budget]["derived"]
            L += ["| Route | Bound cases | Bound | Status | Kept-back coverage | Step 7 total |", "|---|---|---|---|---|---|"]
            for rid, r in sorted(d["routes"].items(), key=lambda kv: -kv[1]["n_bound"]):
                st = r["status"] + (f" ({r['supports']})" if "supports" in r else "")
                b = "" if r["bound"] is None else f"{r['bound']:.3g}"
                name = r["route"]
                tot = "" if not r["status"].startswith("accepted") else (
                    f"{r['total']:.3g}" if r.get("total") is not None else f"{b} + solver error (not declared)")
                L += [f"| {name} | {r['n_bound']} | {b} | {st} | {pct(r.get('kept_coverage'))} | {tot} |"]
            L += ["", f"Step 5 sent {d['leaves_over_tolerance_at_step5']} leaves straight to the full calculation (build error over tolerance); "
                  "routes with no bound or kept-back case are not listed.", "",
                  "| Method | Accepted routes | Kept-back: full calc | Kept-back: over tol, accepted | Audit: full calc | Audit: over tol, accepted | Audit coverage by accepted route |",
                  "|---|---|---|---|---|---|---|"]
            for m in ("derived", "one_entry", "cart"):
                r = o["budgets"][budget][m]
                cov = ", ".join(pct(v["coverage"]) for v in r["audit"]["coverage_by_route"].values()) or "none"
                L += [f"| {m} | {len(r['accepted'])} | {pct(r['kept_back']['to_full_calculation'])} | "
                      f"{r['kept_back']['accepted_over_tolerance']} of {r['kept_back']['n']} | {pct(r['audit']['to_full_calculation'])} | "
                      f"{r['audit']['accepted_over_tolerance']} of {r['audit']['n']} | {cov} |"]
            L += [f"", f"Oracle (accept every audit case under tolerance, nothing else): "
                  f"{pct(1 - o['budgets'][budget]['derived']['audit']['oracle_share_under_tolerance'])} to full calc.", ""]
        L += ["### Spread over 500 DrivAerML-size draws", "",
              "| Method | Draws with a route accepted | Median audit full calc | Mean audit share over tol and accepted | Accepted routes with audit coverage under 90% |",
              "|---|---|---|---|---|"]
        for m, v in o["drivaerml_spread"].items():
            L += [f"| {m} | {v['draws_with_any_route_accepted']} of {v['draws']} | {pct(v['median_audit_to_full_calculation'])} | "
                  f"{100 * v['mean_audit_accepted_over_tolerance_share']:.1f}% | {v['accepted_routes_with_audit_coverage_under_90']} of {v['accepted_routes']} |"]
        L += [""]
    return "\n".join(L) + "\n"


# The contracts built from Surrogate REMIT files (forms/*.remit.json) with no hand step: (form, owner statement
# overrides). The overrides run the other reading of an at-use statement, as the hand contracts did.
FORM_CONTRACTS = {
    "sphere-fluid-known": ("sphere", {}),
    "sphere-fluid-unknown": ("sphere", {"S1": False}),
    "airfoil": ("airfoil", {}),
    "pipe-wall-known": ("pipe", {}),
    "pipe-wall-unknown": ("pipe", {"P1": False}),
}


def contracts_from_forms(names=()):
    """Every contract in FORM_CONTRACTS, built by uqais.remit from the checked REMIT files."""
    from uqais import remit
    out = []
    for name, (form_name, statements) in sorted(FORM_CONTRACTS.items()):
        if names and name not in names:
            continue
        form = remit.load_form(HERE / "forms" / f"{form_name}.remit.json")
        out.append(remit.to_contract(
            form, example=form_name, contract=name, statements=statements,
            about=f"Built from forms/{form_name}.remit.json by uqais.remit.to_contract"
                  + (f", owner statements overridden: {statements}" if statements else "") + ".",
            source={"remit": f"studies/rq1-throwaway/steps4to7/forms/{form_name}.remit.json"}))
    return out


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    from_forms = "--forms" in args
    names = [a for a in args if a != "--forms"]
    if from_forms:
        items = [(c["contract"], c) for c in contracts_from_forms(names)]
        results_dir = HERE / "results-from-forms"
    else:
        paths = sorted((HERE / "contracts").glob("*.json"))
        items = [(p.stem, p) for p in paths if not names or p.stem in names]
        results_dir = HERE / "results"
    results_dir.mkdir(exist_ok=True)
    outs = []
    for name, item in items:
        ex = item["example"] if isinstance(item, dict) else json.loads(item.read_text())["example"]
        if not (HERE / "cases" / f"{ex}.csv").exists():
            print(f"skip {name}: no cases/{ex}.csv")
            continue
        print("running", name, flush=True)
        outs.append(run_contract(item, results_dir))
    if not names:
        (results_dir / "results.md").write_text(markdown(outs))
    else:
        print(markdown(outs))
