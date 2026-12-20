# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The sampling plan and the split for work package H (spec H2). Writes design.csv.

Committed before any case runs and before any held-out case is scored.

- In range: a Latin hypercube over the five training ranges (carscript/dims.py PARAMS),
  N_IN cases. A fixed random 20 % of them is held out as the in-range test set.
- Out of range: N_OUT cases whose front ride height lies below the training minimum
  (PARAMS[...]["oor"]); every other parameter is a Latin hypercube over its training range.
- Run order: shuffled with a fixed seed, so that a batch stopped early still covers the
  space and both test sets.
- Reserve (reserve.csv): extra cases drawn with their own seeds, committed with the plan and
  before any batch case runs. When the preflight (carscript/preflight.py) rejects a planned case
  as invalid, the batch runs the next unused reserve case of the same pool in its place: pool
  "in" (training range) replaces train and test_in cases, pool "out" replaces test_out cases.
  The replacement takes the rejected case's split. Rejections are on validity only.
"""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import qmc

sys.path.insert(0, str(Path(__file__).parent))
from carscript.dims import PARAMS  # noqa: E402

SEED = 20261206
N_IN = 240
N_OUT = 40
TEST_FRACTION_IN = 0.2
N_RES_IN = 24
N_RES_OUT = 8
NAMES = list(PARAMS)


def plan():
    rng = np.random.default_rng(SEED)
    lo = np.array([PARAMS[n]["train"][0] for n in NAMES])
    hi = np.array([PARAMS[n]["train"][1] for n in NAMES])
    lhs = qmc.LatinHypercube(d=len(NAMES), optimization="random-cd", seed=SEED)
    x_in = qmc.scale(lhs.random(N_IN), lo, hi)
    test_idx = set(rng.choice(N_IN, int(round(TEST_FRACTION_IN * N_IN)), replace=False).tolist())

    lo_o, hi_o = lo.copy(), hi.copy()
    k = NAMES.index("front_ride_height")
    lo_o[k], hi_o[k] = PARAMS["front_ride_height"]["oor"]
    lhs_o = qmc.LatinHypercube(d=len(NAMES), optimization="random-cd", seed=SEED + 1)
    x_out = qmc.scale(lhs_o.random(N_OUT), lo_o, hi_o)

    rows = []
    for i, x in enumerate(x_in):
        rows.append({"case_id": f"c{i:03d}", "split": "test_in" if i in test_idx else "train",
                     **{n: round(float(v), 2) for n, v in zip(NAMES, x)}})
    for j, x in enumerate(x_out):
        rows.append({"case_id": f"o{j:03d}", "split": "test_out", **{n: round(float(v), 2) for n, v in zip(NAMES, x)}})
    order = rng.permutation(len(rows))
    for r, o in zip(rows, order):
        r["run_order"] = int(o)
    rows.sort(key=lambda r: r["run_order"])
    return rows


def _bounds(out_of_range):
    lo = np.array([PARAMS[n]["train"][0] for n in NAMES])
    hi = np.array([PARAMS[n]["train"][1] for n in NAMES])
    if out_of_range:
        k = NAMES.index("front_ride_height")
        lo[k], hi[k] = PARAMS["front_ride_height"]["oor"]
    return lo, hi


def reserve():
    """Reserve cases, in the order they are used within each pool."""
    rows = []
    for pool, n, seed, prefix in (("in", N_RES_IN, SEED + 2, "r"), ("out", N_RES_OUT, SEED + 3, "q")):
        lhs = qmc.LatinHypercube(d=len(NAMES), optimization="random-cd", seed=seed)
        x = qmc.scale(lhs.random(n), *_bounds(pool == "out"))
        for i, v in enumerate(x):
            rows.append({"use_order": i, "case_id": f"{prefix}{i:03d}", "pool": pool,
                         **{k: round(float(a), 2) for k, a in zip(NAMES, v)}})
    return rows


def write_reserve(path):
    rows = reserve()
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["use_order", "case_id", "pool"] + NAMES)
        w.writeheader()
        w.writerows(rows)
    return rows


def write(path):
    rows = plan()
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["run_order", "case_id", "split"] + NAMES)
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    rows = write(Path(__file__).parent / "design.csv")
    write_reserve(Path(__file__).parent / "reserve.csv")
    from collections import Counter

    print(len(rows), Counter(r["split"] for r in rows))
