"""Steps 4 to 7 (Estimate, Route, Bound, Total) on the three throwaway examples, read from the declarations.

    python -I studies/rq1-throwaway/steps4to7/run.py            # the hand-typed contracts
    python -I studies/rq1-throwaway/steps4to7/run.py --forms    # the same contracts, built from REMIT files
    ... --selection derived-only                                # the v0.5 rule (reproduces results/ exactly)

Selection (step 6): v0.6 keeps the one-entry table as a candidate (see select_router). Its default rule, fill-in,
writes to results-v0.6/; --selection table-first or keep-cheaper write to results-v0.6-<rule>/. v0.5
(--selection derived-only) is the derived router alone and writes to results/.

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
# How step 6 picks the router. "derived-only" is the v0.5 rule: the derived router alone, each route at 95 %
# (29 bound cases). The other three are v0.6 (Dec 21, 2026): the one-entry table stays in as a candidate, both
# are bounded on the same bound cases with the 5 % miss chance split between them (and the router's half split
# again across its routes), and step 6 keeps the router that is never worse on the judged cases. "fill-in" is
# the default (his pick); see select_router for all three.
SELECTIONS = ("derived-only", "fill-in", "table-first", "keep-cheaper")
DEFAULT_SELECTION = "fill-in"
VERSION = {"derived-only": "v0.5", "fill-in": "v0.6", "table-first": "v0.6-table-first",
           "keep-cheaper": "v0.6-keep-cheaper"}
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


def supported_coverage(n, confidence=CONFIDENCE):
    """Coverage that the largest of n errors supports at that confidence: 1 - c^n = confidence."""
    return (1 - confidence) ** (1 / n) if n > 0 else 0.0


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


def derived_router(build, bound_cells, contract, coords, min_bound=MIN_BOUND):
    """Step 5. Returns {route_id: set(cells)} and a log. bound_cells: Counter-like {cell: n bound cases}.
    min_bound is the bound cases a route needs (29 under v0.5; more under v0.6, see derived_router_split)."""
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
        short = sorted((k for k in routes if nb(routes[k]) < min_bound), key=lambda k: (nb(routes[k]), k))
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


def passing_leaves(build, tol):
    err_by_cell = {}
    for r in build:
        err_by_cell.setdefault(r["cell"], []).append(r["err"])
    return sum(q90(e) <= tol for e in err_by_cell.values())


def derived_router_split(build, bound_cells, contract, coords, confidence=CONFIDENCE, candidates=2):
    """Step 5 under v0.6. The router's half of the miss chance is split across its routes, so the cases a route
    needs depend on how many routes there are, and merging (which those cases drive) changes how many there are.

    Start from k = the leaves that pass on build cases (no router can have more routes), merge with the count k
    routes need, and if fewer routes come out, try again with that smaller k. Stop when the count is steady or
    when the smaller k would give more routes than k. The routes returned are never more than the k their
    confidence was split over, so the union bound holds. Uses build errors and bound-case counts only, never
    bound errors, as v0.5's merge does. Returns routes, log, k, per-route confidence, cases needed."""
    k = max(1, passing_leaves(build, contract["tolerance"]))

    def at(k):
        conf = route_bound.split_confidence(confidence, candidates, k)
        need = route_bound.cases_needed(COVERAGE, conf)
        routes, log = derived_router(build, bound_cells, contract, coords, need)
        return routes, log, conf, need

    routes, log, conf, need = at(k)
    while 0 < len(routes) < k:
        k2 = len(routes)
        r2, l2, c2, n2 = at(k2)
        if len(r2) > k2:
            break
        k, routes, log, conf, need = k2, r2, l2, c2, n2
    return routes, log, k, conf, need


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

def bound_and_check(route_of, bound, kept, contract, confidence=CONFIDENCE):
    """route_of(rows) -> list of route id or None. Returns per-route results and the accepted set.
    confidence is each route's (95 % under v0.5; split under v0.6)."""
    tol, out = contract["tolerance"], {}
    rb, rk = route_of(bound), route_of(kept)
    ids = sorted({x for x in rb + rk if x is not None})
    for rid in ids:
        eb = [r["err"] for r, x in zip(bound, rb) if x == rid]
        ek = [r["err"] for r, x in zip(kept, rk) if x == rid]
        b = route_bound.bound(eb, COVERAGE, confidence)
        res = {"n_bound": len(eb), "n_kept": len(ek), "bound": b["bound"], "rank": b["rank"]}
        if confidence != CONFIDENCE:
            res["confidence"] = confidence
        if b["status"] != "bounded":
            res["status"] = "unbounded"
            res["supports"] = (f"{len(eb)} bound cases support {supported_coverage(len(eb), confidence):.0%} coverage "
                               f"at {100 * confidence:g}% confidence" if eb else "no bound cases")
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


def cost(route_of, accepted, rows):
    """Share of rows sent to the full calculation: those not on an accepted route."""
    if not rows:
        return None
    return 1 - sum(x in accepted for x in route_of(rows)) / len(rows)


TABLE = "table"


def select_router(build, bound, kept, contract, ex, coords, selection=DEFAULT_SELECTION, confidence=CONFIDENCE):
    """Steps 5 and 6 under v0.6: the one-entry table stays in as a candidate beside the derived router.

    Both are bounded on the same bound cases with the miss chance split between them: half for the table (one
    route, 36 bound cases at 90 % and 95 %), half for the derived router, shared again across its routes. So all
    the bounds of both hold together with at least the stated confidence, whichever is kept. The cost compared
    is after the whole of step 6 (bound, tolerance, kept-back check), counted on the bound cases (the judged
    cases). A tie keeps the table (a labeled default: the simpler router when cost is equal). Three rules:

    - fill-in (default, his pick Dec 21, 2026): each derived route is split at the table's range edge before any
      bound error is read, into a piece inside the table's range and a piece outside it. Inside the range, keep
      whichever of the table and the inside pieces sends fewer judged cases to the full calculation. Outside it,
      the table sends every case to the full calculation, so the outside pieces fill in where they are bounded.
    - table-first: if the table passes step 6, keep it; otherwise keep the derived router if it is cheaper.
    - keep-cheaper: keep whichever whole router sends fewer judged cases to the full calculation.

    Under all three the kept router never sends more judged cases to the full calculation than the table
    candidate does: under fill-in because the two regions are disjoint and each is no worse; under the others
    because the choice compares the two costs directly. Returns route_of, results, accepted, names, log and a
    selection record."""
    if selection not in ("fill-in", "table-first", "keep-cheaper"):
        raise ValueError(f"select_router takes a v0.6 selection, not {selection!r}")
    bc = {}
    for r in bound:
        bc[r["cell"]] = bc.get(r["cell"], 0) + 1
    t_route_of = one_entry_router(contract, ex)
    inside = lambda rows: [x is not None for x in t_route_of(rows)]   # noqa: E731  the table's range
    routes, log, k, conf_d, need_d = derived_router_split(build, bc, contract, coords, confidence)
    cell_route = {c: rid for rid, cells in routes.items() for c in cells}
    whole_of = lambda rows: [cell_route.get(r["cell"]) for r in rows]   # noqa: E731
    route_names = {rid: describe_route(cells, coords) for rid, cells in routes.items()}
    if selection == "fill-in":
        # pieces: a derived route cut at the table's range edge. Counted from bound-case positions only.
        def d_route_of(rows):
            return [None if w is None else f"{w}-{'in' if i else 'out'}" for w, i in zip(whole_of(rows), inside(rows))]
        pieces = {x for x in d_route_of(bound) if x is not None}
        k = max(1, len(pieces))
        conf_d = route_bound.split_confidence(confidence, 2, k)
        need_d = route_bound.cases_needed(COVERAGE, conf_d)
        d_names = {f"{rid}-{side}": f"{name}, {'inside' if side == 'in' else 'outside'} the table's range"
                   for rid, name in route_names.items() for side in ("in", "out")}
    else:
        d_route_of, d_names = whole_of, route_names
    d_res, d_acc = bound_and_check(d_route_of, bound, kept, contract, conf_d)
    conf_t = route_bound.split_confidence(confidence, 2, 1)
    need_t = route_bound.cases_needed(COVERAGE, conf_t)
    t_res, t_acc = bound_and_check(lambda rows: [None if x is None else TABLE for x in t_route_of(rows)],
                                   bound, kept, contract, conf_t)
    t_of = lambda rows: [None if x is None else TABLE for x in t_route_of(rows)]   # noqa: E731
    judged = {"derived": cost(d_route_of, d_acc, bound), "table": cost(t_of, t_acc, bound)}
    sel = {"rule": selection, "version": VERSION[selection], "judged_on": "bound cases",
           "derived": {"routes_split_over": k, "per_route_confidence": conf_d, "cases_needed": need_d,
                       "accepted": sorted(d_acc), "routes": d_res,
                       "unbounded_with_29_or_more": sum(1 for r in d_res.values()
                                                        if r["status"] == "unbounded" and r["n_bound"] >= MIN_BOUND)},
           "table": {"per_route_confidence": conf_t, "cases_needed": need_t, "accepted": sorted(t_acc),
                     "routes": t_res}}
    names = {TABLE: "the one-entry table: inside the training box on " + ", ".join(surrogate_inputs(contract, ex))}
    if selection == "fill-in":
        bin_ = [r for r, i in zip(bound, inside(bound)) if i]
        in_cost = {"derived": cost(d_route_of, d_acc, bin_), "table": cost(t_of, t_acc, bin_)}
        use_table_inside = not bin_ or not in_cost["derived"] < in_cost["table"]
        acc_in = {x for x in d_acc if x.endswith("-in")}
        acc_out = {x for x in d_acc if x.endswith("-out")}
        accepted = (t_acc if use_table_inside else acc_in) | acc_out

        def route_of(rows):
            return [(t if use_table_inside else d) if i else d
                    for t, d, i in zip(t_of(rows), d_route_of(rows), inside(rows))]

        results = {**{x: r for x, r in d_res.items() if not (use_table_inside and x.endswith("-in"))},
                   **(t_res if use_table_inside else {})}
        names.update(d_names)
        sel.update(chosen=("table" if use_table_inside else "derived") + " inside, derived outside",
                   inside_judged_cost=in_cost, outside_routes_accepted=len(acc_out))
    else:
        if selection == "table-first" and t_acc:
            chosen = "table"
        else:
            chosen = "derived" if judged["derived"] < judged["table"] else "table"
        route_of, results, accepted = (d_route_of, d_res, d_acc) if chosen == "derived" else (t_of, t_res, t_acc)
        names.update(d_names)
        sel["chosen"] = chosen
    judged["kept"] = cost(route_of, accepted, bound)
    sel["judged_cost"] = judged
    return route_of, results, accepted, names, log, sel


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


def run_method(name, contract, ex, parts, audit, coords, selection=DEFAULT_SELECTION):
    """One method on one cut. selection applies to the derived method only; the one-entry table and CART stay
    the v0.5 reference methods (one route or CART leaves at 95 %) under either selection."""
    if selection not in SELECTIONS:
        raise ValueError(f"selection must be one of {SELECTIONS}")
    tol = contract["tolerance"]
    build, bound, kept = parts["build"], parts["bound"], parts["kept_back"]
    log = []
    if name == "derived" and selection != "derived-only":
        route_of, results, accepted, names, log, sel = select_router(build, bound, kept, contract, ex, coords, selection)
        for rid in results:
            results[rid]["route"] = names.get(rid, f"route {rid}")
        t_of = lambda rows: [None if x is None else TABLE for x in one_entry_router(contract, ex)(rows)]  # noqa: E731
        t_acc = set(sel["table"]["accepted"])
        sel["table"]["kept_back_to_full_calculation"] = cost(t_of, t_acc, kept)
        sel["table"]["audit_to_full_calculation"] = cost(t_of, t_acc, audit)
        n_leaf_cfd = sum(1 for line in log if "to the full calculation" in line)
        return {"routes": results, "accepted": sorted(accepted), "log": log, "leaves_over_tolerance_at_step5": n_leaf_cfd,
                "selection": sel,
                "kept_back": evaluate(route_of, accepted, results, kept, tol),
                "audit": evaluate(route_of, accepted, results, audit, tol)}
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


def subsample(method_pool, seed, scale=1):
    """A random cut with DrivAerML split v1's counts times scale (scale 1 is the 145-case budget; the method
    pool holds scale 10). Scale 1 gives exactly the v0.5 and v0.6 draws."""
    rng = np.random.default_rng(seed)
    parts = {p: [] for p in ("build", "bound", "kept_back")}
    for stratum, counts in DRIVAERML.items():
        for part, k in counts.items():
            pool = [r for r in method_pool if r["stratum"] == stratum and r["part"] == part]
            idx = rng.choice(len(pool), size=k * scale, replace=False)
            parts[part] += [pool[i] for i in sorted(idx)]
    return parts


def run_contract(path_or_contract, results_dir=None, selection=DEFAULT_SELECTION):
    """Steps 4 to 7 for one contract. selection "derived-only" reproduces v0.5 exactly (same output, same keys);
    the v0.6 rules add a "selection" record to the derived method and a "never_worse" count to the spread."""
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
    if selection != "derived-only":
        out["selection"] = selection
    for budget, parts in (("plenty", plenty), ("drivaerml", subsample(method_pool, SUBSAMPLE_SEED))):
        out["budgets"][budget] = {m: run_method(m, contract, ex, parts, audit, coords, selection)
                                  for m in ("derived", "one_entry", "cart")}
    # spread over many 145-case draws
    spread = {m: {"any_route_accepted": 0, "to_full_calculation": [], "audit_over_tol_accepted_share": [],
                  "accepted_route_audit_coverage_under_90": 0, "accepted_routes": 0} for m in ("derived", "one_entry", "cart")}
    worse = {"draws": 0, "chose_table": 0, "judged_worse_than_table_candidate": 0,
             "kept_back_worse_than_table_candidate": 0, "audit_worse_than_table_candidate": 0,
             "audit_worse_than_one_entry_at_95": 0, "audit_better_than_one_entry_at_95": 0}
    for s in range(SUBSAMPLE_SEED + 1, SUBSAMPLE_SEED + 1 + RESAMPLES):
        parts = subsample(method_pool, s)
        runs = {}
        for m in spread:
            r = runs[m] = run_method(m, contract, ex, parts, audit, coords, selection)
            a = r["audit"]
            spread[m]["any_route_accepted"] += bool(r["accepted"])
            spread[m]["to_full_calculation"].append(a["to_full_calculation"])
            spread[m]["audit_over_tol_accepted_share"].append(a["accepted_over_tolerance"] / a["n"])
            spread[m]["accepted_routes"] += len(r["accepted"])
            spread[m]["accepted_route_audit_coverage_under_90"] += sum(
                v["coverage"] < COVERAGE for v in a["coverage_by_route"].values())
        if selection != "derived-only":
            sel, d, o = runs["derived"]["selection"], runs["derived"], runs["one_entry"]
            worse["draws"] += 1
            worse["chose_table"] += sel["chosen"].startswith("table")
            worse["judged_worse_than_table_candidate"] += sel["judged_cost"]["kept"] > sel["judged_cost"]["table"]
            worse["kept_back_worse_than_table_candidate"] += (d["kept_back"]["to_full_calculation"]
                                                              > sel["table"]["kept_back_to_full_calculation"])
            worse["audit_worse_than_table_candidate"] += (d["audit"]["to_full_calculation"]
                                                          > sel["table"]["audit_to_full_calculation"])
            worse["audit_worse_than_one_entry_at_95"] += (d["audit"]["to_full_calculation"]
                                                          > o["audit"]["to_full_calculation"])
            worse["audit_better_than_one_entry_at_95"] += (d["audit"]["to_full_calculation"]
                                                           < o["audit"]["to_full_calculation"])
    if selection != "derived-only":
        out["never_worse"] = worse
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
    # v0.6 fill-in is the default and writes to results-v0.6/ (or results-from-forms-v0.6/). The committed
    # results/ and results-from-forms/ are v0.5: --selection derived-only reproduces them exactly.
    selection = DEFAULT_SELECTION
    if "--selection" in args:
        i = args.index("--selection")
        selection = args[i + 1]
        args = args[:i] + args[i + 2:]
        if selection not in SELECTIONS:
            sys.exit(f"--selection must be one of {SELECTIONS}")
    suffix = "" if selection == "derived-only" else "-" + VERSION[selection]
    names = [a for a in args if a != "--forms"]
    if from_forms:
        items = [(c["contract"], c) for c in contracts_from_forms(names)]
        results_dir = HERE / ("results-from-forms" + suffix)
    else:
        paths = sorted((HERE / "contracts").glob("*.json"))
        items = [(p.stem, p) for p in paths if not names or p.stem in names]
        results_dir = HERE / ("results" + suffix)
    results_dir.mkdir(exist_ok=True)
    outs = []
    for name, item in items:
        ex = item["example"] if isinstance(item, dict) else json.loads(item.read_text())["example"]
        if not (HERE / "cases" / f"{ex}.csv").exists():
            print(f"skip {name}: no cases/{ex}.csv")
            continue
        print("running", name, flush=True)
        outs.append(run_contract(item, results_dir, selection))
    if not names:
        (results_dir / "results.md").write_text(markdown(outs))
    else:
        print(markdown(outs))
