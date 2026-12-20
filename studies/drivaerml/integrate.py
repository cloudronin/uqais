"""Integrate drag and lift from a DrivAerML boundary file, and run the integration control.

The integration control (spec E3) integrates the dataset's own surface fields with this code and
compares the result with the dataset's reported coefficients, per car. `predict.py` uses the same
`coefficients()` on predicted fields, so model error and integration gap come from one code path.

    python studies/drivaerml/integrate.py <data-dir> <ids-file> [--out integration_control.jsonl]

<data-dir> is the folder fetch.sh wrote. Needs numpy and pyvista (vtk).

Conventions (DrivAerML paper, arXiv 2408.11969, Table 3, and OpenFOAM's force definitions):
- Pressure `pMeanTrim` is kinematic (p / rho), so rho = 1. U = 38.889 m/s.
- Each polygon's area vector is the Newell sum over its vertices, in the file's vertex order. In
  OpenFOAM order it points out of the fluid, into the car. The dataset's own cell areas
  (`boundary_cell_area_N.npy`) use the same formula, and the script checks they agree.
- Pressure force on the car: sum(p * S). Shear force: -sum(tau * |S|), because OpenFOAM's
  wallShearStress is -(n . R) with n out of the fluid.
- Cd uses A = 2.17 m^2 (force_mom_constref); Cd with each car's own area (force_mom) is reported too.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import sys

import numpy as np

U_INF = 38.889
RHO = 1.0
A_CONST = 2.17
DRAG, LIFT = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])


def polygons(mesh):
    """Return (connectivity, offsets) of the mesh's polygons as numpy arrays."""
    from vtkmodules.util.numpy_support import vtk_to_numpy
    polys = mesh.GetPolys()
    return (vtk_to_numpy(polys.GetConnectivityArray()).astype(np.int64),
            vtk_to_numpy(polys.GetOffsetsArray()).astype(np.int64))


def area_vectors(mesh, chunk=2_000_000):
    """Newell area vector of every polygon, in float64, in cell order."""
    pts = np.asarray(mesh.points, dtype=np.float64)
    conn, off = polygons(mesh)
    n = len(off) - 1
    out = np.empty((n, 3))
    for c0 in range(0, n, chunk):
        c1 = min(n, c0 + chunk)
        a, b = off[c0], off[c1]
        idx = conn[a:b]
        nxt = np.roll(idx, -1)
        # The last vertex of each polygon wraps to its first vertex, not the next polygon's.
        starts = off[c0:c1] - a
        ends = off[c0 + 1:c1 + 1] - a - 1
        nxt[ends] = idx[starts]
        p, q = pts[idx], pts[nxt]
        centre = np.repeat(np.add.reduceat(p, starts) / np.diff(off[c0:c1 + 1])[:, None],
                           np.diff(off[c0:c1 + 1]), axis=0)
        out[c0:c1] = 0.5 * np.add.reduceat(np.cross(p - centre, q - centre), starts)
    return out


def coefficients(S, p, tau, a_ref):
    """Cd and Cl, with pressure and shear parts, for kinematic pressure p and wall shear tau."""
    mag = np.linalg.norm(S, axis=1)
    f_p = (p[:, None] * S).sum(axis=0)
    f_v = -(tau * mag[:, None]).sum(axis=0)
    q = 0.5 * RHO * U_INF ** 2 * a_ref
    return {"cd": float((f_p + f_v) @ DRAG / q), "cd_pressure": float(f_p @ DRAG / q),
            "cd_shear": float(f_v @ DRAG / q), "cl": float((f_p + f_v) @ LIFT / q)}


def read_coeffs(path):
    row = next(csv.DictReader(open(path), skipinitialspace=True))
    return {k.strip().lower(): float(v) for k, v in row.items()}


def control(data, run):
    import pyvista as pv
    n = run.replace("run_", "")
    folder = data / f"run_{n}"
    vtp = folder / f"boundary_{n}.vtp"
    mesh = pv.read(vtp)
    S = area_vectors(mesh)
    mag = np.linalg.norm(S, axis=1)
    native = np.load(folder / f"boundary_cell_area_{n}.npy").astype(np.float64)
    rel_area = float(np.max(np.abs(mag - native) / np.maximum(native, 1e-30)))
    p = np.asarray(mesh.cell_data["pMeanTrim"], dtype=np.float64)
    tau = np.asarray(mesh.cell_data["wallShearStressMeanTrim"], dtype=np.float64)
    geo = next(csv.DictReader(open(folder / f"geo_ref_{n}.csv")))
    a_car = float(geo["aRef"])
    const = coefficients(S, p, tau, A_CONST)
    own = coefficients(S, p, tau, a_car)
    ref_c = read_coeffs(folder / f"force_mom_constref_{n}.csv")
    ref_o = read_coeffs(folder / f"force_mom_{n}.csv")
    return {
        "run": f"run_{n}",
        "boundary_sha256": hashlib.sha256(vtp.read_bytes()).hexdigest(),
        "cells": int(mesh.n_cells),
        "area_m2": float(mag.sum()),
        "max_rel_area_diff_vs_dataset": rel_area,
        "net_area_vector_m2": [float(x) for x in S.sum(axis=0)],
        "constref": {"a_ref": A_CONST, "integrated": const, "reported_cd": ref_c["cd"], "reported_cl": ref_c["cl"],
                     "gap_cd_counts": round(1000 * (const["cd"] - ref_c["cd"]), 3),
                     "gap_cd_pct": round(100 * (const["cd"] - ref_c["cd"]) / ref_c["cd"], 4)},
        "own_area": {"a_ref": a_car, "integrated": own, "reported_cd": ref_o["cd"],
                     "gap_cd_counts": round(1000 * (own["cd"] - ref_o["cd"]), 3)},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=pathlib.Path)
    ap.add_argument("ids", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    args = ap.parse_args()
    rows = []
    for line in args.ids.read_text().split():
        r = control(args.data, line.strip())
        rows.append(r)
        c = r["constref"]
        print(f"{r['run']}: integrated Cd {c['integrated']['cd']:.5f} (pressure {c['integrated']['cd_pressure']:.5f},"
              f" shear {c['integrated']['cd_shear']:.5f}) vs reported {c['reported_cd']:.5f}:"
              f" gap {c['gap_cd_counts']:+.2f} counts ({c['gap_cd_pct']:+.3f}%);"
              f" Cl {c['integrated']['cl']:.5f} vs {c['reported_cl']:.5f};"
              f" area {r['area_m2']:.4f} m2, max area diff vs dataset {r['max_rel_area_diff_vs_dataset']:.2e}")
    gaps = [abs(r["constref"]["gap_cd_counts"]) for r in rows]
    print(f"median |gap| {float(np.median(gaps)):.2f} counts over {len(rows)} cars")
    if args.out:
        args.out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
