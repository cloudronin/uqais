# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Probe a finished, kept whole-car case (its decomposed solution in runs/<case>) without solving.

    python -m cfd.flow_probe write <case_dir> --revision D      # writes system/probeArms, system/probeRW
    python -m cfd.flow_probe run   <case_dir> --revision D      # write, then postProcess (6 processes)
    python -m cfd.flow_probe report <case_dir> --revision D     # arm_flow.json, rw_inflow.json

1. Arms (D-81, D-92): the flow angle at each faired suspension member, from the averaged velocity
   (UMean). Lines parallel to the load line, 30 mm ahead of the leading edge and 30 mm behind the
   trailing edge along the member's own chord, over the exposed span; the angle is the mean of the
   two lines, so the member's own up- and downwash cancels to first order. Reported as the
   incidence (Art. 3.14.1 h: chord to the car's Z=0 plane, positive nose down) that would put the
   chord along the flow, and the incidence held inside the article's limits with 0.1 deg margin.
2. Rear wing inflow: total pressure (pTotalMean) on the plane x = 50 mm ahead of the rear wing's
   main-plane leading edge, averaged over the wing's frontal footprint, as Cp0 = p0 / (U^2 / 2).
"""
import argparse
import glob
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

from carscript import dims as _dims
from carscript import geometry as g
from carscript.dims import NOMINAL, dim
from cfd.case import N_PROCS
from cfd.breakdown import face_geometry
from cfd.speed import case_speed
from cfd.vtkio import read_polydata

OFF = 30.0                                     # mm, sample lines off the leading and trailing edges
LIMITS = {"susp_front": (0.0, 10.0), "susp_rear": (-10.0, 10.0)}   # Art. 3.14.1 h
MARGIN = 0.1


def _alpha():
    p = dict(NOMINAL)
    return math.degrees(math.atan2(p["rear_ride_height"] - p["front_ride_height"], dim("wheelbase"))), p


def members():
    alpha, p = _alpha()
    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    from carscript.geometry import tyre_outer_y
    k = dim("susp_section_centroid")
    out = []
    for key, xc, width in (("susp_front", 0.0, dim("tyre_width_front")), ("susp_rear", dim("wheelbase"), dim("tyre_width_rear"))):
        yo = tyre_outer_y(key == "susp_front")
        y_in = yo - width
        yc = yo - width / 2
        for name, pin, pout, chord, thick in dim(key):
            a = g._body_to_ground(pin, alpha, p["front_ride_height"])
            b = np.array([xc + pout[0], yc + pout[1], zc + pout[2]])
            s = (y_in - 15.0 - a[1]) / (b[1] - a[1])
            c = a + s * (b - a)
            phi = g._phi_for_incidence(a, b, dim("susp_incidence_e" if _dims.has("E") else "susp_incidence_d")[f"{key}.{name}"], alpha) if _dims.at_least("D") else 0.0
            t, u, v = g._member_frame(a, b, phi)
            ss = np.linspace(0.05, 0.95, 30)
            line = a[None, :] + ss[:, None] * (c - a)[None, :]
            out.append({"name": f"{key}.{name}", "key": key, "t": t, "u": u, "v": v,
                        "set_incidence": g.member_incidence(u, alpha),
                        "ahead": (line - (k * chord + OFF) * u) / 1e3, "behind": (line + ((1 - k) * chord + OFF) * u) / 1e3})
    return out, alpha


def rw_plane():
    """x of the probe plane (m, ground frame) and the wing's frontal window."""
    alpha, p = _alpha()
    le = g._body_to_ground((dim("wheelbase") + dim("rw_main_le_xr"), 0.0, dim("rw_main_le_z")), alpha, p["front_ride_height"])
    return le[0] / 1e3 - 0.05


def write(case):
    ms, _ = members()
    sets = []
    for m in ms:
        for side in ("ahead", "behind"):
            pts = " ".join(f"({x:.5f} {y:.5f} {z:.5f})" for x, y, z in m[side])
            sets.append(f"  {m['name'].replace('.', '_')}_{side} {{ type cloud; axis xyz; points ({pts}); }}")
    (case / "system/probeArms").write_text(
        "FoamFile { version 2.0; format ascii; class dictionary; object probeArms; }\n"
        "functions { probeArms { type sets; libs (sampling); setFormat raw; interpolationScheme cellPoint; fields (UMean U);\n"
        "sets {\n" + "\n".join(sets) + "\n}}}\n")
    x = rw_plane()
    (case / "system/probeRW").write_text(
        "FoamFile { version 2.0; format ascii; class dictionary; object probeRW; }\n"
        "functions { probeRW { type surfaces; libs (sampling); surfaceFormat vtk; formatOptions { vtk { format binary; legacy true; } }; interpolate false; fields (pTotalMean UMean pMean);\n"
        f"surfaces {{ rwIn {{ type cuttingPlane; point ({x:.4f} 0 0); normal (1 0 0); interpolate false;\n"
        "  bounds (-10 0 0.45) (10 0.75 1.25); } } } }\n")
    return x


def run(case):
    write(case)
    t = sorted((p.name for p in (case / "processor0").iterdir() if p.name.replace(".", "").isdigit()), key=float)[-1]
    for d in ("probeRW",) if (case / "postProcessing/probeArms").exists() else ("probeArms", "probeRW"):
        subprocess.run(["openfoam", "-c", f"mpirun -np {N_PROCS} postProcess -parallel -time {t} -fields '(U UMean pMean pTotalMean)' -dict system/{d} > log.{d} 2>&1"],
                       cwd=case, check=True)


def report(case):
    ms, alpha = members()
    a = math.radians(alpha)
    zcar = np.array([-math.sin(a), 0.0, math.cos(a)])
    d = sorted(glob.glob(str(case / "postProcessing/probeArms/*")), key=lambda s: float(Path(s).name))[-1]
    arms = []
    for m in ms:
        ang = {}
        for side in ("ahead", "behind"):
            fs = glob.glob(f"{d}/{m['name'].replace('.', '_')}_{side}_*.xy")
            if not fs:
                ang[side] = None
                continue
            arr = np.loadtxt(fs[0], ndmin=2)
            flds = Path(fs[0]).stem.split(f"_{side}_", 1)[1].split("_")     # e.g. U_UMean, in file order
            k = flds.index("UMean")
            U = arr[:, 3 + 3 * k: 6 + 3 * k]
            ang[side] = (float(np.degrees(np.arctan2((U @ m["v"]).mean(), (U @ m["u"]).mean()))), len(arr))
        phi = float(np.mean([x[0] for x in ang.values() if x]))
        cd = math.cos(math.radians(phi)) * m["u"] + math.sin(math.radians(phi)) * m["v"]
        flow_inc = math.degrees(math.asin(float(np.dot(cd, zcar))))
        lo, hi = LIMITS[m["key"]]
        held = min(max(flow_inc, lo + MARGIN), hi - MARGIN)
        arms.append({"member": m["name"], "set_incidence_deg": round(m["set_incidence"], 2),
                     "flow_angle_to_chord_deg": round(phi, 2), "ahead": ang["ahead"], "behind": ang["behind"],
                     "flow_incidence_deg": round(flow_inc, 2), "held_incidence_deg": round(held, 2),
                     "at_limit": held != flow_inc})
    (case / "arm_flow.json").write_text(json.dumps(arms, indent=1))
    rw = None
    fs = sorted(glob.glob(str(case / "postProcessing/probeRW/*/rwIn.vtk")))
    if fs:
        mesh = read_polydata(fs[-1])
        sz = np.array([len(c) for c in mesh["faces"]])
        av, cen = face_geometry(mesh["points"].astype(float), sz, np.concatenate(mesh["faces"]))
        A = np.linalg.norm(av, axis=1)
        cp0 = mesh["cell_data"]["pTotalMean"] / (0.5 * case_speed(case)**2)
        ux = mesh["cell_data"]["UMean"][:, 0] / case_speed(case)
        alpha_, p = _alpha()
        # the wing's frontal footprint: span to rw_span_y; Z from just under the main plane's leading
        # edge to the top of the flap at the nominal angle (car frame, then to the ground frame)
        z_lo = dim("rw_main_le_z") - 40.0
        z_hi = dim("rw_main_le_z") + dim("rw_main_chord") * math.sin(math.radians(dim("rw_main_angle_deg"))) \
            + dim("rw_flap_chord") * math.sin(math.radians(p["rw_flap_angle"])) + 30.0
        xw = dim("wheelbase") + dim("rw_main_le_xr")
        zg = lambda zz: float(g._body_to_ground((xw, 0.0, zz), alpha_, p["front_ride_height"])[2]) / 1e3  # noqa: E731
        y, z = cen[:, 1], cen[:, 2]
        win = (y <= dim("rw_span_y") / 1e3) & (z >= zg(z_lo)) & (z <= zg(z_hi))
        rows = {}
        for lo_, hi_ in ((0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.48)):
            m = win & (y >= lo_) & (y < hi_)
            rows[f"y {lo_:.1f}-{hi_:.2f}"] = {"Cp0": round(float((cp0[m] * A[m]).sum() / A[m].sum()), 3),
                                             "Ux_over_U": round(float((ux[m] * A[m]).sum() / A[m].sum()), 3)}
        rw = {"plane_x_m": float(cen[:, 0].mean()), "window_z_m": [round(zg(z_lo), 3), round(zg(z_hi), 3)],
              "window_y_m": [0.0, dim("rw_span_y") / 1e3],
              "Cp0_area_mean": round(float((cp0[win] * A[win]).sum() / A[win].sum()), 3),
              "q_ratio_from_Ux2": round(float((ux[win] ** 2 * A[win]).sum() / A[win].sum()), 3),
              "share_of_window_below_Cp0_0.9": round(float(A[win & (cp0 < 0.9)].sum() / A[win].sum()), 3),
              "by_span": rows}
        (case / "rw_inflow.json").write_text(json.dumps(rw, indent=1))
    print(json.dumps({"arms": arms, "rear_wing_inflow": rw}, indent=1))
    return arms, rw


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["write", "run", "report"])
    ap.add_argument("case")
    ap.add_argument("--revision", default=None)
    a = ap.parse_args(argv)
    if a.revision:
        _dims.SHAPE_REVISION = a.revision
    case = Path(a.case)
    {"write": write, "run": run, "report": report}[a.cmd](case)
    if a.cmd == "run":
        report(case)


if __name__ == "__main__":
    main(sys.argv[1:])
