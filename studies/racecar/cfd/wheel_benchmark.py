# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The wheel layer (wheel-layer.md): Fackrell and Harvey's A2 wheel alone, run through the car's
CFD setup and graded against the measured centreline pressures and wake (the pass band, W0).

The wheel is scripted from published dimensions (sources.md D-88, L-W3 after McManus and Zhang);
no other party's CAD or mesh is used. It is a test piece: the car's tyre stays D-03..D-06.

W1 (`--variant w1`) copies the car's tyre treatment, scaled by the wheel's size (D-89): sunk by
1.11 % of the diameter, no step, the car's refinement levels at h0 scaled, wall functions. W2
variants change one thing each (VARIANTS below; each written up in wheel-layer.md before it runs).

Usage (from studies/racecar):
    python -m cfd.wheel_benchmark write  <case_dir> [--variant w1]
    python -m cfd.wheel_benchmark run    <case_dir> [--variant w1]
    python -m cfd.wheel_benchmark report <case_dir>
"""

import argparse
import contextlib
import glob
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from manifold3d import Manifold

from carscript.geometry import SEG, _cs
from cfd import case as C
from cfd.breakdown import face_geometry
from cfd.vtkio import read_polydata

# ----------------------------------------------------------- published dimensions (D-88) ---
D = 0.416            # L-W3 Fig. 6.1a / 6.3a (L-W4: 16.375 in = 415.9 mm)
R = D / 2
W = 0.191            # width, L-W3 Fig. 6.1a / 6.3a
R_LIP = 0.158        # hub recess opening radius, L-W3 Fig. 6.3a
FLAT = 0.010         # flat face between the lip and the shoulder, L-W3 Fig. 6.3a
R_SH = R - R_LIP - FLAT   # 0.040: shoulder radius, derived from the labelled dimensions
CONE_DEG = 55.0      # hub cone to the disc plane, L-W3 Fig. 6.3a
DISC_IN = 0.0865     # our choice: both disc faces this far in (published 0.080 and 0.093)
STRAIGHT = 0.0275    # our choice with DISC_IN: straight part of the recess before the cone
N_SH = 16            # points on each shoulder arc

# ------------------------------------------------------------- the experiment (L-W2..4) ---
U = 18.6             # m/s (61 ft/s)
TURB_I = 0.002       # L-W2 §2.1.1
TUNNEL_H = 2.93 * D  # L-W3 Table 6.5, "original"
TUNNEL_W = 3.66 * D

# ---------------------------------------------------------- measured values and the band ---
THETA_CHECK = (0, 45, 120, 150, 180, 210, 240, 270, 330)
CP_MEASURED = (0.97, 0.58, -0.40, -0.40, -0.37, -0.37, -0.49, -0.44, 0.38)   # L-W2 Fig. 5, our reading
BAND = {"P1_peak": (1.8, 3.0), "P2_mad": 0.15, "P2_base": (-0.55, -0.30),
        "P3_CD": (0.45, 0.70), "P3_CL": (0.15, 0.45),
        "P4_top": (1.04, 1.16), "P5_z02": (0.53, 0.65), "P5_z01": (0.64, 0.78)}
WAKE_X = (0.104, 0.35, 0.52)    # planes, x/d behind the axle (L-W2 Fig. 6)

# ------------------------------------------------------------------- the car's treatment ---
K = D / 0.720        # the car's tyre diameter is 720 mm (D-03)
CAR_SINK = 0.008     # D-06

WALL_TRIAL_W2D, WALL_LAYERS_W2D = "s1", 8      # the step trial that passed the mesh gate (wheel-layer.md)
VARIANTS = {
    # W1: the car's tyre treatment, scaled (D-89)
    "w1": {"sink": CAR_SINK * K, "step": 0.0, "surf": (4, 5), "contact_level": 5, "layers": 0},
    # W2a: W1 plus a level-7 box (1.45 mm) in the wedge ahead of and behind the contact patch,
    # where the gap under the tread is below 15 mm (x +-0.08 m), across the tread and 10 mm beyond
    "w2a": {"sink": CAR_SINK * K, "step": 0.0, "surf": (4, 5), "contact_level": 5, "layers": 0,
            "wedge": (7, 0.08, 0.015, 0.010)},
    # W2b: W2a with L-W2's step (0.005 d = 2.08 mm, the height at and below which L-W3 found the
    # forces settle) in place of the car's 4.6 mm sink: the wheel touches the ground and stands on
    # a plinth whose outline is its own section at z = step (D-93)
    "w2b": {"sink": 0.0, "step": 0.005 * D, "surf": (4, 5), "contact_level": 5, "layers": 0,
            "wedge": (7, 0.08, 0.015, 0.010)},
    # W2c: W2a (the kept base, sink and wedge cells) with the wheel's wall resolved instead of wall
    # functions: 16 prism layers from 0.025 mm at ratio 1.3 (a 5.5 mm stack, last layer 1.28 mm)
    # and low-Re wall conditions on the wheel (D-95). The ground keeps wall functions
    "w2c": {"sink": CAR_SINK * K, "step": 0.0, "surf": (4, 5), "contact_level": 5, "layers": 0,
            "wedge": (7, 0.08, 0.015, 0.010), "wall": (16, 2.5e-5, 1.3)},
    # W2d: W2b (L-W2's 2.08 mm step, D-93) with the wheel's wall resolved as in W2c (low-Re
    # conditions on the wheel, D-95), meshed by cfMesh (D-96) with the settings of mesh-only trial
    # WALL_TRIAL_W2D, the trial that passed the mesh gate (wheel-layer.md, W2d pre-run)
    "w2d": {"sink": 0.0, "step": 0.005 * D, "surf": (4, 5), "contact_level": 5, "layers": 0,
            "wedge": (7, 0.08, 0.015, 0.010), "wall": (WALL_LAYERS_W2D, 2.5e-5, 1.3), "mesher": "cfmesh"},
}


def profile():
    """Half cross-section (r, a): r from the axis, a along the axle from the mid-plane, the whole
    width (a from -W/2 to W/2), counter-clockwise, for Manifold.revolve (r -> radius, a -> axis)."""
    h = W / 2
    c_r = R - R_SH                      # shoulder arc centre radius (0.168)
    c_a = h - R_SH                      # shoulder arc centre axial position
    cone_dr = (DISC_IN - STRAIGHT) / math.tan(math.radians(CONE_DEG))
    r_in = R_LIP - cone_dr              # where the cone meets the disc
    t = DISC_IN                         # disc face, measured in from the outer face
    pts = [(0.0, -(h - t)), (r_in, -(h - t)), (R_LIP, -(h - STRAIGHT)), (R_LIP, -h), (c_r, -h)]
    pts += [(c_r + R_SH * math.cos(a), -c_a + R_SH * math.sin(a)) for a in np.linspace(-math.pi / 2, 0, N_SH)][1:]
    pts += [(c_r + R_SH * math.cos(a), c_a + R_SH * math.sin(a)) for a in np.linspace(0, math.pi / 2, N_SH)][:-1]
    pts += [(c_r, h), (R_LIP, h), (R_LIP, h - STRAIGHT), (r_in, h - t), (0.0, h - t)]
    return pts


def wheel_solid(sink, step=0.0):
    """The wheel in the case frame: axle along y, mid-plane y = 0, axle at x = 0, ground z = 0.
    sink: how far the round wheel would pass below the ground (the car's method, no step).
    step > 0: L-W2's method instead (§2, Fig. 3d): lower the wheel by `step`, take its footprint on
    the ground, raise it back, and extrude that footprint up to the wheel. Here: the wheel tangent
    to the ground and a vertical-sided plinth z 0..step whose outline is the wheel's section at
    z = step."""
    solid = Manifold.revolve(_cs(profile()), SEG)       # axis +z, a -> z
    solid = solid.rotate([90, 0, 0])                    # axis -> y; a -> -y (symmetric anyway)
    if step > 0:
        zc = R
        w = solid.translate([0, 0, zc])
        foot = w.trim_by_plane([0, 0, -1], -step).project()   # outline of the wheel below z = step
        plinth = Manifold.extrude(foot, step)                  # z 0..step
        return w + plinth, zc
    zc = R - sink
    return solid.translate([0, 0, zc]), zc


def frontal_area():
    """Projected frontal area of the full wheel (m^2): D x W less the four shoulder corners."""
    return D * W - 4 * (1 - math.pi / 4) * R_SH ** 2


def settings(v, avg_start):
    h0 = C.MESH_LEVELS["coarse"] * K
    s0, s1 = v["surf"]
    lv = v["contact_level"]
    hw = W / 2
    return {
        "DOMAIN": {"x": (-5 * D, 15 * D), "y": (0.0, TUNNEL_W / 2), "z": (0.0, TUNNEL_H)},
        "BOXES": [
            ("wake1", 1, (-2.0 * D, 0.0, 0.0), (8.0 * D, 0.9 * D, 1.7 * D)),
            ("wake2", 2, (-1.2 * D, 0.0, 0.0), (5.0 * D, 0.7 * D, 1.4 * D)),
            ("near3", 3, (-0.8 * D, 0.0, 0.0), (2.5 * D, 0.55 * D, 1.25 * D)),
            # the car's contactF5 relative to its tyre (x -0.30..0.45, 40 mm either side, z < 0.08), scaled
            ("contact", lv, (-0.30 * K, 0.0, 0.0), (0.45 * K, hw + 0.04 * K, 0.08 * K)),
        ] + ([("wedge", v["wedge"][0], (-v["wedge"][1], 0.0, 0.0), (v["wedge"][1], hw + v["wedge"][3], v["wedge"][2]))]
             if v.get("wedge") else []),
        "SURF_LEVELS": {"wheel_front": (s0, s1)},
        "FEATURE_LEVEL": s1,
        "U_INF": U,
        "TURB_I": TURB_I,
        "LOCATION_IN_MESH": (-1.5123, 0.5123, 0.9123),
        "FIELD_AVG_START": avg_start,
        "GROUND_LAYERS": v["layers"],
        "WALL_LAYERS": {"wheel_front": v["wall"][0]} if v.get("wall") else {},
        "WALL_FIRST_LAYER": v["wall"][1] if v.get("wall") else None,
        "WALL_EXPANSION": v["wall"][2] if v.get("wall") else None,
        "LOW_RE_PATCHES": ("wheel_front",) if v.get("wall") else (),
    }, h0


@contextlib.contextmanager
def _patched(values):
    old = {k: getattr(C, k) for k in values}
    try:
        for k, val in values.items():
            setattr(C, k, val)
        yield
    finally:
        for k, val in old.items():
            setattr(C, k, val)


def write_planes(case):
    surf = "\n".join(
        f"    wx{int(round(x * 1000)):03d} {{ type cuttingPlane; point ({x * D} 0 0); normal (1 0 0); "
        f"interpolate false; bounds ({x * D - 0.05} 0 0) ({x * D + 0.05} {D} {1.4 * D}); }}" for x in WAKE_X)
    surf += f"\n    ymid {{ type cuttingPlane; point (0 0.0005 0); normal (0 1 0); interpolate false; bounds ({-D} 0 0) ({3 * D} 0.01 {1.5 * D}); }}"
    (Path(case) / "system/wheelPlanes").write_text(f"""FoamFile {{ version 2.0; format ascii; class dictionary; object wheelPlanes; }}
functions {{ wheelPlanes {{
type surfaces; libs (sampling);
surfaceFormat vtk;
formatOptions {{ vtk {{ format binary; legacy true; }} }}
fields (p pTotal U pMean pTotalMean UMean);
surfaces
{{
{surf}
}}
}}}}
""")


def write(case_dir, variant="w1", iters=3000, avg=1000):
    v = VARIANTS[variant]
    solid, zc = wheel_solid(v["sink"], v["step"])
    half = solid.trim_by_plane([0, 1, 0], -0.02)        # half model, cut 20 mm past the plane (D-17)
    parts = {"wheel_front": half}
    st, h0 = settings(v, iters - avg + 1)
    st["wheel_centres"] = lambda: {"wheel_front": (0.0, zc)}
    with _patched(st):
        meta = C.write_case(case_dir, None, h0, end_iter=iters, parts=parts)
    write_planes(case_dir)
    info = {"variant": variant, "treatment": v, "zc_m": zc, "D": D, "W": W, "U": U, "h0": h0, "iters": iters,
            "avg_iters": avg, "A_ref_m2": frontal_area(), "omega": U / zc, **meta}
    (Path(case_dir) / "wheel.json").write_text(json.dumps(info, indent=1))
    return info


def run(case_dir, variant="w1", iters=3000, avg=1000):
    case_dir = Path(case_dir)
    info = write(case_dir, variant, iters, avg)
    t0 = time.time()
    from cfd.run_case import MemSampler   # summed RSS of the OpenFOAM processes, as for the car
    mem = MemSampler()
    mem.start()
    phases = ("mesh", "solve")
    if VARIANTS[variant].get("mesher") == "cfmesh":
        from cfd.wheel_cfmesh_trials import mesh_case
        ok, rec = mesh_case(case_dir, VARIANTS[variant])
        info["cfmesh"] = rec
        (case_dir / "wheel.json").write_text(json.dumps(info, indent=1))
        if not ok:
            mem.stop_flag = True
            raise SystemExit(f"cfMesh mesh failed the gate: {rec['gate_reject']}, cover {rec['cover'] and rec['cover']['all']}")
        phases = ("solve",)
    for phase in phases:
        r = subprocess.run(["openfoam", "-c", f"./Allrun {phase}"], cwd=case_dir)
        if r.returncode:
            raise SystemExit(f"{phase} failed ({r.returncode})")
    mem.stop_flag = True
    info["peak_rss_MB"] = round(mem.peak, 1)
    subprocess.run(["openfoam", "-c", f"mpirun -np {C.N_PROCS} postProcess -parallel -latestTime "
                    f"-fields '(p pTotal U pMean pTotalMean UMean)' -dict system/wheelPlanes > log.wheelPlanes 2>&1"],
                   cwd=case_dir)
    info["wall_s"] = time.time() - t0
    (case_dir / "wheel.json").write_text(json.dumps(info, indent=1))
    return report(case_dir)


# ---------------------------------------------------------------------------- grading ---
def _surface(case_dir, name):
    fs = sorted(glob.glob(str(case_dir / f"postProcessing/*/*/{name}.vtk")), key=lambda f: float(Path(f).parent.name))
    if not fs:
        return None
    m = read_polydata(fs[-1])
    sizes = np.array([len(c) for c in m["faces"]])
    av, cen = face_geometry(m["points"].astype(float), sizes, np.concatenate(m["faces"]))
    return m["cell_data"], av, cen


def centreline(case_dir, zc, band=0.004):
    """Cp on the wheel's tread faces nearest the mid-plane, by theta (0 front, 90 contact,
    180 rear, 270 top). Mean field if present."""
    s = _surface(case_dir, "car")
    if s is None:
        return None
    d, av, cen = s
    p = d["pMean"] if "pMean" in d else d["p"]
    r = np.hypot(cen[:, 0], cen[:, 2] - zc)
    sel = (np.abs(cen[:, 1]) < band) & (r > R - 0.006)
    th = np.degrees(np.arctan2(zc - cen[sel, 2], -cen[sel, 0])) % 360
    o = np.argsort(th)
    return th[o], p[sel][o] / (0.5 * U ** 2)


def wake_edge(case_dir, xd, level=0.9):
    """Top (z/d) of the Cp0 < level region and its half-width (y/d) at z/d = 0.1 and 0.2."""
    s = _surface(case_dir, f"wx{int(round(xd * 1000)):03d}")
    if s is None:
        return None
    d, av, cen = s
    p0 = (d["pTotalMean"] if "pTotalMean" in d else d["pTotal"]) / (0.5 * U ** 2)
    # The contour is found on a fine grid by linear interpolation between face centres, so the
    # result does not depend on where the cut faces happen to sit (the first version took face
    # centres within 0.012 d of each height and found none at z/d 0.2 in 23 mm cells).
    from scipy.interpolate import LinearNDInterpolator
    y, z = cen[:, 1] / D, cen[:, 2] / D
    gy, gz = np.meshgrid(np.arange(0.0, 1.0, 0.002), np.arange(0.0, 1.4, 0.002))
    g = LinearNDInterpolator(np.c_[y, z], p0)(gy, gz)
    wake = np.nan_to_num(g, nan=1.0) < level
    out = {"top_z_over_d": float(gz[wake].max()) if wake.any() else None}
    for zz in (0.1, 0.2):
        row = wake[int(round(zz / 0.002))]
        out[f"half_width_y_over_d_at_z{zz}"] = float(gy[0][row].max()) if row.any() else None
    return out


def _forces(case_dir, n=1000, batches=4):
    f = case_dir / "postProcessing/forcesWheels/0/force.dat"
    rows = np.array([[float(v) for v in ln.replace("(", " ").replace(")", " ").split()[:4]]
                     for ln in f.read_text().splitlines() if ln and not ln.startswith("#")])
    q = 0.5 * C.RHO * U ** 2
    A = frontal_area()
    w = rows[-n:]
    cd, cl = 2 * w[:, 1] / (q * A), 2 * w[:, 3] / (q * A)
    bm = lambda a: a[: len(a) // batches * batches].reshape(batches, -1).mean(axis=1)  # noqa: E731
    return {"iterations": int(rows[-1, 0]), "CD": float(cd.mean()), "CL": float(cl.mean()),
            "CD_se": float(bm(cd).std(ddof=1) / math.sqrt(batches)),
            "CL_se": float(bm(cl).std(ddof=1) / math.sqrt(batches))}


def _cells(case_dir):
    f = case_dir / "log.checkMesh"
    if f.exists():
        for ln in f.read_text().splitlines():
            if ln.strip().startswith("cells:"):
                return int(ln.split()[-1])
    return None


def _wall(case_dir, info):
    """y+ on the wheel (yPlus function object) and, with wall layers (W2c), how many of the wheel's
    faces snappyHexMesh extruded: the last 'Extruding n out of m faces' line of its log."""
    import re
    out = {}
    ys = sorted(glob.glob(str(case_dir / "postProcessing/yPlus1/*/yPlus.dat")))
    if ys:
        for line in Path(ys[-1]).read_text().splitlines():
            f = line.split()
            if len(f) == 5 and f[1] == "wheel_front":
                out["yplus_wheel"] = {"min": float(f[2]), "max": float(f[3]), "mean": float(f[4])}
    if info.get("cfmesh"):
        # cfMesh: the layer cover measured from the mesh (wheel_cfmesh_trials.layer_cover); validity
        # rule as W2c's (60 % of faces, mean y+ at most 5)
        share = info["cfmesh"]["cover"]["all"]["resolved_share"]
        out["layer_face_share"] = share
        out["resolved_wall_tested"] = share >= 0.60 and out.get("yplus_wheel", {}).get("mean", 1e9) <= 5.0
    elif info.get("treatment", {}).get("wall"):
        log = (case_dir / "log.snappyHexMesh")
        hits = re.findall(r"Extruding (\d+) out of (\d+) faces", log.read_text()) if log.exists() else []
        if hits:
            n, m = map(int, hits[-1])
            out["layer_faces_extruded"] = [n, m]
            out["layer_face_share"] = round(n / m, 3)
        # validity rule written before the run (wheel-layer.md, W2c)
        out["resolved_wall_tested"] = bool(hits) and out.get("layer_face_share", 0) >= 0.60 and \
            out.get("yplus_wheel", {}).get("mean", 1e9) <= 5.0
    return out


def report(case_dir):
    case_dir = Path(case_dir)
    info = json.loads((case_dir / "wheel.json").read_text())
    zc = info["zc_m"]
    out = {"variant": info["variant"], "cells": _cells(case_dir), "peak_rss_MB": info.get("peak_rss_MB")}
    out["forces"] = _forces(case_dir)
    cl = centreline(case_dir, zc)
    if cl is not None:
        th, cp = cl
        ahead = (th > 60) & (th <= 90)
        out["P1_peak_Cp"] = float(cp[ahead].max()) if ahead.any() else None
        out["P1_peak_theta"] = float(th[ahead][np.argmax(cp[ahead])]) if ahead.any() else None
        behind = (th > 90) & (th < 120)
        out["min_Cp_behind_contact"] = float(cp[behind].min()) if behind.any() else None
        at = [float(np.interp(t, th, cp, period=360)) for t in THETA_CHECK]
        out["P2_Cp_at_check_angles"] = dict(zip(map(str, THETA_CHECK), [round(a, 3) for a in at]))
        out["P2_mean_abs_diff"] = float(np.mean(np.abs(np.array(at) - np.array(CP_MEASURED))))
        base = (th >= 120) & (th <= 270)
        out["P2_base_mean"] = float(cp[base].mean())
        out["centreline_faces"] = int(len(th))
    out["wake"] = {str(x): wake_edge(case_dir, x) for x in WAKE_X}
    w52 = out["wake"].get("0.52") or {}
    b = BAND
    inb = lambda v, lo_hi: v is not None and lo_hi[0] <= v <= lo_hi[1]  # noqa: E731
    out["checks"] = {
        "P1": inb(out.get("P1_peak_Cp"), b["P1_peak"]),
        "P2": (out.get("P2_mean_abs_diff") is not None and out["P2_mean_abs_diff"] <= b["P2_mad"]
               and inb(out.get("P2_base_mean"), b["P2_base"])),
        "P3_CD_code_to_code": inb(out["forces"]["CD"], b["P3_CD"]),
        "P3_CL_code_to_code": inb(out["forces"]["CL"], b["P3_CL"]),
        "P4": inb(w52.get("top_z_over_d"), b["P4_top"]),
        "P5": inb(w52.get("half_width_y_over_d_at_z0.2"), b["P5_z02"]) and inb(w52.get("half_width_y_over_d_at_z0.1"), b["P5_z01"]),
    }
    out["pass"] = all(out["checks"][k] for k in ("P1", "P2", "P4", "P5"))
    out.update(_wall(case_dir, info))
    stf = case_dir / "stages.txt"
    if stf.exists():
        stg = {n: int(t) for t, n in (ln.split() for ln in stf.read_text().split("\n") if ln.strip())}
        if "mesh_end" in stg:
            out["mesh_min"] = round((stg["mesh_end"] - stg["mesh_start"]) / 60, 1)
        if "solve_end" in stg:
            out["solve_min"] = round((stg["solve_end"] - stg["solve_start"]) / 60, 1)
    (case_dir / "wheel_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["write", "run", "report"])
    ap.add_argument("case")
    ap.add_argument("--variant", default="w1", choices=sorted(VARIANTS))
    ap.add_argument("--iters", type=int, default=3000)
    a = ap.parse_args(argv)
    if a.cmd == "write":
        print(json.dumps(write(a.case, a.variant, a.iters), indent=1))
    elif a.cmd == "run":
        run(a.case, a.variant, a.iters)
    else:
        report(a.case)


if __name__ == "__main__":
    sys.exit(main())
