# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Attribute each car surface face of a solved case to the scripted part it lies on, and sum
full-car downforce and drag per part (gate report, step 3). Usage (from studies/racecar):
    python -m cfd.parts_breakdown <dataset_dir> [<dataset_dir> ...]
Parts are rebuilt from carscript at the nominal parameters, placed in the CFD frame exactly as
build_car places them, and sampled densely; each face goes to the nearest sampled part surface.
Overlapping parts share the union surface only where they coincide, so the split is by the
part whose own surface the face lies on."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from carscript import dims as _dims
from carscript import geometry as g
from carscript.dims import dim, GEOMETRY_FLAGS, NOMINAL
from cfd.breakdown import face_geometry
from cfd.case import RHO
from cfd.speed import case_speed


def sample(man, step=0.006, rng=np.random.default_rng(0)):
    m = man.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].astype(float)
    t = np.asarray(m.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.maximum(1, (area / step**2).astype(int))
    idx = np.repeat(np.arange(len(t)), n)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    s = np.sqrt(r1)
    pts = (1 - s)[:, None] * a[idx] + (s * (1 - r2))[:, None] * b[idx] + (s * r2)[:, None] * c[idx]
    return np.vstack([pts, v])


def parts():
    p = dict(NOMINAL)
    hf, hr = p["front_ride_height"], p["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    place = lambda m: m.rotate([0, -alpha, 0]).translate([0, 0, hf]).scale([1e-3] * 3)  # noqa: E731
    rev_d = _dims.at_least("D")
    if rev_d:
        from carscript import donor_floor as D
        donor = dict(D.DONOR_T17, tail_cut=False)
    out = {
        "nose+chassis (body loft)": g.body_loft(),
        "sidepods": g.sidepods(),
        "floor": D.donor_floor(donor)[0] if rev_d else g.floor_edge_cut(g.floor_solid(p["diffuser_exit_height"])),
        "front wing": g.front_wing(p["fw_flap_angle"]),
        "rear wing + endplates + pylon": g.rear_wing(p["rw_flap_angle"]),
        "airbox / engine cover": g.airbox(),
        "beam wing": g.rw_beam(),
        "mirrors": g.mirrors(),
        "helmet": g.helmet(),
        "halo": g.halo(),
        # surfaces made by cuts belong to no added part: label them by the cutting tool
        "tunnel walls and roof (cut)": D.donor_cavity(donor) if rev_d else g.tunnel_cavity(p["diffuser_exit_height"]),
        "cockpit opening (cut)": g.cockpit_cut(),
        "airbox inlet (cut)": g.airbox_inlet(),
    }
    if not rev_d:
        out["floor edge wing"] = g.floor_edge_wing()
        out["floor fences"] = g.floor_fences(p["diffuser_exit_height"])
    out = {k: place(v) for k, v in out.items()}
    drums, members = g.corner_parts(p, alpha, 0.0)
    out["brake drums"] = drums[0].scale([1e-3] * 3) + drums[1].scale([1e-3] * 3)
    fr = [m for n, m in members if n.startswith("susp_front")]
    rr = [m for n, m in members if n.startswith("susp_rear")]
    out["front suspension"] = sum(fr[1:], fr[0]).scale([1e-3] * 3)
    out["rear suspension"] = sum(rr[1:], rr[0]).scale([1e-3] * 3)
    return out


BY_X = False


def use_case_shape(case, rev=None):
    """Set the script to the shape a finished case was built with, and return a key for it.
    rev: the revision, when summary.json lacks it; else summary.json's; else UNRECORDED_REVISION."""
    sj = Path(case) / "summary.json"
    meta = json.loads(sj.read_text()) if sj.exists() else {}
    _dims.SHAPE_REVISION = rev or meta.get("shape_revision") or _dims.UNRECORDED_REVISION
    # and its geometry flags (D-103, D-104); cases written before they existed had all three off
    flags = meta.get("geometry_flags", {k: False for k in GEOMETRY_FLAGS}) if sj.exists() else {}
    for k, v in flags.items():
        _dims.DIMS[k] = (v, _dims.DIMS[k][1])
    return _dims.SHAPE_REVISION, tuple(_dims.dim(k) for k in GEOMETRY_FLAGS)


def main(cases):
    built = {}
    for case in cases:
        key = use_case_shape(case)
        q = 0.5 * RHO * case_speed(case)**2
        if key not in built:
            P = parts()
            names = list(P)
            pts, lab = [], []
            for i, k in enumerate(names):
                s = sample(P[k])
                pts.append(s)
                lab.append(np.full(len(s), i))
            built[key] = (names, cKDTree(np.vstack(pts)), np.concatenate(lab))
        names, tree, lab = built[key]
        d = dict(np.load(Path(case) / "surface.npz"))
        mean = "pMean" in d and "wallShearStressMean" in d
        if mean:   # averaged fields (--avg): use them
            d["p"], d["wallShearStress"] = d["pMean"], d["wallShearStressMean"]
        av, c = face_geometry(d["points"].astype(float), d["face_sizes"], d["face_conn"])
        # OpenFOAM's wallShearStress is the stress the wall exerts on the fluid (it points against the
        # near-wall flow), so the viscous force on the body is -tau dA. Checked against forcesAll, 2026-12-06.
        f = (d["p"][:, None] * av - d["wallShearStress"] * np.linalg.norm(av, axis=1)[:, None]) * RHO * 2
        # wheels (tyres) are separate patches in the CFD; anything inside the tyre envelope that is
        # not a drum or member counts as tyre
        dist, j = tree.query(c)
        L = np.array(names + ["tyres"], dtype=object)[np.where(dist < 0.03, lab[j], len(names))]
        x, y, z = c.T
        tyre = ((np.abs(x) < 0.37) | (np.abs(x - 3.6) < 0.37)) & (y > 0.53) & (z < 0.73) & (dist > 0.004)
        L[tyre] = "tyres"
        nz = -av[:, 2] / np.linalg.norm(av, axis=1)
        print(f"== {case}  revision {_dims.SHAPE_REVISION} {dict(zip(GEOMETRY_FLAGS, key[1]))}, {'mean fields' if mean else 'last iteration'} "
              f"(full car, N; downforce positive; CLA = N / {q:.0f} Pa)")
        print(f"{'part':32s} {'downforce':>9s} {'up-facing':>9s} {'down-facing':>11s} {'side':>7s} {'drag':>7s} {'faces':>7s} {'far>3cm':>7s}")
        rows = []
        for k in names + ["tyres"]:
            m = L == k
            df = -f[m, 2]
            rows.append((k, df.sum(), df[nz[m] > 0.3].sum(), df[nz[m] < -0.3].sum(),
                         df[np.abs(nz[m]) <= 0.3].sum(), f[m, 0].sum(), m.sum(), (m & (dist > 0.03)).sum()))
        for r in rows:
            print(f"{r[0]:32s} {r[1]:9.0f} {r[2]:9.0f} {r[3]:11.0f} {r[4]:7.0f} {r[5]:7.0f} {r[6]:7d} {r[7]:7d}")
        print(f"{'total':32s} {-f[:, 2].sum():9.0f} {'':9s} {'':11s} {'':7s} {f[:, 0].sum():7.0f}")
        if BY_X:   # --by-x: the floor's downforce (all its faces, and the down-facing ones) in 0.5 m bins of X
            m = L == "floor"
            print("floor by X (m): downforce all faces / down-facing faces, N")
            for lo in np.arange(-0.5, 4.5, 0.5):
                k = m & (x >= lo) & (x < lo + 0.5)
                print(f"  x {lo:4.1f} to {lo + 0.5:3.1f}  {-f[k, 2].sum():7.0f}  {-f[k & (nz < -0.3), 2].sum():7.0f}")
            for nm, k in (("front half, x < 1.8", m & (x < 1.8)), ("rear half, x >= 1.8", m & (x >= 1.8))):
                print(f"  {nm:20s}  {-f[k, 2].sum():7.0f}  {-f[k & (nz < -0.3), 2].sum():7.0f}")


if __name__ == "__main__":
    BY_X = "--by-x" in sys.argv
    main([a for a in sys.argv[1:] if a != "--by-x"])
