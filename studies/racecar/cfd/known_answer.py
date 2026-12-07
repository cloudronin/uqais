# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Step 1 of the 2026-12-06 plan: a case with a published answer, run through the car's CFD setup.

The body is the generic diffuser-equipped bluff body of Senior (2002, PhD thesis, University of
Southampton) and Senior and Zhang (2001, J. Fluids Eng. 123:105-111), tested over a moving
ground. It is scripted here from the published dimensions (sources.md, K-01..K-12); no other
party's CAD or mesh is used.

Same as the car (cfd/case.py, through the same write_case): simpleFoam, k-omega SST, the same
wall functions, schemes, solver settings and relaxation; a half model with a symmetry plane and
forces doubled; a ground moving at the free-stream speed; the same background cell size and
the same refinement levels around the body, under it and in the diffuser (level 5, 10 mm),
on its surface (5-6) and at thin parts (7).
Different, because the experiment is different: the free-stream speed and turbulence intensity
(the tunnel's), the domain (the tunnel's test section, side and roof as slip walls), and the
refinement boxes' positions (placed round this body instead of the car).

Usage (from studies/racecar):
    python -m cfd.known_answer write <case_dir> --hr 0.120 [--iters 3000]
    python -m cfd.known_answer run   <case_dir> --hr 0.120 [--iters 3000]
    python -m cfd.known_answer report <case_dir> [<case_dir> ...]
"""

import argparse
import contextlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from carscript.geometry import _cs, extrude_x, extrude_y, extrude_z
from cfd import case as C

# ----------------------------------------------------------------- published dimensions ---
# metres; K-numbers are rows in sources.md
L = 1.315            # K-01 model length (Senior 2002 §2.2)
D = 0.157            # K-01 half-width d (2d = 0.314 m)
H = 0.326            # K-01 model height
THETA = 17.0         # K-02 diffuser ramp angle, degrees
LD = 0.538           # K-02 diffuser length (horizontal, as dimensioned in Senior Fig. 4b)
R_INLET = 0.0785     # K-02 radius fairing the ramp into the flat underside
NOSE = 0.250         # K-03 nose length: read from Senior Fig. 4(b) (our reading)
R_TOP = 0.050        # K-04 top-corner radius of the cross-section: read from Fig. 4(b) (our reading)
T_PLATE = 0.005      # K-05 side-plate thickness: not published; our choice
TRIM_Y = -0.020      # K-06 half model: body cut 20 mm past the symmetry plane (as D-17 for the car)

U = 20.0             # K-07 tunnel speed (Senior §2.6: Re 1.8e6 on the model length = 20 m/s)
TURB_I = 0.0025      # K-07 free-stream turbulence (Senior §2.6: 0.25 % in the 3.5 x 2.6 m tunnel, 0.2 % in the 2.1 x 1.5 m)
TUNNEL = (2.1, 1.5)  # K-08 test section width x height of the 2.1 m x 1.5 m tunnel (forces measured there)

# K-09 published answer (Senior 2002 §7.5 and App. A.1): h_r/d = 0.764, moving ground, Re 1.8e6
PUBLISHED = {"hr_over_d": 0.764, "CL": 0.983, "CD": 0.314, "CL_unc": 0.028, "CD_unc": 0.0038,
             "Cp_inlet_centreline": -1.529,
             "Senior_RANS": {"CL": 0.878, "CD": 0.311, "model": "Spalart-Allmaras, wall functions, 650k half model"}}
# K-10 pass band, written before any run (gate report, step 1)
BAND = {"CL_rel": 0.15, "CD_rel": 0.20}

N_ARC = 24


def _quarter_ellipse(cx, cy, ax, ay, t0, t1, n=N_ARC):
    t = np.linspace(t0, t1, n)
    return [(cx + ax * math.cos(a), cy + ay * math.sin(a)) for a in t]


def side_outline(hr):
    """(x, z) outline in side view, nose tip at x = 0, underside at z = hr."""
    th = math.radians(THETA)
    xd = L - LD                                   # diffuser inlet
    # fillet of radius R_INLET between the flat underside and the ramp (tangent to both)
    half = th / 2
    tlen = R_INLET * math.tan(half)               # tangent length from the corner
    cx, cz = xd - tlen, R_INLET                   # fillet centre (above the flat)
    fillet = [(cx + R_INLET * math.sin(a), cz - R_INLET * math.cos(a)) for a in np.linspace(0, th, N_ARC)]
    rise = LD * math.tan(th)
    pts = []
    pts += _quarter_ellipse(NOSE, H / 2, NOSE, H / 2, math.pi, 1.5 * math.pi)[:-1]   # lower nose, tip -> underside
    pts += [(NOSE, 0.0)]
    pts += fillet
    pts += [(L, rise), (L, H)]
    pts += [(NOSE, H)]
    pts += _quarter_ellipse(NOSE, H / 2, NOSE, H / 2, 0.5 * math.pi, math.pi)[1:-1]  # upper nose, top -> tip
    return [(x, z + hr) for x, z in pts]


def plan_outline():
    """(x, y) outline in plan view: elliptical nose, straight sides."""
    pts = _quarter_ellipse(NOSE, 0.0, NOSE, D, math.pi, 1.5 * math.pi)                # tip -> right side
    pts += [(L, -D), (L, D)]
    pts += _quarter_ellipse(NOSE, 0.0, NOSE, D, 0.5 * math.pi, math.pi)[:-1]
    return pts


def cross_section(hr):
    """(y, z) section: flat underside and sides, top corners rounded by R_TOP."""
    pts = [(-D, hr), (D, hr)]
    pts += _quarter_ellipse(D - R_TOP, hr + H - R_TOP, R_TOP, R_TOP, 0.0, 0.5 * math.pi)
    pts += _quarter_ellipse(-D + R_TOP, hr + H - R_TOP, R_TOP, R_TOP, 0.5 * math.pi, math.pi)
    return pts


def side_plates(hr, tall=True):
    """K-05: plates on both sides of the diffuser, their lower edge on the underside plane.
    tall: up into the body (for the solid); else only up to just above the ramp (the thin part
    that gets the car's thin-part refinement)."""
    xd = L - LD
    top = (hr + H - 0.05, hr + H - 0.05) if tall else (hr + 0.005, hr + LD * math.tan(math.radians(THETA)) + 0.005)
    prof = [(xd - 0.05, hr), (L, hr), (L, top[1]), (xd - 0.05, top[0])]
    plate = extrude_y(prof, D - T_PLATE, D)
    return plate + plate.mirror([0, 1, 0])


def build_body(hr, half=True):
    big = 1.0
    body = (extrude_y(side_outline(hr), -big, big)
            ^ extrude_z(plan_outline(), hr - 0.1, hr + H + 0.1)
            ^ extrude_x(cross_section(hr), -0.1, L + 0.1))
    body = body + side_plates(hr)
    thin = side_plates(hr, tall=False)
    if half:
        body = body.trim_by_plane([0, 1, 0], TRIM_Y)
        thin = thin.trim_by_plane([0, 1, 0], 0.0)
    return {"body": body, "_fine": thin}


def frontal_area():
    """Full-model frontal area (m^2), the reference area of Senior's coefficients (K-11): the
    mid-body cross-section, which is the largest."""
    return _cs(cross_section(0.0)).area()


# ---------------------------------------------------------------------------- the case ---
def settings(hr):
    """The car's settings with this body's domain and box positions (levels unchanged)."""
    w, h = TUNNEL
    top = hr + H
    return {
        "DOMAIN": {"x": (-4.0, 8.0), "y": (0.0, w / 2), "z": (0.0, h)},       # K-08
        "BOXES": [                                                             # same levels as D-44
            ("wake1", 1, (-1.0, 0.0, 0.0), (5.0, 0.80, 1.0)),
            ("wake2", 2, (-0.6, 0.0, 0.0), (3.5, 0.55, 0.75)),
            ("near3", 3, (-0.3, 0.0, 0.0), (2.4, 0.35, top + 0.20)),
            ("under4", 4, (-0.1, 0.0, 0.0), (1.8, 0.25, hr + 0.25)),
            ("gap5", 5, (-0.05, 0.0, 0.0), (1.45, 0.19, hr + 0.17)),          # gap and diffuser at 10 mm
        ],
        "SURF_LEVELS": {"body": (5, 6)},
        "U_INF": U,
        "TURB_I": TURB_I,
        "LOCATION_IN_MESH": (-3.0123, 0.6123, 0.9123),
        "wheel_centres": lambda: {},
    }


@contextlib.contextmanager
def _patched(values):
    old = {k: getattr(C, k) for k in values}
    try:
        for k, v in values.items():
            setattr(C, k, v)
        yield
    finally:
        for k, v in old.items():
            setattr(C, k, v)


def write(case_dir, hr, h0=C.MESH_LEVELS["coarse"], iters=3000):
    parts = build_body(hr)
    with _patched(settings(hr)):
        meta = C.write_case(case_dir, None, h0, end_iter=iters, parts=parts)
    info = {"hr_m": hr, "hr_over_d": hr / D, "U": U, "TURB_I": TURB_I, "h0": h0, "iters": iters,
            "A_ref_m2": frontal_area(), **meta}
    (Path(case_dir) / "known_answer.json").write_text(json.dumps(info, indent=1))
    return info


def run(case_dir, hr, iters=3000):
    info = write(case_dir, hr, iters=iters)
    t0 = time.time()
    r = subprocess.run(["openfoam", "-c", "./Allrun mesh"], cwd=case_dir)
    if r.returncode:
        raise SystemExit(f"mesh failed ({r.returncode})")
    chk = (Path(case_dir) / "log.checkMesh").read_text()
    print("cells:", _cells(chk), " mesh failures:", "Failed" in chk and chk.count("***"))
    r = subprocess.run(["openfoam", "-c", "./Allrun solve"], cwd=case_dir)
    info["wall_s"] = time.time() - t0
    info["returncode"] = r.returncode
    (Path(case_dir) / "known_answer.json").write_text(json.dumps(info, indent=1))
    return report(case_dir)


def _cells(text):
    for line in text.splitlines():
        if line.strip().startswith("cells:"):
            return int(line.split()[-1])
    return None


def report(case_dir, avg=C.AVG_ITERS):
    case_dir = Path(case_dir)
    info = json.loads((case_dir / "known_answer.json").read_text())
    rows = [[float(v) for v in ln.replace("(", " ").replace(")", " ").split()[:4]]
            for ln in (case_dir / "postProcessing/forcesAll/0/force.dat").read_text().splitlines()
            if ln and not ln.startswith("#")]
    f = np.array(rows)
    w = f[f[:, 0] > f[-1, 0] - avg]
    q = 0.5 * C.RHO * U ** 2
    A = info["A_ref_m2"]
    drag, lift_up = 2 * w[:, 1], 2 * w[:, 3]        # half model -> full model
    out = {
        "hr_over_d": round(info["hr_over_d"], 3),
        "iterations": int(f[-1, 0]),
        "CL_downforce": float(-lift_up.mean() / (q * A)),
        "CD": float(drag.mean() / (q * A)),
        "CL_std": float(lift_up.std() / (q * A)),
        "CD_std": float(drag.std() / (q * A)),
        "A_ref_m2": A,
        "cells": _cells((case_dir / "log.checkMesh").read_text()) if (case_dir / "log.checkMesh").exists() else None,
    }
    st = {}
    sf = case_dir / "stages.txt"
    if sf.exists():
        for ln in sf.read_text().split("\n"):
            if ln.strip():
                t, name = ln.split()
                st[name] = int(t)
        if "mesh_end" in st:
            out["mesh_s"] = st["mesh_end"] - st["mesh_start"]
        if "solve_end" in st:
            out["solve_s"] = st["solve_end"] - st["solve_start"]
    if abs(info["hr_over_d"] - PUBLISHED["hr_over_d"]) < 0.01:
        cl, cd = out["CL_downforce"], out["CD"]
        out["published"] = {"CL": PUBLISHED["CL"], "CD": PUBLISHED["CD"]}
        out["gap_CL_rel"] = cl / PUBLISHED["CL"] - 1
        out["gap_CD_rel"] = cd / PUBLISHED["CD"] - 1
        out["pass_CL"] = abs(out["gap_CL_rel"]) <= BAND["CL_rel"]
        out["pass_CD"] = abs(out["gap_CD_rel"]) <= BAND["CD_rel"]
    (case_dir / "known_answer_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["write", "run", "report"])
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--hr", type=float, default=PUBLISHED["hr_over_d"] * D)
    ap.add_argument("--iters", type=int, default=3000)
    a = ap.parse_args(argv)
    for c in a.cases:
        if a.cmd == "write":
            print(json.dumps(write(c, a.hr, iters=a.iters), indent=1))
        elif a.cmd == "run":
            run(c, a.hr, iters=a.iters)
        else:
            report(c)


if __name__ == "__main__":
    sys.exit(main())
