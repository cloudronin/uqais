"""Steps 4 to 7 on DrivAerML, read from each blind run's REMIT (raw and hand-fixed), and the v0.5 verdict parts.

    python -I studies/drivaerml/remit-v05/steps4to7.py ROUND_RESULTS [--report FILE]
    python -I studies/drivaerml/remit-v05/steps4to7.py --reference-only            # the dry run's reference REMIT
    options: --cases CSV (default cases/drivaerml.csv)  --reference REMIT (default reference.remit.json)
             --resplits N (default 500)  --selection fill-in|table-first|keep-cheaper|derived-only

--selection picks step 6's rule (studies/rq1-throwaway/steps4to7/run.py select_router). The v0.6 rules keep the
one-entry table as a candidate; fill-in is the default and writes steps4to7-v0.6/ (steps4to7-reference-v0.6/),
the others steps4to7-v0.6-<rule>/. derived-only is v0.5 and writes steps4to7/ (steps4to7-reference/),
reproducing the committed numbers.

The same steps 4 to 7 as the worked examples (studies/rq1-throwaway/steps4to7/run.py: its router, bound and
check are imported, not copied). What differs is the cases. DrivAerML has no free cases: the 145 held-out cars
are the whole budget, cut by the shared split (studies/splits/drivaerml.json) into build 50, bound 60 and kept
back 35, in range 17/20/11 and out of range 33/40/24. So:

- the router is drawn on build and bounded on bound, exactly as split v1 says;
- each accepted route is checked on its kept-back cars (one-sided binomial test of 90% coverage);
- the cost is the share of all 145 held-out cars the router sends to the full CFD. The router reads only
  inputs, so this is a count over the declared use population (48 in range, 97 out of range), not a score;
- over-tolerance cars kept by an accepted route are counted on kept-back cars only;
- the spread re-cuts the same 145 cars N times inside each stratum with the same counts (seeds 1 to N). They
  are the same cars, not fresh ones, so the spread shows how much the one cut matters, not a new sample.

These are labeled defaults (mine, Dec 21, 2026), the owner's to change. DrivAerML is a dev source: all 145
errors were read in the Dec 11 guard study, so nothing here is reported as evidence (studies/splits/README.md).

For each run, raw (ROUND_RESULTS/remit/<run>.remit.json, as the harness wrote it) and fixed (ROUND_RESULTS/
fixes/<run>.remit.json, after fix_remit.py apply), and for the reference REMIT: the REMIT check, the contract
(uqais.remit.to_contract), steps 4 to 7 for the derived router, the one-entry table and plain CART at the owner's
tolerance, and a tolerance sweep (5, 10 and 20 drag counts, the Dec 19 tiers, and 30) that does not enter the verdict.
Writes ROUND_RESULTS/steps4to7/ (or steps4to7-reference/ beside the cases with --reference-only). No paid API.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import statistics
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
_spec = importlib.util.spec_from_file_location("steps4to7_run", REPO / "studies/rq1-throwaway/steps4to7/run.py")
RUN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RUN)

from uqais import remit  # noqa: E402  (needs a uofa with uofa_cli.remit)

EX = "drivaerml"
COUNTS = {"in_range": {"build": 17, "bound": 20, "kept_back": 11},
          "out_of_range": {"build": 33, "bound": 40, "kept_back": 24}}
SWEEP = [0.005, 0.010, 0.020, 0.030]   # Cd; red, yellow, green drag-count tiers (Dec 19 defaults), and 30
PAYOFF_MARGIN = 0.10                   # the v0.5 rule: at least 10% fewer cars to the full CFD than one-entry
METHODS = ("derived", "one_entry", "cart")


def load_cases(path):
    rows = list(csv.DictReader(Path(path).open()))
    for r in rows:
        for k, v in list(r.items()):
            if k in ("run", "stratum", "part"):
                continue
            r[k] = float(v)
    return rows


def resplit(rows, seed):
    rng = np.random.default_rng(seed)
    parts = {p: [] for p in ("build", "bound", "kept_back")}
    for stratum, counts in COUNTS.items():
        pool = [r for r in rows if r["stratum"] == stratum]
        idx = list(rng.permutation(len(pool)))
        start = 0
        for part in ("build", "bound", "kept_back"):
            parts[part] += [pool[i] for i in sorted(idx[start:start + counts[part]])]
            start += counts[part]
    return parts


def fixed_parts(rows):
    return {p: [r for r in rows if r["part"] == p] for p in ("build", "bound", "kept_back")}


def method(name, contract, parts, rows, coords, selection=RUN.DEFAULT_SELECTION):
    """One method on one cut: routes, bounds, kept-back check, cost over all 145 cars. selection applies to the
    derived method only; the one-entry table and CART stay the v0.5 reference methods at 95 %."""
    tol = contract["tolerance"]
    build, bound, kept = parts["build"], parts["bound"], parts["kept_back"]
    log, names = [], {}
    if name == "derived" and selection != "derived-only":
        route_of, results, accepted, names, log, sel = RUN.select_router(build, bound, kept, contract, EX, coords,
                                                                         selection)
        for rid in results:
            results[rid]["route"] = names.get(rid, f"route {rid}")
        t_acc = set(sel["table"]["accepted"])
        t_of = lambda rs: [None if x is None else RUN.TABLE for x in RUN.one_entry_router(contract, EX)(rs)]  # noqa
        outside = build + kept
        sel["table"].update(to_full_cfd_145=RUN.cost(t_of, t_acc, rows),
                            outside_judged_to_full_cfd=RUN.cost(t_of, t_acc, outside))
        return {"routes": results, "accepted": sorted(accepted), "log": log, "selection": sel,
                "leaves_over_tolerance_at_step5": sum("to the full calculation" in x for x in log),
                "to_full_cfd_145": RUN.cost(route_of, accepted, rows),
                "outside_judged_to_full_cfd": RUN.cost(route_of, accepted, outside),
                "kept_back": RUN.evaluate(route_of, accepted, results, kept, tol)}
    if name == "derived":
        bc = {}
        for r in bound:
            bc[r["cell"]] = bc.get(r["cell"], 0) + 1
        routes, log = RUN.derived_router(build, bc, contract, coords)
        cell_route = {c: rid for rid, cells in routes.items() for c in cells}
        route_of = lambda rs: [cell_route.get(r["cell"]) for r in rs]   # noqa: E731
        names = {rid: RUN.describe_route(cells, coords) for rid, cells in routes.items()}
    elif name == "one_entry":
        route_of = RUN.one_entry_router(contract, EX)
        names = {0: "inside the claimed validity box on the surrogate's inputs"}
    else:
        route_of = RUN.cart_router(build, contract["surrogate_inputs"], tol)
    results, accepted = RUN.bound_and_check(route_of, bound, kept, contract)
    for rid in results:
        results[rid]["route"] = names.get(rid, f"CART leaf {rid}")
    use = route_of(rows)
    kept_eval = RUN.evaluate(route_of, accepted, results, kept, tol)
    return {"routes": results, "accepted": sorted(accepted), "log": log,
            "leaves_over_tolerance_at_step5": sum("to the full calculation" in x for x in log),
            "to_full_cfd_145": 1 - sum(x in accepted for x in use) / len(rows),
            "kept_back": kept_eval}


def prepare(contract, rows):
    coords, refused = RUN.readable(contract)
    for r in rows:
        r["err"] = RUN.error(r, contract["error"])                       # step 4
        r["cell"] = RUN.cell_of(r, coords, contract)
    return coords, refused


def run_form(form, label, rows, resplits, selection=RUN.DEFAULT_SELECTION):
    """Everything for one REMIT. Returns a dict; on a failed check, says so and runs nothing."""
    found = remit.check(form)
    errs = remit.errors(found)
    out = {"label": label, "check": "pass" if not errs else "fail",
           "check_errors": [f"{e.code} {e.path}: {e.message}" for e in errs]}
    if errs:
        return out
    try:
        contract = remit.to_contract(form, example=EX, contract=label)
        rows = [dict(r) for r in rows]
        coords, refused = prepare(contract, rows)
        out.update({"tolerance": contract["tolerance"], "error": contract["error"],
                    "router_reads": [(n, k, str(h), c) for n, k, h, c in coords],
                    "router_may_not_read": refused, "open": contract.get("open"),
                    "solver_numerical_error": contract.get("solver_numerical_error")})
        if selection != "derived-only":
            out["selection"] = selection
        out["split_v1"] = {m: method(m, contract, fixed_parts(rows), rows, coords, selection) for m in METHODS}
        out["sweep"] = {}
        sweep_spread = {}
        for tol in SWEEP:
            c2 = dict(contract, tolerance=tol)
            runs = {m: method(m, c2, fixed_parts(rows), rows, coords, selection) for m in METHODS}
            out["sweep"][f"{tol:g}"] = {m: runs[m]["to_full_cfd_145"] for m in METHODS}
            if selection != "derived-only":
                out.setdefault("sweep_selection", {})[f"{tol:g}"] = _sel_summary(runs)
                sweep_spread[f"{tol:g}"] = (c2, _worse_counter())
        spread = {m: {"any": 0, "cost": []} for m in METHODS}
        worse = _worse_counter()
        for s in range(1, resplits + 1):
            parts = resplit(rows, s)
            runs = {}
            for m in METHODS:
                res = runs[m] = method(m, contract, parts, rows, coords, selection)
                spread[m]["any"] += bool(res["accepted"])
                spread[m]["cost"].append(res["to_full_cfd_145"])
            if selection != "derived-only":
                _count_worse(worse, runs)
                for key, (c2, w) in sweep_spread.items():
                    _count_worse(w, {m: method(m, c2, parts, rows, coords, selection) for m in ("derived", "one_entry")})
        if selection != "derived-only":
            out["never_worse"] = worse
            out["sweep_never_worse"] = {k: w for k, (_, w) in sweep_spread.items()}
        out["spread"] = {m: {"cuts": resplits, "cuts_with_a_route_accepted": v["any"],
                             "median_to_full_cfd_145": float(np.median(v["cost"])) if v["cost"] else None,
                             "share_of_cuts_payoff": (sum(c <= (1 - PAYOFF_MARGIN) * o for c, o in
                                                          zip(v["cost"], spread["one_entry"]["cost"])
                                                          if o > 0) / resplits) if m != "one_entry" else None}
                         for m, v in spread.items()}
        out["steps"] = "held"
    except Exception as e:  # noqa: BLE001  a REMIT that passes the check but breaks a step is a finding
        out["steps"] = f"failed: {type(e).__name__}: {e}"
    return out


def _worse_counter():
    return {"cuts": 0, "chose_table": 0, "chose_derived": 0, "judged_worse_than_table_candidate": 0,
            "outside_judged_worse_than_table_candidate": 0, "all_145_worse_than_table_candidate": 0,
            "all_145_worse_than_one_entry_at_95": 0, "all_145_better_than_one_entry_at_95": 0,
            "derived_cost": [], "table_candidate_cost": [], "one_entry_cost": []}


def _count_worse(w, runs):
    """One re-cut's never-worse tallies under a v0.6 rule. Judged cars are the bound cars; outside are build and
    kept back. "Table candidate" is the table at its split confidence (97.5 %); one-entry at 95 % is v0.5's."""
    d, o, sel = runs["derived"], runs["one_entry"], runs["derived"]["selection"]
    t = sel["table"]
    w["cuts"] += 1
    w["chose_table"] += sel["chosen"].startswith("table")
    w["chose_derived"] += sel["chosen"].startswith("derived")
    w["outside_routes_used"] = w.get("outside_routes_used", 0) + bool(sel.get("outside_routes_accepted"))
    w["judged_worse_than_table_candidate"] += sel["judged_cost"]["kept"] > sel["judged_cost"]["table"]
    w["outside_judged_worse_than_table_candidate"] += d["outside_judged_to_full_cfd"] > t["outside_judged_to_full_cfd"]
    w["all_145_worse_than_table_candidate"] += d["to_full_cfd_145"] > t["to_full_cfd_145"]
    w["all_145_worse_than_one_entry_at_95"] += d["to_full_cfd_145"] > o["to_full_cfd_145"]
    w["all_145_better_than_one_entry_at_95"] += d["to_full_cfd_145"] < o["to_full_cfd_145"]
    w["derived_cost"].append(d["to_full_cfd_145"])
    w["table_candidate_cost"].append(t["to_full_cfd_145"])
    w["one_entry_cost"].append(o["to_full_cfd_145"])


def _sel_summary(runs):
    sel = runs["derived"]["selection"]
    return {"chosen": sel["chosen"], "judged_cost": sel["judged_cost"],
            "outside_routes_accepted": sel.get("outside_routes_accepted"),
            "derived_routes_split_over": sel["derived"]["routes_split_over"],
            "derived_cases_needed": sel["derived"]["cases_needed"],
            "derived_accepted": len(sel["derived"]["accepted"]),
            "derived_unbounded_with_29_or_more": sel["derived"]["unbounded_with_29_or_more"],
            "table_accepted": len(sel["table"]["accepted"]),
            "table_candidate_to_full_cfd_145": sel["table"]["to_full_cfd_145"],
            "to_full_cfd_145": {m: runs[m]["to_full_cfd_145"] for m in METHODS}}


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def route_lines(res):
    d = res["split_v1"]["derived"]
    if not d["routes"]:
        return "no route has a bound or kept-back car; every car goes to the full CFD"
    parts = []
    for rid, r in sorted(d["routes"].items(), key=lambda kv: -kv[1]["n_bound"]):
        b = "" if r["bound"] is None else f", bound {1000 * r['bound']:.1f} counts"
        extra = f" ({r['supports']})" if "supports" in r else ""
        parts.append(f"{r['route']}: {r['n_bound']} bound cars{b}, {r['status']}{extra}")
    return "; ".join(parts)


def summary_md(results, title):
    L = [f"# {title}", "",
         "Steps 4 to 7 on DrivAerML (`studies/drivaerml/remit-v05/steps4to7.py`). Cost is the share of the 145 "
         "held-out cars sent to the full CFD. Tolerance is the owner's, in drag counts (0.001 Cd). Split v1: build 50, "
         "bound 60, kept back 35. Dev source: not evidence.", "",
         "| REMIT | Check | Steps | Derived, 145 | One-entry, 145 | CART, 145 | Derived routes accepted | Spread: cuts with a derived route accepted | Spread: median derived | Spread: median one-entry |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        if r["check"] != "pass" or r.get("steps") != "held":
            L.append(f"| {r['label']} | {r['check']} | {r.get('steps', 'not run')} | | | | | | | |")
            continue
        s, sp = r["split_v1"], r["spread"]
        L.append(f"| {r['label']} | pass | held | {pct(s['derived']['to_full_cfd_145'])} | "
                 f"{pct(s['one_entry']['to_full_cfd_145'])} | {pct(s['cart']['to_full_cfd_145'])} | "
                 f"{len(s['derived']['accepted'])} | {sp['derived']['cuts_with_a_route_accepted']} of {sp['derived']['cuts']} | "
                 f"{pct(sp['derived']['median_to_full_cfd_145'])} | {pct(sp['one_entry']['median_to_full_cfd_145'])} |")
    L += ["", "## Tolerance sweep (does not enter the verdict)", "",
          "| REMIT | 5 counts: derived / one-entry / CART | 10 counts | 20 counts | 30 counts |", "|---|---|---|---|---|"]
    for r in results:
        if r.get("steps") != "held":
            continue
        cells = [" / ".join(pct(r["sweep"][k][m]) for m in METHODS) for k in ("0.005", "0.01", "0.02", "0.03")]
        L.append(f"| {r['label']} | " + " | ".join(cells) + " |")
    L += ["", "## Routes at split v1 (derived router)", ""]
    for r in results:
        if r.get("steps") == "held":
            L.append(f"- **{r['label']}:** {route_lines(r)}")
    L += ["", "## What the router may and may not read", ""]
    for r in results:
        if r.get("steps") == "held":
            reads = ", ".join(f"{n} ({k})" for n, k, _, _ in r["router_reads"])
            nots = "; ".join(f"{n}: {w}" for n, w in r["router_may_not_read"])
            L.append(f"- **{r['label']}:** reads {reads}. May not read: {nots}.")
    L += ["", "Step 7 adds the solver's numerical error to each accepted bound. The owner declared it unknown, so "
          "every accepted route's total is reported open.", ""]
    return "\n".join(L) + "\n"


def verdict_md(per_run, reference):
    """The two parts of the v0.5 rule for DrivAerML. Steps: every run's REMIT (fixed where fixed) passes and
    steps 4 to 7 finish. Payoff: median derived cost at most 90% of one-entry at split v1, every route bounded
    or named unbounded (true by construction)."""
    used = [r["fixed"] or r["raw"] for r in per_run]
    steps = all(u["check"] == "pass" and u.get("steps") == "held" for u in used)
    lines = []
    if steps:
        d = statistics.median(u["split_v1"]["derived"]["to_full_cfd_145"] for u in used)
        o = statistics.median(u["split_v1"]["one_entry"]["to_full_cfd_145"] for u in used)
        payoff = d <= (1 - PAYOFF_MARGIN) * o
        lines.append(f"DrivAerML: steps 1 to 7 {'held' if steps else 'did not hold'} on {len(used)} of {len(used)} runs; "
                     f"payoff {'held' if payoff else 'did not hold'} (derived {pct(d)} against one-entry {pct(o)} "
                     f"of 145 cars to the full CFD, median over runs).")
    else:
        bad = [r["run"] for r, u in zip(per_run, used) if not (u["check"] == "pass" and u.get("steps") == "held")]
        lines.append(f"DrivAerML: steps 1 to 7 did not hold on {', '.join(bad)}; payoff not judged.")
    if reference and reference.get("steps") == "held":
        s = reference["split_v1"]
        lines.append(f"Dry-run reference REMIT, for comparison: derived {pct(s['derived']['to_full_cfd_145'])}, "
                     f"one-entry {pct(s['one_entry']['to_full_cfd_145'])}.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("results", nargs="?", type=Path, help="the round's results folder")
    ap.add_argument("--cases", type=Path, default=HERE / "cases" / "drivaerml.csv")
    ap.add_argument("--reference", type=Path, default=HERE / "reference.remit.json")
    ap.add_argument("--reference-only", action="store_true")
    ap.add_argument("--resplits", type=int, default=500)
    ap.add_argument("--report", type=Path, help="also write the DrivAerML write-up here")
    ap.add_argument("--selection", choices=RUN.SELECTIONS, default=RUN.DEFAULT_SELECTION,
                    help="step 6's rule: a v0.6 rule (fill-in, the default; table-first; keep-cheaper) or derived-only (v0.5)")
    args = ap.parse_args(argv)
    sfx = "" if args.selection == "derived-only" else "-" + RUN.VERSION[args.selection]
    if not args.cases.exists():
        raise SystemExit(f"no case file at {args.cases}: run build_cases.py first")
    rows = load_cases(args.cases)
    synthetic = any(r.get("synthetic") for r in rows)
    tag = "SYNTHETIC case file (made-up shape values; real errors, strata and parts). " if synthetic else ""
    ref = run_form(json.loads(args.reference.read_text()), "reference", rows, args.resplits, args.selection) \
        if args.reference.exists() else None
    if args.reference_only:
        out = args.cases.parent / ("steps4to7-reference" + sfx)
        out.mkdir(exist_ok=True)
        (out / "reference.json").write_text(json.dumps(ref, indent=1, default=str) + "\n")
        (out / "summary.md").write_text(tag + "\n\n" + summary_md([ref], "Steps 4 to 7 on DrivAerML: dry-run reference REMIT"))
        print((out / "summary.md").read_text())
        return
    if not args.results:
        raise SystemExit("give the round's results folder, or --reference-only")
    out = args.results / ("steps4to7" + sfx)
    (out / "raw").mkdir(parents=True, exist_ok=True)
    (out / "fixed").mkdir(exist_ok=True)
    per_run = []
    for p in sorted((args.results / "remit").glob("*.remit.json")):
        run_id = p.name.removesuffix(".remit.json")
        raw = run_form(json.loads(p.read_text()), f"{run_id} raw", rows, args.resplits, args.selection)
        fp = args.results / "fixes" / f"{run_id}.remit.json"
        fixed = (run_form(json.loads(fp.read_text()), f"{run_id} fixed", rows, args.resplits, args.selection)
                 if fp.exists() else None)
        for kind, res in (("raw", raw), ("fixed", fixed)):
            if res:
                (out / kind / f"{run_id}.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
        per_run.append({"run": run_id, "raw": raw, "fixed": fixed})
    if not per_run:
        raise SystemExit(f"no REMIT in {args.results / 'remit'}")
    every = [x for r in per_run for x in (r["raw"], r["fixed"]) if x] + ([ref] if ref else [])
    verdict = verdict_md(per_run, ref)
    md = tag + "\n\n" + verdict + "\n\n" + summary_md(every, "Steps 4 to 7 on DrivAerML: each run's REMIT, raw and fixed")
    (out / "summary.md").write_text(md)
    if args.report:
        args.report.write_text(md)
    print(md)


if __name__ == "__main__":
    main()
