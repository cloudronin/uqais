# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Gate H0.6: the nominal car at several mesh levels; how far drag and downforce move.

    python -m cfd.mesh_study --iters N [--levels L0,L1,L2,L3] [--mem-limit-mb 6000]

Each level is the same case with a different background cell size h0 (every refinement level
scales with it, cfd/case.py D-44). Levels that exceed the memory limit are stopped by the
watchdog and reported as "did not fit"; the study then stops at the largest level that fits
(spec, "Where the CFD runs").

Writes <data>/mesh-study.json, with the shape of the car it ran ("shape"). A level already in the
file is not run again, unless the file is for another shape: then the old file is renamed to
mesh-study.before-<UTC>.json and the study starts afresh, so no level of another car is reused.
The numerical-error estimate is reported two ways:
  - the spread: largest minus smallest value across the levels that ran, as a % of the finest;
  - Richardson extrapolation with the observed order, when three levels give monotone change.
"""

import argparse
import json
import math
import time
from pathlib import Path

from carscript.dims import NOMINAL, shape_id
from cfd.run_case import run_case

LEVELS = {"L0": 0.40, "L1": 0.32, "L2": 0.25, "L3": 0.20}


def richardson(f, cells):
    """f, cells: three values coarse -> fine. Returns (order, extrapolated, GCI_fine %) or None."""
    if len(f) != 3:
        return None
    r21 = (cells[2] / cells[1]) ** (1 / 3)
    r32 = (cells[1] / cells[0]) ** (1 / 3)
    e21, e32 = f[2] - f[1], f[1] - f[0]
    if e21 == 0 or e32 == 0 or (e21 > 0) != (e32 > 0):
        return None  # oscillatory or flat: no observed order
    # fixed-point solve for the order with unequal ratios (Celik et al. 2008, J. Fluids Eng. 130)
    p = 1.0
    s = 1.0 if e32 / e21 > 0 else -1.0
    for _ in range(100):
        q = math.log((r21**p - s) / (r32**p - s))
        p_new = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
        if abs(p_new - p) < 1e-8:
            break
        p = p_new
    f_ext = f[2] + e21 / (r21**p - 1)
    gci = 1.25 * abs(e21 / f[2]) / (r21**p - 1) * 100
    return {"observed_order": p, "extrapolated": f_ext, "GCI_fine_percent": gci}


def load_results(out, shape):
    """The levels already run for this shape; results for any other shape are set aside."""
    if out.exists():
        results = json.loads(out.read_text())
        if results.get("shape") == shape:
            return results
        aside = out.with_name(f"mesh-study.before-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json")
        out.rename(aside)
        print(f"mesh study: {out.name} is for another shape of the car; moved to {aside.name}")
    return {"shape": shape}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, required=True)
    ap.add_argument("--levels", default="L0,L1,L2,L3")
    ap.add_argument("--mem-limit-mb", type=float, default=6000)
    ap.add_argument("--runs", default="/Users/vishnu/racecar/runs")
    ap.add_argument("--data", default="/Users/vishnu/racecar/dataset/mesh-study")
    a = ap.parse_args(argv)
    data = Path(a.data)
    data.mkdir(parents=True, exist_ok=True)
    out = data / "mesh-study.json"
    results = load_results(out, shape_id())
    for lv in a.levels.split(","):
        if lv in results and results[lv].get("status") in ("ok", "did-not-fit"):
            continue  # resumable
        s = run_case(f"mesh_{lv}", dict(NOMINAL), LEVELS[lv], a.runs, data, end_iter=a.iters,
                     mem_limit_mb=a.mem_limit_mb, mesh_gate=False)  # the study measures fit itself
        if s.get("killed_for_memory"):
            results[lv] = {"status": "did-not-fit", "h0": LEVELS[lv], "peak_rss_MB": s["peak_rss_MB"],
                           "mem_limit_MB": a.mem_limit_mb}
        elif s.get("forces"):
            f = s["forces"]["all"]
            results[lv] = {"status": "ok", "h0": LEVELS[lv], "cells": s["cells"], "wall_s": s["wall_s"],
                           "stage_s": s["stage_s"], "peak_rss_MB": s["peak_rss_MB"],
                           "drag_N": f["drag_N"], "downforce_N": f["downforce_N"],
                           "CDA_m2": f["CDA_m2"], "CLA_m2": f["CLA_m2"], "checks": s["checks"]}
        else:
            results[lv] = {"status": "failed", "h0": LEVELS[lv], "error_tail": s.get("error_tail", "")[-800:]}
        out.write_text(json.dumps(results, indent=2))
        if results[lv]["status"] == "did-not-fit":
            break  # finer levels will not fit either
    ok = [results[k] for k in LEVELS if results.get(k, {}).get("status") == "ok"]
    if len(ok) >= 2:
        summ = {}
        for q in ("drag_N", "downforce_N"):
            vals = [r[q] for r in ok]
            summ[q] = {"values": vals, "spread_percent_of_finest": 100 * (max(vals) - min(vals)) / abs(vals[-1]),
                       "last_step_percent": 100 * (vals[-1] - vals[-2]) / abs(vals[-1]),
                       "richardson": richardson(vals[-3:], [r["cells"] for r in ok[-3:]]) if len(ok) >= 3 else None}
        results["summary"] = summ
        out.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
