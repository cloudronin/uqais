"""Exploratory, added after the results were read; outside the verdict. Does naming the wall condition still pay?

    python -I studies/rq1-throwaway/pipe-re4000/wall_check.py

Run P5H-1 with the owner's statement P1 ("the user states the tube wall's thermal condition") true, as declared, and
false, so no route may read the wall condition. 500 re-cuts per size, under the old and the 2013 rule.
Writes wall-check.json.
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
    rule, dec, known, scale = a
    form = dict(R.forms(dec))["P5H-1"]
    c = R.remit.to_contract(form, example="pipe", contract="P5H-1", statements={"P1": known})
    coords, pool, audit = R.prepared(rule, c)
    seeds = [1] if scale == 10 else range(2, 2 + R.RESPLITS)
    x = np.array([R.RUN.run_method("derived", c, "pipe", R.RUN.subsample(pool, s, scale), audit, coords, "fill-in")
                  ["audit"]["to_full_calculation"] for s in seeds])
    return {"rule": rule, "declaration": dec, "wall_known_at_use": known, "cases": 145 * scale,
            "reads": [k[0] for k in coords], "mean": float(x.mean()), "median": float(np.median(x)),
            "keeps_any": float((x < 1 - 1e-9).mean())}


if __name__ == "__main__":
    jobs = [(r, d, k, s) for r, d in (("to-1e4", "as-written"), ("gnielinski-2013", "as-written"), ("gnielinski-2013", "edge-4000"))
            for k in (True, False) for s in (3, 6, 10)]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        out = list(ex.map(job, jobs))
    (HERE / "wall-check.json").write_text(json.dumps(out, indent=1) + "\n")
    for o in out:
        print(o)
