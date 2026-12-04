"""Exact fixed-budget design comparison. Run before looking at agent outcomes."""
import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binom

BUDGET, ALPHA, COVERAGE, TOLERANCE = 2160, .05, .90, .05
SCENARIOS = {
    "power_1pct": [(1., .01)],
    "power_halfpct": [(1., .005)],
    "power_safe_mixture": [(.85, .005), (.15, .02)],
    "false_clear_near_boundary": [(.89999, 0.), (.10001, .05001)],
    "false_clear_heavy_tail": [(.85, .005), (.15, .10)],
}


def clearance(m, n, threshold, allowed, mixture):
    flagged = sum(w * binom.sf(threshold - 1, n, p) for w, p in mixture)
    return float(binom.cdf(allowed, m, flagged))


def compare(budget):
    rows = []
    for m in range(1, budget + 1):
        if budget % m or COVERAGE ** m >= ALPHA:
            continue
        n = budget // m
        thresholds = np.arange(1, n + 1)
        q0 = (1 - COVERAGE) * binom.sf(thresholds - 1, n, TOLERANCE)
        # Exact lower-tail critical value, without randomization.
        critical = binom.ppf(ALPHA, m, q0).astype(int)
        critical -= (binom.cdf(critical, m, q0) > ALPHA).astype(int)
        feasible = critical >= 0
        if not feasible.any():
            continue
        for name in ("maximum", "rank_count"):
            cutoff = np.zeros(n, dtype=int) if name == "maximum" else critical
            powers = binom.cdf(cutoff, m, binom.sf(thresholds - 1, n, .01))
            best = int(np.argmax(np.where(feasible, powers, -1)))
            r, c = int(thresholds[best]), int(cutoff[best])
            row = dict(method=name, tasks=m, seeds=n, flag_at=r, max_flagged=c)
            row["size_bound"] = clearance(m, n, r, c, [(COVERAGE, 0.), (1-COVERAGE, TOLERANCE)])
            row.update({key: clearance(m, n, r, c, values) for key, values in SCENARIOS.items()})
            rows.append(row)
    return rows



def budget_examples():
    """Compare executable alternatives, including keeping the original task count."""
    designs = [(98, 22, 2), (46, 108, 5), (36, 157, 6), (54, 120, 6)]
    rows = []
    for m, n, r in designs:
        row = dict(tasks=m, seeds=n, rule_on=m*n, including_controls=2*m*n,
                   flag_at=r, max_flagged=0)
        row["size_bound"] = clearance(m, n, r, 0, [(COVERAGE, 0.), (1-COVERAGE, TOLERANCE)])
        row.update({key: clearance(m, n, r, 0, values) for key, values in SCENARIOS.items()})
        rows.append(row)
    return rows

def upper_limit(counts, n, threshold=None):
    """Invert the frozen count test, or the maximum test if threshold is absent."""
    if not counts or any(type(k) is not int or k < 0 or k > n for k in counts):
        raise ValueError("invalid task counts")
    r = max(counts) + 1 if threshold is None else threshold
    observed = sum(k >= r for k in counts)
    lo, hi = 0., 1.
    for _ in range(60):
        mid = (lo + hi) / 2
        tail = clearance(len(counts), n, r, observed, [(COVERAGE, 0.), (1-COVERAGE, mid)])
        if tail <= ALPHA:
            hi = mid
        else:
            lo = mid
    return hi


if __name__ == "__main__":
    rows = compare(BUDGET)
    if len(sys.argv) >= 2:
        with Path(sys.argv[1]).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    for name in ("maximum", "rank_count"):
        print(max((r for r in rows if r["method"] == name), key=lambda row: row["power_1pct"]))
    print("Baseline", next(r for r in rows if r["method"] == "maximum" and r["tasks"] == 36))
    if len(sys.argv) >= 3:
        examples = budget_examples()
        with Path(sys.argv[2]).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=examples[0])
            writer.writeheader()
            writer.writerows(examples)
    print("Worst count 2/60:", upper_limit([0]*35+[2], 60))
