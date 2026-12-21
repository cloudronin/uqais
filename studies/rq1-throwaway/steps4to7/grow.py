"""Steps 4 to 7 under v0.6 fill-in on grown worked examples: the 145-case budget times 2, 3, 4 and 6.

    python -I studies/rq1-throwaway/steps4to7/grow.py [sphere|airfoil|pipe ...] [--resplits N] [--report]

Why: at 145 cases the split miss chance (36 bound cases for the table, 42 to 49 for each derived piece) leaves
routes short of their count, so fill-in sent every case to the full calculation on the sphere and airfoil
(blind-runs/v0.6-results.md). Those results stay on record as the price of the guarantee. This grows the budget.

Where the cases come from: the method pool in cases/<example>.csv, already drawn at random with a fixed seed
per example (draw.py), holds ten times DrivAerML split v1 (1,450 cases). A grown budget is a seeded random cut
with split v1's counts times the scale (run.py subsample), so no new truth is computed and the airfoil needs no
XFOIL here. Scale 1 is the v0.6 145-case cut exactly; scale 10 is the whole pool ("plenty").

Labeled defaults (mine, Dec 21, 2026, the owner's to change):
- scales 1, 2, 3, 4, 6 (145, 290, 435, 580, 870 cases); 6 keeps each cut to 60 % of the pool, so re-cuts
  still differ;
- the fixed cut is seed 1 and the re-cuts are seeds 2 to N + 1, as in run.py;
- the REMIT is each run's fixed copy (the one the v0.5 verdict used); the audit pool is the fresh pool;
- payoff, as in v0.5: routed at most 90 % of the plain one-entry table's share.

For each example, run and scale it writes blind-runs/v0.6-grown/<example>/<run>.json, and with --report it
writes blind-runs/v0.6-grown-tables.md across all of them. No paid API.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("steps4to7_run", HERE / "run.py")
RUN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RUN)

from uqais import remit  # noqa: E402

BLIND = HERE.parent / "blind-runs"
OUT = BLIND / "v0.6-grown"
SCALES = (1, 2, 3, 4, 6)
EXAMPLES = ("sphere", "airfoil", "pipe")
SELECTION = "fill-in"
PAYOFF_MARGIN = 0.10


def contract_for(path, ex):
    form = remit.load_form(path)
    return remit.to_contract(form, example=ex, contract=path.name.removesuffix(".remit.json"),
                             about=f"Built from {path.name} by uqais.remit.to_contract.")


def short_pieces(sel):
    """Derived routes (fill-in pieces) that have bound cases but fewer than the count their share needs."""
    need = sel["derived"]["cases_needed"]
    rs = sel["derived"]["routes"].values()
    return {"with_bound_cases": sum(r["n_bound"] > 0 for r in rs),
            "short": sum(0 < r["n_bound"] < need for r in rs)}


def one_cut(contract, ex, parts, audit, coords):
    d = RUN.run_method("derived", contract, ex, parts, audit, coords, SELECTION)
    o = RUN.run_method("one_entry", contract, ex, parts, audit, coords, SELECTION)
    sel = d["selection"]
    return {"fill_in": d["audit"]["to_full_calculation"], "table_95": o["audit"]["to_full_calculation"],
            "table_candidate": sel["table"]["audit_to_full_calculation"],
            "judged_kept": sel["judged_cost"]["kept"], "judged_table": sel["judged_cost"]["table"],
            "kept_back_fill_in": d["kept_back"]["to_full_calculation"],
            "kept_back_table_candidate": sel["table"]["kept_back_to_full_calculation"],
            "chosen": sel["chosen"], "cases_needed": sel["derived"]["cases_needed"],
            "table_cases_needed": sel["table"]["cases_needed"], **short_pieces(sel),
            "derived_accepted": len(sel["derived"]["accepted"]), "table_accepted": bool(sel["table"]["accepted"]),
            "audit_over_tolerance_accepted": d["audit"]["accepted_over_tolerance"], "audit_n": d["audit"]["n"],
            "routes": {k: {kk: v.get(kk) for kk in ("n_bound", "bound", "status", "route")} for k, v in d["routes"].items()}}


def run_one(path, ex, resplits):
    contract = contract_for(path, ex)
    coords, _ = RUN.readable(contract)
    rows = RUN.load_cases(ex)
    for r in rows:
        r["err"] = RUN.error(r, contract["error"])
        r["cell"] = RUN.cell_of(r, coords, contract)
    pool = [r for r in rows if r["pool"] == "method"]
    audit = [r for r in rows if r["pool"] == "audit"]
    out = {"run": contract["contract"], "example": ex, "selection": SELECTION, "tolerance": contract["tolerance"],
           "scales": {}}
    for scale in SCALES:
        fixed = one_cut(contract, ex, RUN.subsample(pool, RUN.SUBSAMPLE_SEED, scale), audit, coords)
        v05 = RUN.run_method("derived", contract, ex, RUN.subsample(pool, RUN.SUBSAMPLE_SEED, scale), audit, coords,
                             "derived-only")["audit"]["to_full_calculation"]
        cuts = [one_cut(contract, ex, RUN.subsample(pool, s, scale), audit, coords)
                for s in range(RUN.SUBSAMPLE_SEED + 1, RUN.SUBSAMPLE_SEED + 1 + resplits)]
        for c in cuts:
            c.pop("routes")
        tally = {
            "cuts": len(cuts),
            "judged_worse_than_table_candidate": sum(c["judged_kept"] > c["judged_table"] for c in cuts),
            "kept_back_worse_than_table_candidate": sum(c["kept_back_fill_in"] > c["kept_back_table_candidate"] for c in cuts),
            "audit_worse_than_table_candidate": sum(c["fill_in"] > c["table_candidate"] for c in cuts),
            "audit_worse_than_table_95": sum(c["fill_in"] > c["table_95"] for c in cuts),
            "audit_better_than_table_95": sum(c["fill_in"] < c["table_95"] for c in cuts),
            "payoff_vs_table_95": sum(c["fill_in"] <= (1 - PAYOFF_MARGIN) * c["table_95"] for c in cuts),
            "cuts_with_a_short_piece": sum(c["short"] > 0 for c in cuts),
            "median_fill_in": float(np.median([c["fill_in"] for c in cuts])),
            "median_table_95": float(np.median([c["table_95"] for c in cuts])),
            "mean_audit_over_tolerance_accepted_share": float(np.mean([c["audit_over_tolerance_accepted"] / c["audit_n"]
                                                                       for c in cuts])),
        }
        out["scales"][str(scale)] = {"cases": 145 * scale, "fixed_cut": fixed, "v05_fixed_cut": v05, "recuts": tally}
    return out


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def report():
    L = ["# v0.6 fill-in on grown worked examples: tables", "",
         "Written by `steps4to7/grow.py --report`. Share of the fresh audit pool sent to the full calculation; lower "
         "is cheaper. \"Table at 95%\" is v0.5's one-entry table. Medians over each example's 5 runs (fixed REMIT).", ""]
    data = {ex: [json.loads(p.read_text()) for p in sorted((OUT / ex).glob("*.json"))] for ex in EXAMPLES}
    L += ["## Fixed cut (seed 1)", "",
          "| Example | Cases | v0.5 | Fill-in | Table at 95% | Table candidate (97.5%) | Runs with a piece short of its count | Payoff held (runs) |",
          "|---|---|---|---|---|---|---|---|"]
    for ex, runs in data.items():
        for sc in map(str, SCALES):
            f = [r["scales"][sc]["fixed_cut"] for r in runs]
            v = [r["scales"][sc]["v05_fixed_cut"] for r in runs]
            pay = sum(x["fill_in"] <= (1 - PAYOFF_MARGIN) * x["table_95"] for x in f)
            L.append(f"| {ex} | {145 * int(sc)} | {pct(statistics.median(v))} | {pct(statistics.median(x['fill_in'] for x in f))} | "
                     f"{pct(statistics.median(x['table_95'] for x in f))} | {pct(statistics.median(x['table_candidate'] for x in f))} | "
                     f"{sum(x['short'] > 0 for x in f)} of {len(f)} | {pay} of {len(f)} |")
    L += ["", "## Re-cuts (500 per run, 2,500 per example and size)", "",
          "| Example | Cases | Median fill-in | Median table at 95% | Judged worse than table candidate | Audit worse than table candidate | "
          "Audit worse than table at 95% | Audit better than table at 95% | Payoff held | Cuts with a piece short of its count |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for ex, runs in data.items():
        for sc in map(str, SCALES):
            t = [r["scales"][sc]["recuts"] for r in runs]
            s = lambda k: sum(x[k] for x in t)  # noqa: E731
            L.append(f"| {ex} | {145 * int(sc)} | {pct(statistics.median(x['median_fill_in'] for x in t))} | "
                     f"{pct(statistics.median(x['median_table_95'] for x in t))} | {s('judged_worse_than_table_candidate')} | "
                     f"{s('audit_worse_than_table_candidate')} | {s('audit_worse_than_table_95')} | "
                     f"{s('audit_better_than_table_95')} | {s('payoff_vs_table_95')} of {s('cuts')} | "
                     f"{s('cuts_with_a_short_piece')} |")
    (BLIND / "v0.6-grown-tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv):
    resplits = 500
    if "--resplits" in argv:
        i = argv.index("--resplits")
        resplits = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if "--report" in argv:
        report()
        return
    for ex in [a for a in argv if a in EXAMPLES] or EXAMPLES:
        (OUT / ex).mkdir(parents=True, exist_ok=True)
        for p in sorted((BLIND / f"v0.5-{ex}-held" / "results" / "fixes").glob("*.remit.json")):
            print("grow", ex, p.name, flush=True)
            res = run_one(p, ex, resplits)
            (OUT / ex / f"{res['run']}.json").write_text(json.dumps(res, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
