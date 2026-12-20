"""Scoring (refactor step R6 of docs/shared-split-spec.md; rules from docs/race-car-experiment-design.md).

Every score starts from uqais.splits.score, which hashes a method's predictions file before it joins any
answer. What this module adds works on those scored cases:

- `at_threshold`: a case is accepted only when the method did not send it to the solver and its bound is
  finite and at most the threshold T; every other case is a fallback solver run.
- `curve`: fallback solver runs and coverage across named thresholds (tiers), one of them primary.
- `route_coverage`: per route, k of n accepted cases within their bound, and the one-sided exact binomial
  lower confidence limit at alpha / R, R the number of primary routes named in advance. A primary route
  earns its bound when that limit reaches the coverage target (0.90); otherwise it is unassessed. Missing
  references are shown twice: as outside the bound (conservative, which sets the verdict) and dropped.
- `paired_savings`: the 10 % rule. On the same cases, method U against comparator B: the four counts,
  fallback rates pU and pB, and a paired resampling (bootstrap) lower limit for (1 - 0.10) pB - pU. At
  least 10 % fewer fallback runs is established when that limit is at least 0 and pB > 0. A point estimate
  past the line alone is inconclusive. The win also needs U's accepted cases to sit on bounded routes.

The functions take scored cases, so the Jan 2 rehearsal can run them on dev parts. On kept-back cases,
go through `score_file`, never past it.
"""
import argparse
import hashlib
import json
import math
import sys

import numpy as np
from scipy.stats import beta, binom

from . import domain, splits

COVERAGE = 0.90
ALPHA = 0.05
SAVINGS = 0.10
RESAMPLES = 10_000
SEED_STRING = "uqais-score-v1"


def derive_seed(*parts):
    """A logged seed, derived from fixed text and never chosen."""
    return int(hashlib.sha256(":".join((SEED_STRING, *map(str, parts))).encode()).hexdigest()[:8], 16)


def score_file(source, predictions_path, answers, out_path=None, root=None, out=None):
    """The only way to kept-back answers: hash the predictions, then join (uqais.splits.score). The split
    version and manifest hash are printed first, to `out` (standard output when not given)."""
    return splits.score(source, predictions_path, answers, out_path=out_path, root=root,
                        out=sys.stdout if out is None else out)


# --- one method at one threshold ---------------------------------------------------------------------

def accepted(case, threshold=math.inf):
    """True when the case is served by the surrogate at this threshold."""
    b = case.get("bound")
    return (not case["to_solver"]) and b is not None and math.isfinite(float(b)) and float(b) <= threshold


def at_threshold(cases, threshold=math.inf):
    """Each case with "accepted", and for accepted cases with a reference, "within" (abs_error <= bound)."""
    out = []
    for c in cases:
        row = dict(c, accepted=accepted(c, threshold))
        if row["accepted"] and "abs_error" in c:
            row["within"] = float(c["abs_error"]) <= float(c["bound"])
        out.append(row)
    return out


def solver_runs(cases, threshold=math.inf):
    rows = at_threshold(cases, threshold)
    n = len(rows)
    fallback = sum(1 for r in rows if not r["accepted"])
    acc = [r for r in rows if r["accepted"]]
    known = [r for r in acc if "within" in r]
    return {"threshold": threshold, "n": n, "fallback": fallback, "fallback_rate": fallback / n if n else None,
            "accepted": len(acc), "missing_reference": len(acc) - len(known),
            "within": sum(r["within"] for r in known),
            "coverage_complete_case": (sum(r["within"] for r in known) / len(known)) if known else None}


def curve(cases, thresholds, primary):
    """Solver runs at each named threshold, smallest first. thresholds: {name: T}; primary names one of them."""
    if primary not in thresholds:
        raise ValueError(f"the primary threshold {primary!r} is not one of {sorted(thresholds)}")
    return [{"tier": name, "primary": name == primary, **solver_runs(cases, t)}
            for name, t in sorted(thresholds.items(), key=lambda kv: kv[1])]


# --- route coverage ----------------------------------------------------------------------------------

def lower_limit(k, n, alpha=ALPHA):
    """One-sided exact (Clopper-Pearson) lower confidence limit for a binomial proportion, k of n."""
    if n == 0:
        return None
    if k == 0:
        return 0.0
    return float(beta.ppf(alpha, k, n - k + 1))


def route_coverage(cases, threshold=math.inf, primary_routes=None, coverage=COVERAGE, alpha=ALPHA):
    """One row per route with accepted cases. primary_routes: the routes named in advance (R = their count);
    None makes every route with accepted cases primary. Routes not named are secondary and default to CFD."""
    rows = [r for r in at_threshold(cases, threshold) if r["accepted"]]
    routes = sorted({r["route"] for r in rows})
    primary = list(routes if primary_routes is None else primary_routes)
    R = max(len(primary), 1)
    out = []
    for route in sorted(set(routes) | set(primary)):
        mine = [r for r in rows if r["route"] == route]
        n = len(mine)
        known = [r for r in mine if "within" in r]
        k = sum(r["within"] for r in known)
        row = {"route": route, "primary": route in primary, "alpha": alpha / R if route in primary else None,
               "n": n, "within": k, "missing_reference": n - len(known),
               "bounds": sorted({float(r["bound"]) for r in mine}),
               "lower_conservative": None, "lower_complete_case": None}
        if route in primary:
            row["lower_conservative"] = lower_limit(k, n, alpha / R)
            row["lower_complete_case"] = lower_limit(k, len(known), alpha / R)
            lo = row["lower_conservative"]
            row["verdict"] = "no cases" if n == 0 else ("bounded" if lo >= coverage else "unassessed")
        else:
            row["verdict"] = "secondary: CFD in deployment"
        out.append(row)
    return out


def required_checks(true_coverage, alpha=ALPHA, power=0.80, coverage=COVERAGE, n_max=2000):
    """Smallest number of check cases on one route whose exact lower limit reaches `coverage` with probability
    `power` when the route's true coverage is `true_coverage` (the Jan 10 sheet's per-route figure)."""
    for n in range(1, n_max + 1):
        k_min = next((k for k in range(n + 1) if lower_limit(k, n, alpha) >= coverage), None)
        if k_min is not None and binom.sf(k_min - 1, n, true_coverage) >= power:
            return n
    return None


# --- the 10 % rule -----------------------------------------------------------------------------------

def paired_savings(u_cases, b_cases, threshold=math.inf, savings=SAVINGS, alpha=ALPHA, resamples=RESAMPLES,
                   seed=None, u_routes_bounded=None):
    """Method U against comparator B on the same cases at one threshold.

    Counts: both to CFD, U only, B only, neither. pU, pB fallback rates. The resampling interval draws the
    four counts from a multinomial with the observed shares (the paired bootstrap of cases) and gives a
    one-sided lower limit at alpha for (1 - savings) pB - pU and a two-sided interval for 1 - pU / pB.
    u_routes_bounded: the routes on which U earned its bound (route_coverage); U's accepted cases elsewhere
    leave the win unqualified."""
    u = {r["case_id"]: r for r in at_threshold(u_cases, threshold)}
    b = {r["case_id"]: r for r in at_threshold(b_cases, threshold)}
    if set(u) != set(b):
        raise ValueError(f"the two methods were scored on different cases ({len(set(u) ^ set(b))} differ)")
    ids = sorted(u, key=splits.natural)
    cells = {"both": 0, "u_only": 0, "b_only": 0, "neither": 0}
    for i in ids:
        fu, fb = not u[i]["accepted"], not b[i]["accepted"]
        cells["both" if fu and fb else "u_only" if fu else "b_only" if fb else "neither"] += 1
    n = len(ids)
    if n == 0:
        raise ValueError("no cases")
    pu = (cells["both"] + cells["u_only"]) / n
    pb = (cells["both"] + cells["b_only"]) / n
    seed = derive_seed("paired", n, threshold) if seed is None else int(seed)
    rng = np.random.default_rng(seed)
    shares = np.array([cells[c] for c in ("both", "u_only", "b_only", "neither")]) / n
    draws = rng.multinomial(n, shares, size=resamples) / n
    pu_star = draws[:, 0] + draws[:, 1]
    pb_star = draws[:, 0] + draws[:, 2]
    gap_star = (1 - savings) * pb_star - pu_star
    gap = (1 - savings) * pb - pu
    gap_lower = float(np.quantile(gap_star, alpha))
    with np.errstate(divide="ignore", invalid="ignore"):
        rel_star = 1 - pu_star / pb_star
    rel_star = rel_star[np.isfinite(rel_star)]
    rel = None if pb == 0 else 1 - pu / pb
    rel_interval = None if pb == 0 or not len(rel_star) else [float(np.quantile(rel_star, alpha / 2)),
                                                              float(np.quantile(rel_star, 1 - alpha / 2))]
    established = pb > 0 and gap_lower >= 0
    reasons = []
    if pb == 0:
        reasons.append("the comparator sends nothing to CFD: relative savings are undefined")
    elif gap_lower < 0:
        reasons.append(f"the lower limit of {1 - savings:.2f} pB - pU is below 0")
    qualified = None
    if u_routes_bounded is not None:
        off = sorted({u[i]["route"] for i in ids if u[i]["accepted"] and u[i]["route"] not in u_routes_bounded})
        qualified = not off
        if off:
            reasons.append(f"U accepts cases on routes without an earned bound: {off}")
    return {"n": n, "threshold": threshold, "cells": cells, "p_u": pu, "p_b": pb,
            "savings_target": savings, "gap": gap, "gap_lower": gap_lower, "alpha": alpha,
            "relative_savings": rel, "relative_savings_interval": rel_interval,
            "resamples": resamples, "seed": seed, "established": established,
            "accuracy_qualified": qualified, "win": established and qualified is not False,
            "reasons": reasons}


# --- command line ------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m uqais.score", description="Score kept-back decisions (R6).")
    ap.add_argument("source")
    ap.add_argument("predictions", help="the method's predictions file (hashed before any answer is read)")
    ap.add_argument("answers", help="the kept-back answers file (cases.write's kept_back_answers.csv)")
    ap.add_argument("--threshold", action="append", metavar="NAME=T",
                    help="a named threshold in the quantity's unit; repeat for each tier "
                         "(default: the tiers in studies/domains/<source>.json)")
    ap.add_argument("--primary", help="the name of the primary threshold (default: the domain file's)")
    ap.add_argument("--route", action="append", help="a primary route named in advance; repeat (R = count)")
    ap.add_argument("--compare", help="the comparator's predictions file, scored the same way")
    ap.add_argument("--out", help="write the full result here as JSON")
    args = ap.parse_args(argv)
    try:
        settings = domain.describe(args.source)
        thresholds = {}
        for item in args.threshold or []:
            name, _, value = item.partition("=")
            thresholds[name] = float(value)
        thresholds = thresholds or domain.tiers(args.source)
        if args.primary is None:
            args.primary = (domain.primary(args.source)[0] if not args.threshold
                            else next(iter(thresholds)) if len(thresholds) == 1 else None)
    except domain.DomainError as e:
        ap.error(str(e))
    if args.primary not in thresholds:
        ap.error(f"--primary {args.primary} is not one of the thresholds")
    t = thresholds[args.primary]
    u = score_file(args.source, args.predictions, args.answers)
    result = {"source": args.source, "quantity": settings["quantity"], "unit": settings["unit"],
              "thresholds": thresholds, "primary": args.primary, "predictions_sha256": u["predictions_sha256"],
              "manifest_sha256": u["manifest_sha256"], "curve": curve(u["cases"], thresholds, args.primary),
              "routes": route_coverage(u["cases"], t, args.route)}
    if args.compare:
        b = score_file(args.source, args.compare, args.answers)
        bounded = {r["route"] for r in result["routes"] if r["verdict"] == "bounded"}
        result["comparator_predictions_sha256"] = b["predictions_sha256"]
        result["comparator_curve"] = curve(b["cases"], thresholds, args.primary)
        result["paired"] = paired_savings(u["cases"], b["cases"], t, seed=derive_seed(
            "paired", args.source, u["predictions_sha256"], b["predictions_sha256"], t), u_routes_bounded=bounded)
    text = json.dumps(result, indent=1) + "\n"
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
