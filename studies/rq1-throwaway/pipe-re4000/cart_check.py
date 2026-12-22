"""Exploratory, added after the results were read; outside the verdict. CART bounded at fill-in's own confidence.

    python -I studies/rq1-throwaway/pipe-re4000/cart_check.py

In the main tables CART bounds each leaf at 95%. Fill-in splits the miss chance, so its routes are held to about
98.8% to 99.4%. Here each cut's CART is rerun at the per-route confidence fill-in used on that cut, as in the
DrivAerNet++ study. 2013 rule, run P5H-1 (four of the five runs route exactly like it), 500 re-cuts per size.
Writes cart-check.json.
"""
from __future__ import annotations

import importlib.util
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("pipe_re4000_rerun", HERE / "rerun.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
import numpy as np  # noqa: E402


def job(a):
    dec, scale = a
    c = R.contract_of("P5H-1", dict(R.forms(dec))["P5H-1"])
    coords, pool, audit = R.prepared("gnielinski-2013", c)
    f, m = [], []
    for s in range(2, 2 + R.RESPLITS):
        q = R.RUN.subsample(pool, s, scale)
        d = R.RUN.run_method("derived", c, "pipe", q, audit, coords, "fill-in")
        route_of = R.RUN.cart_router(q["build"], R.RUN.surrogate_inputs(c, "pipe"), c["tolerance"])
        _, acc = R.RUN.bound_and_check(route_of, q["bound"], q["kept_back"], c,
                                       d["selection"]["derived"]["per_route_confidence"])
        f.append(d["audit"]["to_full_calculation"])
        m.append(R.RUN.cost(route_of, acc, audit))
    f, m = np.array(f), np.array(m)
    return {"declaration": dec, "cases": 145 * scale, "fill_in_mean": float(f.mean()), "cart_matched_mean": float(m.mean()),
            "fill_in_median": float(np.median(f)), "cart_matched_median": float(np.median(m)),
            "fill_in_keeps_any": int((f < 1 - 1e-9).sum()), "cart_matched_keeps_any": int((m < 1 - 1e-9).sum()),
            "cart_cheaper": int((m < f - 1e-9).sum()), "cart_dearer": int((m > f + 1e-9).sum())}


if __name__ == "__main__":
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        out = list(ex.map(job, [(d, s) for d in ("as-written", "edge-4000") for s in R.SCALES]))
    (HERE / "cart-check.json").write_text(json.dumps(out, indent=1) + "\n")
    for o in out:
        print(o)
