# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Step 2 of the 2026-12-06 plan: the floor alone, through the car's CFD setup.

The test piece is the car's floor as the script builds it (floor solid with bib, edge cut,
tunnels, fences, floor-edge wing), placed at the car's ride height and rake, with nothing else.
The setup is the car's (cfd/case.py, the same write_case): 50 m/s, the car's domain, moving
ground, and the car's refinement boxes and levels in the floor region. The boxes for the wings
and the tyre contact patches are left out because those parts are absent.

Graded against F1-F5 in the gate report (written before the first run).

Usage (from studies/racecar):
    python -m cfd.floor_alone run <case_dir> [--iters 3000]
    python -m cfd.floor_alone grade <case_dir>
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

from carscript import dims as _dims
from carscript import geometry as g
from carscript.dims import NOMINAL, dim
from cfd import case as C
from cfd.breakdown import face_geometry
from cfd.vtkio import read_polydata

DIFF_IN, DIFF_OUT = 3.15, 4.05          # diffuser inlet and exit, CFD frame x (m)
THROAT = (2.0, 3.15)
F1_X = (0.8, 1.0, 1.2, 1.5, 2.5)   # gate report, F1 (plus every plane in the diffuser)
F2_X = (2.5,)                      # gate report, F2: "the planes at x = 2.5 m"
TUNNEL_Y = (0.30, 0.60)                 # the band of the earlier tunnel tables
NEED_N = 1850.0                         # F5


def floor_parts(params=None):
    """The floor and its thin parts, placed as build_car places the body (metres)."""
    p = dict(NOMINAL)
    if params:
        p.update(params)
    de = p["diffuser_exit_height"]
    floor = g.floor_solid(de)
    if _dims.at_least("B"):
        floor = g.floor_edge_cut(floor)
    floor = floor - g.tunnel_cavity(de)
    thin = None
    if _dims.at_least("B"):
        thin = g.floor_edge_wing() + g.floor_fences(de)
        floor = floor + thin
    hf, hr = p["front_ride_height"], p["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    place = lambda m: m.rotate([0, -alpha, 0]).translate([0, 0, hf])  # noqa: E731
    floor = place(floor).trim_by_plane([0, 1, 0], dim("half_car_trim_y"))
    out = {"body": floor.scale([1e-3] * 3)}
    if thin is not None:
        out["_fine"] = place(thin).trim_by_plane([0, 1, 0], 0.0).scale([1e-3] * 3)
    return out, p, alpha


def donor_parts(params=None, variant=None):
    """Step 2A: the donor floor (carscript/donor_floor.py), placed as floor_parts places the floor.
    variant: a carscript.donor_floor parameter dict (default DONOR, the fa_d00 floor)."""
    from carscript import donor_floor as D
    p = dict(NOMINAL)
    if params:
        p.update(params)
    floor, info = D.donor_floor(variant or D.DONOR)
    hf, hr = p["front_ride_height"], p["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    place = lambda m: m.rotate([0, -alpha, 0]).translate([0, 0, hf])  # noqa: E731
    out = {"body": place(floor).trim_by_plane([0, 1, 0], dim("half_car_trim_y")).scale([1e-3] * 3)}
    # D-73: the diffuser's last part is an 8 mm sheet; refine it as the car's thin parts (level 7)
    rear = floor ^ g.box(3650.0, 4100.0, -1000.0, 1000.0, -10.0, 400.0)
    fences, _ = D.donor_fences(variant or D.DONOR)
    if fences is not None:
        rear = rear + fences          # step 2C: the 8 mm fences, refined as the thin parts
    out["_fine"] = place(rear).trim_by_plane([0, 1, 0], 0.0).scale([1e-3] * 3)
    return out, p, alpha, info


def _donor_t17(params=None):
    from carscript import donor_floor as D
    return donor_parts(params, D.DONOR_T17)


FLOORS = {"revC": lambda params: floor_parts(params) + ({},), "donor": donor_parts, "donor_t17": _donor_t17}


def _variant(key):
    def build(params=None):
        from carscript import donor_floor as D
        return donor_parts(params, D.VARIANTS[key])
    return build


def _register_variants():
    from carscript import donor_floor as D
    for k in D.VARIANTS:
        FLOORS[f"donor_{k}"] = _variant(k)


_register_variants()


def roof_z(x, p, alpha, floor="revC"):
    """Height of the tunnel roof above the ground (m) at CFD x (m), from the script."""
    xf = x * 1000.0
    if floor.startswith("donor"):
        from carscript import donor_floor as D
        r = D.roof_mm(xf)
    else:
        r = float(g.roof_profile(p["diffuser_exit_height"])(xf))
    return (p["front_ride_height"] + xf * math.tan(math.radians(alpha)) + r) / 1000.0


def tunnel_band(x, floor):
    """Diagnostic only (not part of F1-F5): the y range (m) inside the donor's own tunnel walls,
    20 mm clear of the keel and the plate."""
    if not floor.startswith("donor"):
        return TUNNEL_Y
    from carscript import rv_floor as rv
    xf = x * 1000.0
    keel = rv.keel_halfwidth(xf)
    return ((keel + 20.0) / 1000.0, (rv.inner_boundary_5_2(max(xf, 960.0)) - 20.0) / 1000.0)


def diffuser_outer_y(x, floor):
    """The diffuser's outer wall (m) at CFD x (m): the donor's plate (D-75), or for revision C
    the floor-edge skirt of D-09 (70 mm inboard of the 790 mm edge)."""
    if floor.startswith("donor"):
        from carscript import donor_floor as D
        from carscript import rv_floor as rv
        return (rv.inner_boundary_5_2(max(x * 1000.0, 960.0)) + D.DONOR["plate_gap"]) / 1000.0
    return 0.72


def _front_parts(front):
    """Which front parts are present. True or "both": the front wing (in the 'body' surface, as in
    the car) and the front tyre (step 2 item 3). "tyre" or "wing": one of them alone, the wing on
    its own surface 'front_wing' so its force history is separate (Vishnu, 2026-12-06: "do both
    diagnostic runs next (tyre only followed by wing only)")."""
    if not front:
        return set()
    if front is True or front in ("both", "both_sep"):
        return {"wing", "tyre"}
    if front in ("tyre", "wing"):
        return {front}
    raise ValueError(front)


def settings(front=False, avg_start=None):
    """The car's settings for the parts present, with the car's own boxes for them.
    avg_start: first iteration of the field averaging (None: no averaging, as before)."""
    fp = _front_parts(front)
    keep = {"wake1", "wake2", "near3", "floor4", "gap5"}
    keep |= ({"fwing4"} if "wing" in fp else set()) | ({"contactF5"} if "tyre" in fp else set())
    out = {
        "BOXES": [b for b in C.BOXES if b[0] in keep],
        "SURF_LEVELS": {"body": (5, 6)},
        "wheel_centres": lambda: {},
        "FIELD_AVG_START": avg_start,
    }
    if fp == {"wing"} or front == "both_sep":
        out["SURF_LEVELS"]["front_wing"] = (5, 6)   # the level the wing has inside 'body' in the car
    if "tyre" in fp:
        out["SURF_LEVELS"]["wheel_front"] = C.SURF_LEVELS["wheel_front"]
        out["wheel_centres"] = lambda: {"wheel_front": g.wheel_centres()["wheel_front"]}
    return out


# Step 2C candidate 7: front-wing variants, one change each, as overrides of registered dimensions
# (sources.md D-84 onward). Applied only while the wing is built.
WING_VARIANTS = {
    # D-84: the outboard flap (|Y| > 400) 16 deg flatter than fw_flap_angle instead of 8 (D-65)
    "w01": {"fw_flap_outer": ((400.0, -16.0), "D-84")},
    # D-87: the main plane outboard of the flap's end (|Y| > 650, ahead of the tyre) 4 deg flatter
    # (4 -> 0 deg), so the wing's tip carries less and its tip vortex is weaker
    "w02": {"fw_main_outer": ((650.0, -4.0), "D-87")},
    # D-101: the endplate (D-100) toed out 6 deg, trailing edge outboard (Art. 3.9.2 a i)
    "w03": {"fw_endplate_toe_deg": (6.0, "D-101")},
}


@contextlib.contextmanager
def wing_dims(wing):
    old = {}
    try:
        for k, v in (WING_VARIANTS[wing] if wing else {}).items():
            old[k] = _dims.DIMS[k]
            _dims.DIMS[k] = v
        yield
    finally:
        _dims.DIMS.update(old)


def add_front(parts, p, alpha, front=True):
    """Add the car's front wing (to the 'body' surface, as in the car) and the front tyre (its
    own rotating patch), each placed exactly as build_car places it. No nose, no suspension, no
    brake drum: nothing else. The car's front-wing nudge (susp_nudge, at most 1.4 mm) exists to
    keep the wing clear of suspension members, which are absent here, so it is 0."""
    hf = p["front_ride_height"]
    fw = g.front_wing(p["fw_flap_angle"]).rotate([0, -alpha, 0]).translate([0, 0, hf])
    fw = fw.trim_by_plane([0, 1, 0], dim("half_car_trim_y")).scale([1e-3] * 3)
    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    yo = g.tyre_outer_y(True)
    wf = g.wheel(dim("tyre_width_front"), 0.0, yo - dim("tyre_width_front")).translate([0, 0, zc])
    fp = _front_parts(front)
    out = dict(parts)
    if fp == {"wing"} or front == "both_sep":
        out["front_wing"] = fw
    elif "wing" in fp:
        out["body"] = parts["body"] + fw
    if "tyre" in fp:
        out["wheel_front"] = wf.scale([1e-3] * 3)
    return out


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


PLANES = [("x080", 0.8), ("x100", 1.0), ("x120", 1.2), ("x150", 1.5), ("x250", 2.5), ("x300", 3.0),
          ("x360", 3.6), ("x390", 3.9)]


def write_planes(case, avg=0):
    surf = "\n".join(f"    {n} {{ type cuttingPlane; point ({x} 0 0); normal (1 0 0); interpolate true; "
                     f"bounds ({x - 0.1} 0 0) ({x + 0.1} 1.2 0.8); }}" for n, x in PLANES)
    surf += ("\n    y045 { type cuttingPlane; point (0 0.45 0); normal (0 1 0); interpolate true; "
             "bounds (0 0 0) (5 1 0.6); }")
    (Path(case) / "system/diagPlanes").write_text(f"""FoamFile {{ version 2.0; format ascii; class dictionary; object diagPlanes; }}
functions {{ diagPlanes {{
type surfaces; libs (sampling);
surfaceFormat vtk;
formatOptions {{ vtk {{ format binary; legacy true; }} }}
fields (p pTotal U{' pMean pTotalMean UMean' if avg else ''});
interpolationScheme cellPoint;
surfaces
{{
{surf}
}}
}}}}
""")


INFLOW_X = (0.45, 0.6, 0.8, 1.0, 1.2, 1.5)   # step 2 item 3: where the tunnel inflow changes


def write_inflow_planes(case, avg=0):
    surf = "\n".join(f"    in{int(round(x * 100)):03d} {{ type cuttingPlane; point ({x} 0 0); normal (1 0 0); "
                      f"interpolate false; bounds ({x - 0.1} 0 0) ({x + 0.1} 1.2 0.8); }}" for x in INFLOW_X)
    (Path(case) / "system/inflowPlanes").write_text(f"""FoamFile {{ version 2.0; format ascii; class dictionary; object inflowPlanes; }}
functions {{ inflowPlanes {{
type surfaces; libs (sampling);
surfaceFormat vtk;
formatOptions {{ vtk {{ format binary; legacy true; }} }}
fields (p pTotal U{' pMean pTotalMean UMean' if avg else ''});
surfaces
{{
{surf}
}}
}}}}
""")


def sample_inflow(case, n_procs=C.N_PROCS, flds="(p pTotal U)"):
    """Sample the inflow planes on a finished case (also usable on runs made before they existed)."""
    case = Path(case)
    if not (case / "system/inflowPlanes").exists():
        write_inflow_planes(case)
    subprocess.run(["openfoam", "-c", f"mpirun -np {n_procs} postProcess -parallel -latestTime "
                    f"-fields '{flds}' -dict system/inflowPlanes > log.inflowPlanes 2>&1"], cwd=case)


def inflow_table(case):
    """Per inflow plane, inside the tunnel's own band (keel to plate) and under the roof:
    area-weighted Ux/U, Uy/U, Uz/U, Cp, total-pressure Cp0, reversed share and the flow rate
    (full car, both tunnels, m^3/s). Same measure for every run, so runs compare like for like."""
    case = Path(case)
    info = json.loads((case / "floor_alone.json").read_text())
    p, alpha, floor = info["params"], info["alpha_deg"], info.get("floor", "revC")
    q = 0.5 * C.U_INF ** 2
    out = {}
    for xp in INFLOW_X:
        n = f"in{int(round(xp * 100)):03d}"
        fs = sorted(glob.glob(str(case / f"postProcessing/inflowPlanes/*/{n}.vtk")))
        if not fs:
            continue
        m = read_polydata(fs[-1])
        sizes = np.array([len(c) for c in m["faces"]])
        av, cen = face_geometry(m["points"].astype(float), sizes, np.concatenate(m["faces"]))
        A = np.abs(av[:, 0])
        d = m["cell_data"] if "U" in m.get("cell_data", {}) else None
        if d is None:
            continue
        y0, y1 = tunnel_band(xp, floor) if floor.startswith("donor") else TUNNEL_Y
        s = (cen[:, 1] > y0) & (cen[:, 1] < y1) & (cen[:, 2] < roof_z(xp, p, alpha, floor) - 0.005)
        if not s.any():
            continue
        mean = "UMean" in d
        U, w = (d["UMean"] if mean else d["U"])[s], A[s]
        pp, p0 = (d["pMean"], d["pTotalMean"]) if mean else (d["p"], d["pTotal"])
        avg = lambda v: float(np.average(v, weights=w))  # noqa: E731
        out[n] = {"fields": "mean" if mean else "snapshot", "x": xp, "y_band": [round(y0, 3), round(y1, 3)], "area_m2_full_car": float(2 * w.sum()),
                  "Ux_over_U": avg(U[:, 0]) / C.U_INF, "Uy_over_U": avg(U[:, 1]) / C.U_INF,
                  "Uz_over_U": avg(U[:, 2]) / C.U_INF, "Cp": avg(pp[s]) / q,
                  "Cp0": avg(p0[s]) / q, "reversed_share": float(w[U[:, 0] < 0].sum() / w.sum()),
                  "flow_m3s_full_car": float(2 * (U[:, 0] * w).sum())}
    (case / "inflow_table.json").write_text(json.dumps(out, indent=1))
    return out


def prepare(case, iters=3000, params=None, n_procs=C.N_PROCS, floor="revC", front=False, avg=0, wing=None):
    """Write the case (geometry, dictionaries, planes) without running it.
    avg: average the fields over the last `avg` iterations (0: no averaging, as before)."""
    case = Path(case)
    parts, p, alpha, finfo = FLOORS[floor](params)
    if front:
        with wing_dims(wing):
            parts = add_front(parts, p, alpha, front)
    with _patched(settings(front, iters - avg + 1 if avg else None)):
        meta = C.write_case(case, None, C.MESH_LEVELS["coarse"], end_iter=iters, n_procs=n_procs, parts=parts)
    write_planes(case, avg)
    write_inflow_planes(case, avg)
    info = {"floor": floor, "front": front, "wing": wing, "avg_iters": avg, "floor_info": finfo, "params": p, "alpha_deg": alpha, "iters": iters,
            "shape_revision": _dims.SHAPE_REVISION, **meta}
    (case / "floor_alone.json").write_text(json.dumps(info, indent=1))
    return info


def run(case, iters=3000, params=None, n_procs=C.N_PROCS, floor="revC", front=False, avg=0, wing=None):
    case = Path(case)
    info = prepare(case, iters, params, n_procs, floor, front, avg, wing)
    flds = "(p pTotal U pMean pTotalMean UMean)" if avg else "(p pTotal U)"
    t0 = time.time()
    for phase in ("mesh", "solve"):
        r = subprocess.run(["openfoam", "-c", f"./Allrun {phase}"], cwd=case)
        if r.returncode:
            raise SystemExit(f"{phase} failed ({r.returncode})")
    subprocess.run(["openfoam", "-c", f"mpirun -np {n_procs} postProcess -parallel -latestTime "
                    f"-fields '{flds}' -dict system/diagPlanes > log.diagPlanes 2>&1"], cwd=case)
    sample_inflow(case, n_procs, flds)
    info["wall_s"] = time.time() - t0
    (case / "floor_alone.json").write_text(json.dumps(info, indent=1))
    return grade(case)


def _forces(case, avg=C.AVG_ITERS, name="forcesAll"):
    rows = [[float(v) for v in ln.split()[:4]] for ln in (case / f"postProcessing/{name}/0/force.dat").read_text().splitlines()
            if ln and not ln.startswith("#")]
    f = np.array(rows)
    w = f[f[:, 0] > f[-1, 0] - avg]
    dn = -2 * w[:, 3]
    return {"iterations": int(f[-1, 0]), "downforce_N": float(dn.mean()), "drag_N": float(2 * w[:, 1].mean()),
            "downforce_std_N": float(dn.std())}


XBINS = (0.37, 1.0, 1.5, 2.0, 2.5, 3.15, 4.05)   # underside force by x (gate report tables)


def _forces_stats(case, name="forcesBody", n=1000, batches=4):
    """Downforce over the last n iterations of one force record: mean, standard deviation, and the
    standard error of the mean from `batches` equal batch means (the swing has a period of about
    110 iterations, so batches of 250 are close to independent)."""
    f = case / f"postProcessing/{name}/0/force.dat"
    if not f.exists():
        return None
    rows = np.array([[float(v) for v in ln.split()[:4]] for ln in f.read_text().splitlines() if ln and not ln.startswith("#")])
    dn = -2 * rows[-n:, 3]
    bm = dn[: len(dn) // batches * batches].reshape(batches, -1).mean(axis=1)
    return {"iterations": n, "downforce_mean_N": float(dn.mean()), "downforce_sd_N": float(dn.std()),
            "downforce_se_of_mean_N": float(bm.std(ddof=1) / math.sqrt(batches)),
            "batch_means_N": [round(float(b), 1) for b in bm], "drag_mean_N": float(2 * rows[-n:, 1].mean())}


def grade(case):
    case = Path(case)
    info = json.loads((case / "floor_alone.json").read_text())
    p, alpha = info["params"], info["alpha_deg"]
    floor = info.get("floor", "revC")
    q = 0.5 * C.U_INF ** 2
    out = {"forces_solver_mean_last500": _forces(case)}
    # every patch group's own history (floor alone in 'body' unless the wing is merged into it)
    out["forces_by_patch_mean_last500"] = {
        d.name: _forces(case, name=d.name) for d in sorted((case / "postProcessing").glob("forces*"))}
    if info.get("avg_iters"):
        out[f"forces_by_patch_last{info['avg_iters']}"] = {
            d.name: _forces_stats(case, d.name, info["avg_iters"]) for d in sorted((case / "postProcessing").glob("forces*"))}
    # ---- surface: underside force, F2 underside Cp, F3, F4
    vt = sorted(glob.glob(str(case / "postProcessing/surfacesOut/*/car.vtk")))[-1]
    m = read_polydata(vt)
    sizes = np.array([len(c) for c in m["faces"]])
    conn = np.concatenate(m["faces"])
    av, cen = face_geometry(m["points"].astype(float), sizes, conn)
    pk, tau = m["cell_data"]["p"], m["cell_data"]["wallShearStress"]
    area = np.linalg.norm(av, axis=1)
    # OpenFOAM's wallShearStress is the stress the wall exerts on the fluid (it points against the
    # near-wall flow), so the viscous force on the body is -tau dA. Checked against forcesAll, 2026-12-06.
    f = (pk[:, None] * av - tau * area[:, None]) * C.RHO * 2.0
    nz = -av[:, 2] / area                     # outward normal of the solid, z component
    x, y, z = cen.T
    on_floor = np.ones(len(x), bool)
    if info.get("front"):
        # Measured on the fa_d01_front surface (2026-12-06): the front wing's faces end at
        # x = -0.52 m; the tyre's faces lie in x = -0.36..0.37 m, y >= 0.64 m; no face lies in
        # x = -0.52..-0.36 m. The floor's nose reaches forward to x = 0.37 m at y ~ 0.
        # (The first split used wing = x < -0.25 m, which put the tyre's front face in the wing.)
        wing = x < -0.44
        tyre = (~wing) & (x < 0.40) & (y > 0.60)
        on_floor = (~wing) & (~tyre)
        out["front_end_forces_N"] = {
            "front_wing_downforce": float(-f[wing, 2].sum()), "front_wing_drag": float(f[wing, 0].sum()),
            "front_tyre_downforce": float(-f[tyre, 2].sum()), "front_tyre_drag": float(f[tyre, 0].sum()),
            "floor_total_downforce": float(-f[on_floor, 2].sum()), "floor_drag": float(f[on_floor, 0].sum())}
    down = (nz < -0.05) & on_floor
    if "pMean" in m["cell_data"]:
        # the same split on the fields averaged over the last avg_iters iterations
        fm = (m["cell_data"]["pMean"][:, None] * av - m["cell_data"]["wallShearStressMean"] * area[:, None]) * C.RHO * 2.0
        mo = {"iterations": info.get("avg_iters"), "underside_downforce_N": float(-fm[down, 2].sum()),
              "top_and_sides_downforce_N": float(-fm[on_floor & ~down, 2].sum()),
              "floor_total_downforce_N": float(-fm[on_floor, 2].sum()), "floor_drag_N": float(fm[on_floor, 0].sum()),
              "total_downforce_N": float(-fm[:, 2].sum()), "drag_N": float(fm[:, 0].sum())}
        if info.get("front"):
            mo.update({"front_wing_downforce_N": float(-fm[wing, 2].sum()), "front_wing_drag_N": float(fm[wing, 0].sum()),
                       "front_tyre_downforce_N": float(-fm[tyre, 2].sum()), "front_tyre_drag_N": float(fm[tyre, 0].sum())})
        mo["underside_by_x_N"] = {f"{a}-{b}": float(-fm[down & (x >= a) & (x < b), 2].sum()) for a, b in zip(XBINS, XBINS[1:])}
        mo["underside_by_x_inboard_y045_N"] = {
            f"{a}-{b}": float(-fm[down & (x >= a) & (x < b) & (y < 0.45), 2].sum()) for a, b in zip(XBINS, XBINS[1:])}
        out["mean_fields"] = mo
    out["underside_by_x_N_snapshot"] = {f"{a}-{b}": float(-f[down & (x >= a) & (x < b), 2].sum()) for a, b in zip(XBINS, XBINS[1:])}
    out["underside_downforce_N"] = float(-f[down, 2].sum())
    out["top_and_sides_downforce_N"] = float(-f[on_floor & ~down, 2].sum())
    out["total_downforce_N"] = float(-f[:, 2].sum())
    out["drag_N"] = float(f[:, 0].sum())
    cp = pk / q
    thr = down & (x > THROAT[0]) & (x < THROAT[1]) & (y > TUNNEL_Y[0]) & (y < TUNNEL_Y[1])
    out["F2_underside_Cp_throat_mean"] = float(np.average(cp[thr], weights=area[thr])) if thr.any() else None
    line = down & (np.abs(y - 0.45) < 0.02) & (x > 0.6) & (x < DIFF_OUT)
    xs = x[line]
    out["F3_min_Cp_x"] = float(xs[np.argmin(cp[line])]) if line.any() else None
    out["F3_min_Cp"] = float(cp[line].min()) if line.any() else None
    roof = down & (x > DIFF_IN) & (x < DIFF_OUT) & (y > 0.15) & (y < 0.70) & (nz < -0.5)
    # near-wall flow points along -tau (see above): reversed (upstream) flow is tau_x > 0
    rev = roof & (tau[:, 0] > 0)
    out["F4_reversed_area_fraction"] = float(area[rev].sum() / area[roof].sum()) if roof.any() else None
    ex = roof & (x > DIFF_OUT - 0.10)
    # reported as the mean near-wall flow direction: -tau_x, positive = downstream
    out["F4_exit_mean_minus_tau_x"] = float(np.average(-tau[ex, 0], weights=area[ex])) if ex.any() else None
    # Not graded (Vishnu, 2026-12-06: "keep F4 as written; also print the reversed-flow share
    # across the full diffuser width"): every down-facing roof face of the diffuser from the
    # centreline to the diffuser's outer wall, the keel tail's underside included.
    yo = np.array([diffuser_outer_y(xx, floor) for xx in x])
    full = down & (x > DIFF_IN) & (x < DIFF_OUT) & (y >= 0.0) & (y < yo) & (nz < -0.5)
    out["not_graded_diffuser_reversed_share_full_width"] = (
        float(area[full & (tau[:, 0] > 0)].sum() / area[full].sum()) if full.any() else None)
    cen_ = full & (y < 0.15)
    out["not_graded_diffuser_reversed_share_centre_y_under_0.15"] = (
        float(area[cen_ & (tau[:, 0] > 0)].sum() / area[cen_].sum()) if cen_.any() else None)
    # ---- planes: F1, F2
    planes = {}
    for n, xp in PLANES:
        fs = glob.glob(str(case / f"postProcessing/diagPlanes/*/{n}.vtk"))
        if not fs:
            continue
        pm = read_polydata(sorted(fs)[-1])
        pts, U = pm["points"], pm["point_data"]["U"]
        cpp = pm["point_data"]["p"] / q
        rz = roof_z(xp, p, alpha, floor)
        s = (pts[:, 1] > TUNNEL_Y[0]) & (pts[:, 1] < TUNNEL_Y[1]) & (pts[:, 2] < rz - 0.005)
        if s.sum() == 0:
            continue
        planes[n] = {"x": xp, "roof_z_m": rz, "Ux_over_U": float(U[s, 0].mean() / C.U_INF),
                     "reversed_fraction": float((U[s, 0] < 0).mean()), "Cp": float(cpp[s].mean()), "n": int(s.sum())}
    out["planes"] = planes
    # ---- diagnostics only (not part of F1-F5): the same measures inside the floor's own tunnel walls
    diag = {}
    for n, xp in PLANES:
        fs = glob.glob(str(case / f"postProcessing/diagPlanes/*/{n}.vtk"))
        if not fs:
            continue
        pm = read_polydata(sorted(fs)[-1])
        pts, U = pm["points"], pm["point_data"]["U"]
        y0, y1 = tunnel_band(xp, floor)
        s_ = (pts[:, 1] > y0) & (pts[:, 1] < y1) & (pts[:, 2] < roof_z(xp, p, alpha, floor) - 0.005)
        if s_.sum():
            diag[n] = {"y_band": [round(y0, 3), round(y1, 3)], "Ux_over_U": float(U[s_, 0].mean() / C.U_INF),
                       "reversed_fraction": float((U[s_, 0] < 0).mean()), "Cp": float((pm["point_data"]["p"][s_] / q).mean())}
    xg = np.linspace(x.min(), x.max(), 400)
    bg = np.array([tunnel_band(xx, floor) for xx in xg])
    bands = np.column_stack([np.interp(x, xg, bg[:, 0]), np.interp(x, xg, bg[:, 1])])
    inb = down & (y > bands[:, 0]) & (y < bands[:, 1])
    thr2 = inb & (x > THROAT[0]) & (x < THROAT[1])
    roof2 = inb & (x > DIFF_IN) & (x < DIFF_OUT) & (nz < -0.5)
    diag["underside_Cp_throat_mean"] = float(np.average(cp[thr2], weights=area[thr2])) if thr2.any() else None
    diag["diffuser_roof_reversed_area_fraction"] = float(area[roof2 & (tau[:, 0] > 0)].sum() / area[roof2].sum()) if roof2.any() else None
    out["diagnostics_inside_own_tunnel"] = diag
    # The gate report's text decides (settled 2026-12-06, before the donor result was read):
    # F1 names the planes x = 0.8, 1.0, 1.2, 1.5, 2.5 m "and in the diffuser" (x > 3.15 m);
    # F2 names "the planes at x = 2.5 m". The x = 3.0 m plane was added in the code but not in
    # the text, so it is reported as a stricter extra, not graded.
    f1_planes = [v for v in planes.values() if v["x"] in F1_X or v["x"] > DIFF_IN]
    f2_planes = [v for v in planes.values() if v["x"] in F2_X]
    thr_planes = [v for v in planes.values() if THROAT[0] <= v["x"] <= THROAT[1]]
    ok1 = lambda vs: bool(vs) and all(v["Ux_over_U"] > 0 and v["reversed_fraction"] < 0.10 for v in vs)  # noqa: E731
    ok2 = lambda vs: (bool(vs) and all(v["Ux_over_U"] > 1.0 and v["Cp"] < 0 for v in vs)  # noqa: E731
                      and (out["F2_underside_Cp_throat_mean"] or 1) < 0)
    out["stricter_extras_not_graded"] = {"F1_with_all_planes_incl_x300": ok1(list(planes.values())),
                                         "F2_with_all_throat_planes_incl_x300": ok2(thr_planes)}
    out["checks"] = {
        "F1_forward_everywhere": ok1(f1_planes),
        "F2_throat_fast_and_low": ok2(f2_planes),
        "F3_min_at_diffuser_inlet": out["F3_min_Cp_x"] is not None and abs(out["F3_min_Cp_x"] - DIFF_IN) <= 0.3,
        "F4_diffuser_attached": out["F4_reversed_area_fraction"] is not None and out["F4_reversed_area_fraction"] < 0.25
        and (out["F4_exit_mean_minus_tau_x"] or -1) > 0,
        "F5_underside_downforce": out["underside_downforce_N"] >= NEED_N,
    }
    out["all_pass"] = all(out["checks"].values())
    log = (case / "log.checkMesh").read_text() if (case / "log.checkMesh").exists() else ""
    out["cells"] = next((int(ln.split()[-1]) for ln in log.splitlines() if ln.strip().startswith("cells:")), None)
    st = {}
    for ln in (case / "stages.txt").read_text().split("\n"):
        if ln.strip():
            t, name = ln.split()
            st[name] = int(t)
    out["mesh_min"] = round((st.get("mesh_end", 0) - st.get("mesh_start", 0)) / 60, 1)
    out["solve_min"] = round((st.get("solve_end", 0) - st.get("solve_start", 0)) / 60, 1) if "solve_end" in st else None
    (case / "floor_alone_grade.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "grade", "write", "inflow"])
    ap.add_argument("case")
    ap.add_argument("--iters", type=int, default=3000)
    ap.add_argument("--floor", choices=sorted(FLOORS), default="revC")
    ap.add_argument("--front", action="store_true", help="add the front wing and the front wheels")
    ap.add_argument("--front-only", choices=["tyre", "wing"], help="add only the front tyre, or only the front wing")
    ap.add_argument("--front-sep", action="store_true", help="with --front: the wing on its own surface 'front_wing'")
    ap.add_argument("--avg", type=int, default=0, help="average the fields over the last AVG iterations")
    ap.add_argument("--wing", choices=sorted(WING_VARIANTS), help="a front-wing variant (WING_VARIANTS)")
    a = ap.parse_args(argv)
    if a.front_only:
        a.front = a.front_only
    elif a.front and a.front_sep:
        a.front = "both_sep"
    if a.cmd == "run":
        run(a.case, iters=a.iters, floor=a.floor, front=a.front, avg=a.avg, wing=a.wing)
    elif a.cmd == "write":
        prepare(a.case, iters=a.iters, floor=a.floor, front=a.front, avg=a.avg, wing=a.wing)
    elif a.cmd == "inflow":
        if not glob.glob(str(Path(a.case) / "postProcessing/inflowPlanes/*")):
            sample_inflow(a.case)
        print(json.dumps(inflow_table(a.case), indent=1))
    else:
        grade(a.case)


if __name__ == "__main__":
    sys.exit(main())
