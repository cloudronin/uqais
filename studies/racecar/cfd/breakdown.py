# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Where the forces come from: integrate surface pressure and shear over regions of the car.

Reads a case's kept surface.npz (kinematic p and wall shear stress per face, half car) and
reports full-car drag and downforce (newtons) per region. Regions are boxes in the CFD frame
(metres; front axle x=0, rear axle x=3.6, ground z=0):

  front_wing   x < -0.30 and z < 0.48
  rear_wing    x > 3.70 and z > 0.52
  wheels       faces within the tyre envelopes
  floor_under  everything else whose outward normal points down (seen from below)
  body_upper   everything else (seen from above or the side)
"""

import json
import sys
from pathlib import Path

import numpy as np

from cfd.case import RHO
from cfd.speed import case_speed


def face_geometry(points, sizes, conn):
    offs = np.concatenate([[0], np.cumsum(sizes)])
    area_vec = np.zeros((len(sizes), 3))
    cent = np.zeros((len(sizes), 3))
    for i in range(len(sizes)):
        p = points[conn[offs[i]:offs[i + 1]]]
        c = p.mean(0)
        a = np.zeros(3)
        for k in range(len(p)):
            a += 0.5 * np.cross(p[k] - c, p[(k + 1) % len(p)] - c)
        area_vec[i], cent[i] = a, c
    return area_vec, cent


def regions(cent, area_vec):
    x, y, z = cent.T
    r = np.full(len(cent), "body_upper", dtype=object)
    # tyre boxes start 12.5 / 15 mm inboard of the tyres' inner faces (640 / 545 mm; D-104 track: 617.5 / 530)
    yf, yr = (0.605, 0.515) if TRACK_D104 else (0.63, 0.53)
    in_front_tyre = (np.abs(x - 0.0) < 0.37) & (y > yf) & (z < 0.73)
    in_rear_tyre = (np.abs(x - 3.6) < 0.37) & (y > yr) & (z < 0.73)
    r[(area_vec[:, 2] < 0)] = "floor_under"
    r[(x < -0.30) & (z < 0.48)] = "front_wing"
    r[(x > 3.70) & (z > 0.52)] = "rear_wing"
    r[in_front_tyre | in_rear_tyre] = "wheels"
    return r


TRACK_D104 = False


def breakdown(data_dir, mean=False):
    """mean=True uses the averaged fields (pMean, wallShearStressMean). The tyre boxes follow the case's
    own track (summary.json geometry_flags.d104_track; cases before D-104 have none: Y 1000 faces)."""
    global TRACK_D104
    sj = Path(data_dir) / "summary.json"
    TRACK_D104 = bool(json.loads(sj.read_text()).get("geometry_flags", {}).get("d104_track")) if sj.exists() else False
    d = dict(np.load(Path(data_dir) / "surface.npz"))
    if mean:
        d["p"], d["wallShearStress"] = d["pMean"], d["wallShearStressMean"]
    av, cent = face_geometry(d["points"].astype(float), d["face_sizes"], d["face_conn"])
    # force on the body from the fluid: -p n dA - tau dA (kinematic), times rho; x2 for the full car.
    # OpenFOAM's surface normals point out of the fluid domain, i.e. into the solid.
    # OpenFOAM's wallShearStress is the stress the wall exerts on the fluid (it points against the
    # near-wall flow), so the viscous force on the body is -tau dA. Checked against forcesAll, 2026-12-06.
    f = (d["p"][:, None] * av - d["wallShearStress"] * np.linalg.norm(av, axis=1)[:, None]) * RHO * 2.0
    reg = regions(cent, -av)  # outward normal of the solid = -(OpenFOAM patch normal)
    out = {}
    for name in ("front_wing", "rear_wing", "floor_under", "body_upper", "wheels"):
        m = reg == name
        out[name] = {"drag_N": float(f[m, 0].sum()), "downforce_N": float(-f[m, 2].sum()),
                     "faces": int(m.sum())}
    out["total"] = {"drag_N": float(f[:, 0].sum()), "downforce_N": float(-f[:, 2].sum())}
    q = 0.5 * RHO * case_speed(data_dir)**2
    for v in out.values():
        v["CLA_m2"] = v["downforce_N"] / q
        v["CDA_m2"] = v["drag_N"] / q
    return out


if __name__ == "__main__":
    print(json.dumps(breakdown(sys.argv[1], mean="--mean" in sys.argv), indent=1))
