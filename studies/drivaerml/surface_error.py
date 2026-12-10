"""Relative L2 error of predicted surface pressure and wall shear, per car, from the files test.py wrote.

    python studies/drivaerml/surface_error.py --predicted <dir> [<dir> ...] --split split.json \
        --set in_range --out surface_error.jsonl [--summary surface_error_summary.json]

Added 2026-12-10 for the DrivAerML post, approved by Vishnu (about 5-10 minutes of host time). It reads the
VTP files NVIDIA's test.py wrote during scoring (boundary_<n>_predicted.vtp). Each file holds the dataset's
own fields (pMeanTrim, wallShearStressMeanTrim) and the prediction (pMeanTrimPred,
wallShearStressMeanTrimPred) on every surface cell. It uses no GPU and runs no model. It reads the
predictions after the checkpoint was fixed and drag was scored, so it cannot change either.

Metric, per car, over all surface cells:
  rel_l2 = sqrt(sum (pred - true)^2) / sqrt(sum true^2)
- unweighted: every cell counts the same (the common form in surrogate-model papers);
- area-weighted: each cell's squared term is multiplied by its area.
Wall shear is the 3-component vector: the sums run over all cells and all three components. The x
component (the drag direction) is also reported alone. The set's mean and median over cars are in the summary.
Whether this matches a given paper's definition exactly must be checked against that paper.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integrate  # noqa: E402


def rel_l2(pred, true, w=None):
    d2 = (pred - true) ** 2
    t2 = true ** 2
    if d2.ndim == 2:
        d2, t2 = d2.sum(axis=1), t2.sum(axis=1)
    if w is not None:
        d2, t2 = d2 * w, t2 * w
    return float(np.sqrt(d2.sum()) / np.sqrt(t2.sum()))


def car_errors(path):
    import pyvista as pv
    mesh = pv.read(path)
    f = lambda name: np.asarray(mesh.cell_data[name], dtype=np.float64)
    p, pp = f("pMeanTrim"), f("pMeanTrimPred")
    t, tp = f("wallShearStressMeanTrim"), f("wallShearStressMeanTrimPred")
    area = np.linalg.norm(integrate.area_vectors(mesh), axis=1)
    return {
        "cells": int(mesh.n_cells),
        "pressure_rel_l2": rel_l2(pp, p), "pressure_rel_l2_area_weighted": rel_l2(pp, p, area),
        "wall_shear_rel_l2": rel_l2(tp, t), "wall_shear_rel_l2_area_weighted": rel_l2(tp, t, area),
        "wall_shear_x_rel_l2": rel_l2(tp[:, 0], t[:, 0]),
        "wall_shear_x_rel_l2_area_weighted": rel_l2(tp[:, 0], t[:, 0], area),
    }


def summarize(rows, keys):
    out = {}
    for k in keys:
        v = np.array([r[k] for r in rows])
        out[k] = {"mean": float(v.mean()), "median": float(np.median(v)), "max": float(v.max()),
                  "max_run": rows[int(v.argmax())]["run"]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predicted", type=pathlib.Path, nargs="+", required=True,
                    help="folders holding boundary_<n>_predicted.vtp (searched recursively)")
    ap.add_argument("--split", type=pathlib.Path, required=True)
    ap.add_argument("--set", default="in_range", help="which list in split.json to score")
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--summary", type=pathlib.Path)
    a = ap.parse_args()

    runs = json.loads(a.split.read_text())[a.set]
    found = {}
    for d in a.predicted:
        for p in d.rglob("boundary_*_predicted.vtp"):
            found["run_" + p.name.split("_")[1]] = p
    missing = [r for r in runs if r not in found]
    if missing:
        sys.exit(f"no predicted file for {len(missing)} of {len(runs)} cars in {a.set}: {missing[:5]}")
    rows = []
    for r in runs:
        rows.append({"run": r, "set": a.set, **car_errors(found[r]), "file": str(found[r])})
        print(f"{r}: pressure {rows[-1]['pressure_rel_l2']:.4f}, wall shear {rows[-1]['wall_shear_rel_l2']:.4f}",
              flush=True)
    a.out.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    keys = [k for k in rows[0] if k.endswith("rel_l2") or k.endswith("_area_weighted")]
    summary = {"set": a.set, "cars": len(rows), "metric": __doc__.split("Metric, per car")[1].split("Whether")[0].strip(),
               **summarize(rows, keys)}
    if a.summary:
        a.summary.write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
