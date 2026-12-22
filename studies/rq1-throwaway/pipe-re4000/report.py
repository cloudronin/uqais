"""Write tables.md from cuts/ and fixed-cuts/ (rerun.py). Run through `rerun.py report`."""
from __future__ import annotations

import csv
import gzip
import statistics
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ORDER = [("to-1e4", "as-written", "Old rule (to 10,000)"),
         ("gnielinski-2013", "as-written", "**2013 rule, as written**"),
         ("gnielinski-2013", "edge-4000", "2013 rule, edge corrected"),
         ("endpoint-only", "as-written", "Endpoint only, as written"),
         ("endpoint-only", "edge-4000", "Endpoint only, edge corrected")]
METHODS = ("fill_in", "table_95", "table_975", "cart")
SIZES = (145, 290, 435, 580, 870)
AUDIT_N = 3000
EPS = 1e-9


def cuts(rule, dec):
    with gzip.open(HERE / "cuts" / f"{rule}--{dec}.csv.gz", "rt") as f:
        rows = list(csv.DictReader(f))
    return [{k: v if k in ("run", "chosen") else float(v) for k, v in r.items()} for r in rows]


def stats(rows, size):
    """Over the five runs' re-cuts at one size. Medians: the median over runs of each run's re-cut median (PR 63's
    measure). Means and shares: over all 2,500 re-cuts."""
    re = [r for r in rows if r["cases"] == size and r["seed"] > 1]
    fx = [r for r in rows if r["cases"] == size and r["seed"] == 1]
    runs = sorted({r["run"] for r in re})
    s = {"n": len(re)}
    for m in METHODS:
        s[m] = {"median": statistics.median(float(np.median([r[m] for r in re if r["run"] == q])) for q in runs),
                "mean": float(np.mean([r[m] for r in re])),
                "kept": float(np.mean([r[m] < 1 - EPS for r in re])),
                "fixed": statistics.median(r[m] for r in fx)}
    s["cheaper"] = sum(r["fill_in"] < r["table_95"] - EPS for r in re)
    s["dearer"] = sum(r["fill_in"] > r["table_95"] + EPS for r in re)
    s["payoff"] = sum(r["fill_in"] <= 0.9 * r["table_95"] + EPS for r in re)
    s["cart_cheaper"] = sum(r["cart"] < r["fill_in"] - EPS for r in re)
    s["cart_dearer"] = sum(r["cart"] > r["fill_in"] + EPS for r in re)
    s["broke"] = sum(r["judged_fill_in"] > r["judged_table_975"] + EPS for r in re)
    s["broke_audit"] = sum(r["fill_in"] > r["table_975"] + EPS for r in re)
    s["over"] = {m: float(np.mean([r[f"over_tol_{m}"] for r in re])) / AUDIT_N for m in ("fill_in", "table_95", "cart")}
    s["win_median"] = s["fill_in"]["median"] <= 0.9 * s["table_95"]["median"] + EPS
    s["win_mean"] = s["fill_in"]["mean"] <= 0.9 * s["table_95"]["mean"] + EPS
    return s


def p(x, d=0):
    return f"{100 * x:.{d}f}%"


def main():
    S = {(r, d): {n: stats(cuts(r, d), n) for n in SIZES} for r, d, _ in ORDER}
    full = {(r, d): [x for x in cuts(r, d) if x["cases"] == 1450] for r, d, _ in ORDER}
    L = ["# Pipe rerun at Re 4,000: tables", "",
         "Written by `rerun.py report`. Every share is the share of 3,000 fresh audit cases sent to the full calculation; "
         "lower is cheaper. 500 re-cuts for each of the five runs, 2,500 per cell. Runs P5H-1 to P5H-4 declare the same "
         "edges on the data's columns, so they route alike.", ""]
    for key, title, d in (("median", "Median over re-cuts (PR 63's measure)", 0), ("mean", "Mean over re-cuts", 1),
                          ("kept", "Share of re-cuts where any audit case stays on the surrogate", 1),
                          ("fixed", "The one fixed cut (seed 1), median over runs", 0)):
        L += [f"## {title}", "", "| Truth and declaration | Method | " + " | ".join(map(str, SIZES)) + " |",
              "|---|---|" + "---|" * len(SIZES)]
        for r, dec, name in ORDER:
            for m, label in (("fill_in", "fill-in"), ("table_95", "table 95%"), ("table_975", "table 97.5%"), ("cart", "CART")):
                if m != "fill_in" and dec == "edge-4000":
                    continue   # the tables and CART read no declared edge
                L.append(f"| {name if m == 'fill_in' else ''} | {label} | "
                         + " | ".join(p(S[r, dec][n][m][key], d) for n in SIZES) + " |")
        L.append("")
    L += ["## Verdict: fill-in at most 90% of the 95% table", "",
          "| Truth and declaration | Measure | " + " | ".join(map(str, SIZES)) + " |", "|---|---|" + "---|" * len(SIZES)]
    for r, dec, name in ORDER:
        L.append(f"| {name} | by median | " + " | ".join("win" if S[r, dec][n]["win_median"] else "no" for n in SIZES) + " |")
        L.append("| | by mean | " + " | ".join("win" if S[r, dec][n]["win_mean"] else "no" for n in SIZES) + " |")
    L += ["", "## Cut by cut, out of 2,500", "",
          "| Truth and declaration | Count | " + " | ".join(map(str, SIZES)) + " |", "|---|---|" + "---|" * len(SIZES)]
    for r, dec, name in ORDER:
        for i, (k, label) in enumerate((("payoff", "fill-in at least 10% cheaper than the 95% table"), ("cheaper", "cheaper than it"),
                                        ("dearer", "dearer than it"), ("broke", "dearer than the 97.5% table on the judged cases (guarantee: 0)"),
                                        ("broke_audit", "dearer than the 97.5% table on the audit cases"),
                                        ("cart_cheaper", "CART cheaper than fill-in"), ("cart_dearer", "CART dearer than fill-in"))):
            L.append(f"| {name if i == 0 else ''} | {label} | " + " | ".join(f"{S[r, dec][n][k]:,}" for n in SIZES) + " |")
    L += ["", "## Audit cases kept on the surrogate with an error over 15% (mean share of the audit pool)", "",
          "| Truth and declaration | Method | " + " | ".join(map(str, SIZES)) + " |", "|---|---|" + "---|" * len(SIZES)]
    for r, dec, name in ORDER:
        for m, label in (("fill_in", "fill-in"), ("table_95", "table 95%"), ("cart", "CART")):
            if m != "fill_in" and dec == "edge-4000":
                continue
            L.append(f"| {name if m == 'fill_in' else ''} | {label} | " + " | ".join(p(S[r, dec][n]["over"][m], 2) for n in SIZES) + " |")
    L += ["", "## The whole pool once (1,450 cases), median over runs", "", "| Truth and declaration | fill-in | table 95% | CART |", "|---|---|---|---|"]
    for r, dec, name in ORDER:
        f = full[r, dec]
        L.append(f"| {name} | " + " | ".join(p(statistics.median(x[m] for x in f)) for m in ("fill_in", "table_95", "cart")) + " |")
    (HERE / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
