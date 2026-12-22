# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Run one case end to end, check it, keep only what the dataset needs, delete the scratch.

Kept per case (the dataset): summary.json, forces.csv.gz, surface.npz (car surface mesh with
p, wall shear stress and y+ per face), planes.npz (wake, symmetry and underfloor planes),
logs.tar.gz (the solver logs). Everything else (the volume mesh, processor directories,
volume fields) is scratch and is deleted once the kept files are written and read back.
"""

import gzip
import hashlib
import io
import json
import math
import platform
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path

import numpy as np

from carscript.dims import PARAMS, shape_id
from cfd.case import AVG_ITERS, END_ITER, N_PROCS, RHO, write_case
from cfd.speed import U_INF
from cfd.vtkio import read_polydata

# Plausibility band, written down before any of our cases ran (H0.5, source D-30).
# Full-car values (the half-car forces doubled). Areas in m^2.
BAND = {
    "CLA": (1.0, 6.0),    # downforce coefficient times area, positive = downforce
    "CDA": (0.5, 2.0),    # drag coefficient times area
    "L_over_D": (1.0, 5.0),
}
CONVERGENCE = {"rel_std": 0.01, "rel_drift": 0.01, "p_residual": 1e-2}  # D-45

PROCS = ("snappyHexMesh", "simpleFoam", "pimpleFoam", "potentialFoam", "checkMesh")


class MemSampler(threading.Thread):
    """Peak summed RSS (MB) of the OpenFOAM processes, sampled every few seconds."""

    def __init__(self, every=3.0, limit_mb=None, on_limit=None):
        super().__init__(daemon=True)
        self.every, self.peak, self.stop_flag = every, 0.0, False
        self.peak_by = {}
        self.limit_mb, self.on_limit, self.tripped = limit_mb, on_limit, False

    def run(self):
        while not self.stop_flag:
            try:
                out = subprocess.run(["ps", "-A", "-o", "rss=,comm="], capture_output=True, text=True).stdout
            except OSError:
                out = ""
            tot, by = 0.0, {}
            for ln in out.splitlines():
                parts = ln.strip().split(None, 1)
                if len(parts) == 2 and any(p in parts[1] for p in PROCS):
                    mb = float(parts[0]) / 1024
                    tot += mb
                    name = next(p for p in PROCS if p in parts[1])
                    by[name] = by.get(name, 0.0) + mb
            self.peak = max(self.peak, tot)
            for k, v in by.items():
                self.peak_by[k] = max(self.peak_by.get(k, 0.0), v)
            if self.limit_mb and tot > self.limit_mb and not self.tripped:
                self.tripped = True
                if self.on_limit:
                    self.on_limit()
            time.sleep(self.every)


def _dat(path):
    rows = []
    for ln in open(path):
        if ln.startswith("#") or not ln.strip():
            continue
        rows.append([float(x) for x in ln.replace("(", " ").replace(")", " ").split()])
    return np.array(rows)


def forces(case, name):
    a = _dat(next((case / "postProcessing" / name).glob("*/force.dat")))
    return a[:, 0], a[:, 1:4] * 2.0  # iteration, total force (N) for the FULL car (half x 2)


def residuals(case):
    path = next((case / "postProcessing" / "residuals").glob("*/solverInfo.dat"))
    hdr = [ln for ln in open(path) if ln.startswith("# Time")][0].lstrip("#").split()
    rows = []
    for ln in open(path):
        if ln.startswith("#") or not ln.strip():
            continue
        rows.append(ln.split())
    last = rows[-1]
    out = {}
    for i, h in enumerate(hdr):
        if h.endswith("_initial") and i < len(last):
            try:
                out[h[:-8]] = float(last[i])
            except ValueError:
                pass
    return out


def stage_times(case):
    t = {}
    p = case / "stages.txt"
    if p.exists():
        for ln in p.read_text().split("\n"):
            if ln.strip():
                s, k = ln.split()
                t[k] = int(s)
    out = {}
    if "mesh_start" in t and "mesh_end" in t:
        out["mesh_s"] = t["mesh_end"] - t["mesh_start"]
    if "solve_start" in t and "solve_end" in t:
        out["solve_s"] = t["solve_end"] - t["solve_start"]
    if "start" in t:
        out["total_s"] = max(t.values()) - t["start"]
    return out


def n_cells(case):
    for ln in open(case / "log.checkMesh"):
        if ln.strip().startswith("cells:"):
            return int(ln.split()[1])
    return None


def summarise_forces(it, f, speed):
    """Mean of the last AVG_ITERS iterations, and the convergence measures. The coefficients use the
    dynamic pressure at the case's own speed (m/s)."""
    q = 0.5 * RHO * speed**2  # Pa
    n = min(AVG_ITERS, len(it))
    drag, down = f[-n:, 0], -f[-n:, 2]
    half = n // 2
    res = {
        "drag_N": float(drag.mean()),
        "downforce_N": float(down.mean()),
        "side_N": float(f[-n:, 1].mean()),
        "CDA_m2": float(drag.mean() / q),
        "CLA_m2": float(down.mean() / q),
        "rel_std_downforce": float(down.std() / abs(down.mean())) if down.mean() else math.inf,
        "rel_std_drag": float(drag.std() / abs(drag.mean())),
        "rel_drift_downforce": float(abs(down[half:].mean() - down[:half].mean()) / abs(down.mean())) if down.mean() else math.inf,
        "rel_drift_drag": float(abs(drag[half:].mean() - drag[:half].mean()) / abs(drag.mean())),
        "iterations": int(it[-1]),
        "averaged_over": n,
    }
    return res


def balance(case, n=None):
    """Front/rear split of the downforce (lessons A10), from the pitching moment about the
    mid-wheelbase point on the ground (CofR (1.8, 0, 0)). With the aero load reacted at the two
    axles on the ground: Fz = Ff + Fr and My = 1.8 (Ff - Fr), forces positive up. Full car."""
    n = n or AVG_ITERS
    m = _dat(next((case / "postProcessing" / "forcesAll").glob("*/moment.dat")))
    f = _dat(next((case / "postProcessing" / "forcesAll").glob("*/force.dat")))
    my = 2.0 * m[-n:, 2].mean()
    fz = 2.0 * f[-n:, 3].mean()
    half_wb = 1.8
    ff = 0.5 * (fz + my / half_wb)
    fr = 0.5 * (fz - my / half_wb)
    down_f, down_r = -ff, -fr
    tot = down_f + down_r
    return {"downforce_front_N": float(down_f), "downforce_rear_N": float(down_r),
            "front_share": float(down_f / tot) if tot else float("nan")}


def yplus(case):
    """y+ min / max / area-weighted mean per wall patch at the last write (lessons B3)."""
    path = next((case / "postProcessing" / "yPlus1").glob("*/yPlus.dat"), None)
    if path is None:
        return {}
    rows = [ln.split() for ln in open(path) if ln.strip() and not ln.startswith("#")]
    if not rows:
        return {}
    last = rows[-1][0]
    return {r[1]: {"min": float(r[2]), "max": float(r[3]), "mean": float(r[4])} for r in rows if r[0] == last}


def wheel_contact(case):
    """Mean x-velocity of tyre faces near the ground; should match the ground speed (D-46)."""
    tdir = sorted((case / "postProcessing" / "surfacesOut").iterdir(), key=lambda p: float(p.name))[-1]
    m = read_polydata(tdir / "car.vtk")
    cent = np.array([m["points"][f].mean(0) for f in m["faces"]])
    ux = m["cell_data"]["U"][:, 0]
    out = {}
    for name, xc in (("front", 0.0), ("rear", 3.6)):
        sel = (cent[:, 2] < 0.03) & (np.abs(cent[:, 0] - xc) < 0.4) & (cent[:, 1] > 0.5)
        out[f"{name}_contact_ux"] = float(ux[sel].mean()) if sel.any() else float("nan")
    return out


def sanity(summary, end_iter):
    f = summary["forces"]["all"]
    checks = {
        "finished_all_iterations": f["iterations"] >= end_iter,
        "converged_forces": max(f["rel_std_downforce"], f["rel_std_drag"]) < CONVERGENCE["rel_std"]
        and max(f["rel_drift_downforce"], f["rel_drift_drag"]) < CONVERGENCE["rel_drift"],
        "converged_p_residual": summary["residuals"].get("p", 1.0) < CONVERGENCE["p_residual"],
        "downforce_points_down": f["downforce_N"] > 0,
        "CLA_in_band": BAND["CLA"][0] <= f["CLA_m2"] <= BAND["CLA"][1],
        "CDA_in_band": BAND["CDA"][0] <= f["CDA_m2"] <= BAND["CDA"][1],
        "L_over_D_in_band": BAND["L_over_D"][0] <= f["CLA_m2"] / f["CDA_m2"] <= BAND["L_over_D"][1],
    }
    wc, u = summary.get("wheel_contact", {}), summary["freestream_speed"]
    checks["wheel_contact_ok"] = all(0.8 * u < v < 1.1 * u for v in wc.values()) and len(wc) == 2
    checks["all_pass"] = all(checks.values())
    return checks


def _surface_npz(vtk_path, fields):
    m = read_polydata(vtk_path)
    faces = m["faces"]
    sizes = np.array([len(f) for f in faces], np.int32)
    conn = np.concatenate(faces).astype(np.int32)
    data = {"points": m["points"].astype(np.float32), "face_sizes": sizes, "face_conn": conn}
    for k in fields:
        if k in m["cell_data"]:
            data[k] = m["cell_data"][k].astype(np.float32)
        elif k in m["point_data"]:
            data["point_" + k] = m["point_data"][k].astype(np.float32)
    return data


def save_dataset(case, out, summary, histories):
    out.mkdir(parents=True, exist_ok=True)
    tdir = sorted((case / "postProcessing" / "surfacesOut").iterdir(), key=lambda p: float(p.name))[-1]
    np.savez_compressed(out / "surface.npz", **_surface_npz(tdir / "car.vtk", ["p", "wallShearStress", "yPlus",
                                                                              "pMean", "wallShearStressMean"]))
    planes = {}
    for nm in ("wake_x45", "sym_y0", "floor_z"):
        d = _surface_npz(tdir / f"{nm}.vtk", ["U", "p", "pTotal", "UMean", "pMean", "pTotalMean"])
        planes.update({f"{nm}/{k}": v for k, v in d.items()})
    np.savez_compressed(out / "planes.npz", **planes)
    with gzip.open(out / "forces.csv.gz", "wt") as g:
        g.write("iteration,all_x,all_y,all_z,body_x,body_y,body_z,wheels_x,wheels_y,wheels_z  # newtons, full car\n")
        it = histories["all"][0]
        cols = np.column_stack([it] + [histories[k][1] for k in ("all", "body", "wheels")])
        np.savetxt(g, cols, fmt="%.6g", delimiter=",")
    with tarfile.open(out / "logs.tar.gz", "w:gz") as tar:
        for p in sorted(case.glob("log.*")) + [case / "stages.txt", case / "system" / "controlDict",
                                                 case / "system" / "snappyHexMeshDict"]:
            if p.exists():
                tar.add(p, arcname=p.name if p.parent == case else f"system/{p.name}")
    (out / "summary.json").write_text(json.dumps(summary, indent=2))


def verify_saved(out):
    """Read the kept files back; True only if every one loads and is non-empty."""
    try:
        s = np.load(out / "surface.npz")
        assert len(s["points"]) > 0 and len(s["p"]) == len(s["face_sizes"])
        pl = np.load(out / "planes.npz")
        assert any(k.endswith("/U") or k.endswith("/point_U") for k in pl.files)
        with gzip.open(out / "forces.csv.gz", "rt") as g:
            assert len(g.read().splitlines()) > 10
        with tarfile.open(out / "logs.tar.gz") as tar:
            assert any(n == "log.simpleFoam" for n in tar.getnames())
        json.loads((out / "summary.json").read_text())
        return True
    except Exception:  # noqa: BLE001 - any failure means "not verified"
        return False


def geometry_hash(case):
    h = hashlib.sha256()
    for p in sorted((case / "constant" / "triSurface").glob("*.stl")):
        h.update(p.read_bytes())
    return h.hexdigest()


def run_case(case_id, params, h0, runs_root, data_root, end_iter=END_ITER, n_procs=N_PROCS, keep_scratch=False,
             mem_limit_mb=None, mesh_gate=True, speed=U_INF):
    """Run one case. mem_limit_mb: kill the run if the OpenFOAM processes together exceed it
    (used by the mesh study to find the largest level that fits in memory).
    mesh_gate: run the preflight's stage 2 between the mesh and the solver. A case the gate
    rejects is not solved; its summary says "rejected_at": "mesh" and it leaves rejected.json.
    speed: free-stream speed, m/s. It is recorded beside the parameters, never among them (cfd/speed.py)."""
    if not speed > 0:
        raise ValueError(f"speed must be positive, not {speed}")
    case = Path(runs_root) / case_id
    out = Path(data_root) / case_id
    meta = write_case(case, params, h0, end_iter=end_iter, n_procs=n_procs, speed=speed)
    ghash = geometry_hash(case)
    t0 = time.time()
    current = {}

    def _kill():
        import os
        import signal
        try:
            os.killpg(current["proc"].pid, signal.SIGTERM)
        except (KeyError, OSError):
            pass
        subprocess.run(["pkill", "-f", "snappyHexMesh|simpleFoam|potentialFoam|checkMesh"], capture_output=True)

    def _phase(name):
        current["proc"] = subprocess.Popen(["openfoam", "-c", f"./Allrun {name}"], cwd=case, stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, text=True, start_new_session=True)
        out_text, _ = current["proc"].communicate()
        return current["proc"].returncode, out_text or ""

    mem = MemSampler(limit_mb=mem_limit_mb, on_limit=_kill)
    mem.start()
    rc, stdout = _phase("mesh")
    gate = None
    if rc == 0 and not mem.tripped and mesh_gate:
        from carscript.preflight import stage2
        gate = stage2(case)
    if rc == 0 and not mem.tripped and not (gate and gate["reject"]):
        rc, more = _phase("solve")
        stdout += more
    wall = time.time() - t0
    mem.stop_flag = True
    mem.join(timeout=10)
    proc = current["proc"]
    proc.stdout_text = stdout
    summary = {
        "case_id": case_id,
        "params": params,
        "param_units": {k: v["unit"] for k, v in PARAMS.items()},
        "freestream_speed": float(speed),  # m/s; the hidden variable of studies/domains/racecar.json
        "h0_m": h0,
        "end_iter": end_iter,
        "n_procs": n_procs,
        "allrun_returncode": proc.returncode,
        "killed_for_memory": mem.tripped,
        "mem_limit_MB": mem_limit_mb,
        "wall_s": round(wall, 1),
        "stage_s": stage_times(case),
        "peak_rss_MB": round(mem.peak, 1),
        "peak_rss_MB_by_process": {k: round(v, 1) for k, v in mem.peak_by.items()},
        "geometry_sha256": ghash,
        "machine": platform.platform(),
        "boot_time_unix": boot_time(),
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "labels": {"forces": "measured (this CFD)", "CFD against reality": "not assessed"},
        **shape_id(),
        "omit": sorted(__import__("carscript.geometry", fromlist=["x"]).OMIT),
        "field_avg_start": __import__("cfd.case", fromlist=["x"]).FIELD_AVG_START,
        **meta,
    }
    if gate is not None:
        summary["preflight_mesh"] = gate
    if gate and gate["reject"]:
        out.mkdir(parents=True, exist_ok=True)
        summary["rejected_at"] = "mesh"
        summary["cells"] = gate["values"].get("cells")
        summary["kept_files_verified"] = False
        with tarfile.open(out / "logs.tar.gz", "w:gz") as tar:
            for p in sorted(case.glob("log.*")):
                tar.add(p, arcname=p.name)
        (out / "rejected.json").write_text(json.dumps(summary, indent=2))
        if not keep_scratch:
            shutil.rmtree(case, ignore_errors=True)
        return summary
    ok_run = proc.returncode == 0 and not mem.tripped
    if ok_run:
        hist = {k: forces(case, f"forces{k.capitalize()}") for k in ("all", "body", "wheels")}
        summary["cells"] = n_cells(case)
        st = summary["stage_s"]
        if st.get("solve_s") and summary["cells"]:
            summary["solve_s_per_iter"] = round(st["solve_s"] / end_iter, 3)
            summary["solve_s_per_iter_per_Mcell"] = round(st["solve_s"] / end_iter / (summary["cells"] / 1e6), 3)
        summary["residuals"] = residuals(case)
        summary["forces"] = {k: summarise_forces(*v, speed) for k, v in hist.items()}
        summary["wheel_contact"] = wheel_contact(case)
        summary["balance"] = balance(case)
        summary["yplus"] = yplus(case)
        summary["checks"] = sanity(summary, end_iter)
        save_dataset(case, out, summary, hist)
        verified = verify_saved(out)
    else:
        out.mkdir(parents=True, exist_ok=True)
        summary["error_tail"] = proc.stdout_text[-3000:]
        with tarfile.open(out / "logs.tar.gz", "w:gz") as tar:
            for p in sorted(case.glob("log.*")):
                tar.add(p, arcname=p.name)
        verified = False
        (out / "failed.json").write_text(json.dumps(summary, indent=2))
    summary["kept_files_verified"] = verified
    if verified:
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
    if not keep_scratch and (verified or not ok_run):
        shutil.rmtree(case, ignore_errors=True)
    return summary


def boot_time():
    """Unix time of the last boot (macOS sysctl), so cases before and after a restart can be told apart."""
    try:
        out = subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout
        return int(out.split("sec =")[1].split(",")[0])
    except (OSError, IndexError, ValueError):
        return None


def disk_free_gb(path="/"):
    return shutil.disk_usage(path).free / 1024**3


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--h0", type=float, default=0.32)
    ap.add_argument("--iters", type=int, default=END_ITER)
    ap.add_argument("--runs", default="/Users/vishnu/racecar/runs")
    ap.add_argument("--data", default="/Users/vishnu/racecar/dataset")
    ap.add_argument("--params", default=None, help="JSON object; default is the nominal car")
    ap.add_argument("--keep-scratch", action="store_true")
    ap.add_argument("--mem-limit-mb", type=float, default=None)
    ap.add_argument("--revision", default=None, help="shape revision to build (default: dims.SHAPE_REVISION)")
    ap.add_argument("--avg", type=int, default=0, help="average fields over the last N iterations (fieldAverage)")
    ap.add_argument("--speed", type=float, default=U_INF, help="free-stream speed, m/s (default: %(default)s, the training speed)")
    ap.add_argument("--omit", default="", help="comma-separated parts to leave out (isolation runs only): front_wing")
    a = ap.parse_args()
    from carscript import dims as _dims
    from carscript.dims import NOMINAL
    from cfd import case as _case

    if a.revision:
        _dims.SHAPE_REVISION = a.revision
    if a.avg:
        _case.FIELD_AVG_START = a.iters - a.avg
    if a.omit:
        from carscript import geometry as _geom
        _geom.OMIT = frozenset(x for x in a.omit.split(",") if x)
        assert _geom.OMIT <= {"front_wing"}, _geom.OMIT

    prm = dict(NOMINAL)
    if a.params:
        prm.update(json.loads(a.params))
    s = run_case(a.case_id, prm, a.h0, a.runs, a.data, end_iter=a.iters, keep_scratch=a.keep_scratch,
                 mem_limit_mb=a.mem_limit_mb, speed=a.speed)
    buf = io.StringIO()
    json.dump({k: s.get(k) for k in ("case_id", "freestream_speed", "cells", "wall_s", "stage_s", "peak_rss_MB", "killed_for_memory", "checks",
                                     "kept_files_verified")} | {"forces_all": s.get("forces", {}).get("all")}, buf, indent=1)
    print(buf.getvalue())
