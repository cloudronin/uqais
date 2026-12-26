# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Run one case end to end, check it, keep only what the dataset needs, delete the scratch.

Kept per case (the dataset): summary.json, forces.csv.gz, surface.npz (car surface mesh with
p, wall shear stress and y+ per face), planes.npz (wake, symmetry and underfloor planes),
logs.tar.gz (the solver logs). Everything else (the volume mesh, processor directories,
volume fields) is scratch and is deleted once the kept files are written and read back.

A case runs on one of two OpenFOAM lines (cfd/case.py, D-106): the openfoam.com line, the default,
or the openfoam.org line (`--line foundation`). The readers here take either line's output files and
return the same numbers in the same units. summary.json records the line and the version that ran;
no version is fixed in the code (cfd/line_check.py finds which ones work).
"""

import gzip
import hashlib
import io
import json
import math
import os
import platform
import re
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path

import numpy as np

from carscript.dims import PARAMS, shape_id
from cfd import average
from cfd.case import AVG_ITERS, END_ITER, LINE, LINES, N_PROCS, PLANE_BOUNDS, RHO, SOLVER, write_case
from cfd.speed import U_INF
from cfd.vtkio import read_polydata

# Plausibility band, written down before any of our cases ran (H0.5, source D-30).
# Full-car values (the half-car forces doubled). Areas in m^2.
BAND = {
    "CLA": (1.0, 6.0),    # downforce coefficient times area, positive = downforce
    "CDA": (0.5, 2.0),    # drag coefficient times area
    "L_over_D": (1.0, 5.0),
}
CONVERGENCE = {"p_residual": 1e-2}  # D-45; the forces are judged by their average, D-105 (cfd/average.py)

PROCS = ("snappyHexMesh", "simpleFoam", "pimpleFoam", "potentialFoam", "checkMesh", "foamRun", "splitMeshRegions")
# The openfoam.org line has no wrapper command: its etc/bashrc is sourced first. FOUNDATION_BASHRC
# names that file for the version to run (for example the one under an installed pack or a source
# build). Unset, the case runs in the environment the caller already has.
FOUNDATION_BASHRC = os.environ.get("FOUNDATION_BASHRC")


def launch(line, script):
    """The command that runs a shell script line inside one OpenFOAM line's environment (D-106)."""
    if line == "foundation":
        return ["bash", "-c", f'. "{FOUNDATION_BASHRC}" && {script}' if FOUNDATION_BASHRC else script]
    return ["openfoam", "-c", script]


def openfoam_version(case):
    """The version and build that ran, from the banner every OpenFOAM program prints at the top of
    its log ("Version: 12", or "Version: 2606" with "Build: ..." on the other line). None where no log
    has one. Recorded so that the versions a line is supported on come from runs, not from a list."""
    out = {"version": None, "build": None}
    for name in ("log.blockMesh", "log.checkMesh", *(f"log.{s}" for s in SOLVER.values())):
        p = Path(case) / name
        if not p.exists():
            continue
        head = p.read_text(errors="replace")[:3000]
        for key, pat in (("version", r"Version:\s+(\S+)"), ("build", r"Build\s*:\s+(\S+)")):
            m = re.search(pat, head)
            if m and out[key] is None:
                out[key] = m.group(1)
        if out["version"]:
            break
    return out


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


def _history(case, name, filename):
    """A function object's rows over the whole run. Each continuation of the solver writes its own
    time folder; where two overlap, the later one is kept."""
    parts = sorted((case / "postProcessing" / name).glob(f"*/{filename}"), key=lambda p: float(p.parent.name))
    out = None
    for p in parts:
        a = _dat(p)
        if len(a):
            out = a if out is None else np.vstack([out[out[:, 0] < a[0, 0]], a])
    if out is None:
        raise FileNotFoundError(f"no {filename} under {case / 'postProcessing' / name}")
    return out


def _latest(case, name, filename):
    """The file of the last solver run, or None."""
    return max((case / "postProcessing" / name).glob(f"*/{filename}"), key=lambda p: float(p.parent.name), default=None)


def _foundation_layout(case, name):
    """True where the forces were written by OpenFOAM 12: one forces.dat, not force.dat and moment.dat."""
    return any((case / "postProcessing" / name).glob("*/forces.dat"))


def _foundation_forces(case, name):
    """OpenFOAM 12's forces.dat: iteration, then force (pressure, viscous) and moment (pressure,
    viscous), three components each. Returns iteration, total force, total moment (half car)."""
    a = _history(case, name, "forces.dat")
    if a.shape[1] != 13:
        raise ValueError(f"{name}/forces.dat has {a.shape[1]} columns, expected 13 (time, 2 force parts, 2 moment parts)")
    a = a[a[:, 0] > 0]   # that line also writes a row before the first iteration (measured on version 12); v2606 does not
    return a[:, 0], a[:, 1:4] + a[:, 4:7], a[:, 7:10] + a[:, 10:13]


def forces(case, name):
    if _foundation_layout(case, name):
        it, f, _ = _foundation_forces(case, name)
        return it, f * 2.0
    a = _history(case, name, "force.dat")
    return a[:, 0], a[:, 1:4] * 2.0  # iteration, total force (N) for the FULL car (half x 2)


def residuals(case):
    """Initial residuals at the last iteration, by field (U by component), from either line's file."""
    path = _latest(case, "residuals", "residuals.dat")
    if path is not None:   # OpenFOAM 12: "# Time Ux Uy Uz p k omega", one initial residual per column
        lines = open(path).read().splitlines()
        hdr = [ln for ln in lines if ln.startswith("# Time")][-1].lstrip("#").split()
        last = [ln for ln in lines if ln.strip() and not ln.startswith("#")][-1].split()
        out = {}
        for h, v in zip(hdr[1:], last[1:]):
            try:
                out[h] = float(v)
            except ValueError:   # "N/A": the field was not solved
                pass
        return out
    path = _latest(case, "residuals", "solverInfo.dat")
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
    """Seconds per stage; solve_s adds up the first solve and its continuations."""
    t, solve, begun = {}, 0, None
    p = case / "stages.txt"
    if p.exists():
        for ln in p.read_text().split("\n"):
            if ln.strip():
                s, k = ln.split()
                t[k] = int(s)
                if k == "solve_start":
                    begun = int(s)
                elif k == "solve_end" and begun is not None:
                    solve, begun = solve + int(s) - begun, None
    out = {}
    if "mesh_start" in t and "mesh_end" in t:
        out["mesh_s"] = t["mesh_end"] - t["mesh_start"]
    if "solve_end" in t:
        out["solve_s"] = solve
    if "start" in t:
        out["total_s"] = max(t.values()) - t["start"]
    return out


def n_cells(case):
    for ln in open(case / "log.checkMesh"):
        if ln.strip().startswith("cells:"):
            return int(ln.split()[1])
    return None


def averaged_rows(it):
    """How many of the last iterations the reported forces average: the window of the average rule
    (D-105), or the last AVG_ITERS when the run is too short for it."""
    sel = average.window(it)
    return min(AVG_ITERS, len(it)) if sel is None else int(sel.sum())


def summarise_forces(it, f, speed):
    """Mean over the averaging window, and the scatter over the last AVG_ITERS iterations (recorded,
    not graded, since D-105). The coefficients use the dynamic pressure at the case's own speed (m/s)."""
    q = 0.5 * RHO * speed**2  # Pa
    n = averaged_rows(it)
    drag, down, side = f[-n:, 0], -f[-n:, 2], f[-n:, 1]
    last = min(AVG_ITERS, len(it))
    drag_l, down_l = f[-last:, 0], -f[-last:, 2]
    half = last // 2
    res = {
        "drag_N": float(drag.mean()),
        "downforce_N": float(down.mean()),
        "side_N": float(side.mean()),
        "CDA_m2": float(drag.mean() / q),
        "CLA_m2": float(down.mean() / q),
        "rel_std_downforce": float(down_l.std() / abs(down_l.mean())) if down_l.mean() else math.inf,
        "rel_std_drag": float(drag_l.std() / abs(drag_l.mean())),
        "rel_drift_downforce": float(abs(down_l[half:].mean() - down_l[:half].mean()) / abs(down_l.mean())) if down_l.mean() else math.inf,
        "rel_drift_drag": float(abs(drag_l[half:].mean() - drag_l[:half].mean()) / abs(drag_l.mean())),
        "scatter_over_last": last,
        "iterations": int(it[-1]),
        "averaged_over": n,
    }
    return res


def balance(case, n=None):
    """Front/rear split of the downforce (lessons A10), from the pitching moment about the
    mid-wheelbase point on the ground (CofR (1.8, 0, 0)). With the aero load reacted at the two
    axles on the ground: Fz = Ff + Fr and My = 1.8 (Ff - Fr), forces positive up. Full car."""
    if _foundation_layout(case, "forcesAll"):
        it, force, moment = _foundation_forces(case, "forcesAll")
        f, m = np.column_stack([it, force]), np.column_stack([it, moment])
    else:
        m = _history(case, "forcesAll", "moment.dat")
        f = _history(case, "forcesAll", "force.dat")
    n = n or averaged_rows(f[:, 0])     # the same iterations as the reported downforce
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
    path = _latest(case, "yPlus1", "yPlus.dat")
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
        "converged_forces": bool(summary["average"]["passes"]),   # the average rule, D-105
        "converged_p_residual": summary["residuals"].get("p", 1.0) < CONVERGENCE["p_residual"],
        "downforce_points_down": f["downforce_N"] > 0,
        "CLA_in_band": BAND["CLA"][0] <= f["CLA_m2"] <= BAND["CLA"][1],
        "CDA_in_band": BAND["CDA"][0] <= f["CDA_m2"] <= BAND["CDA"][1],
        "L_over_D_in_band": BAND["L_over_D"][0] <= f["CLA_m2"] / f["CDA_m2"] <= BAND["L_over_D"][1],
    }
    wc, u = summary.get("wheel_contact", {}), summary["freestream_speed"]
    checks["wheel_contact_ok"] = all(0.8 * u < v < 1.1 * u for v in wc.values()) and len(wc) == 2
    if "field_average" in summary:
        checks["field_average_complete"] = summary["field_average"]["complete"]
    checks["all_pass"] = all(checks.values())
    return checks


def _crop(m, lo, hi):
    """Keep the faces whose centre lies in the box lo..hi, and only their points. OpenFOAM 12's cut
    planes span the whole domain; v2606's are cut to the same box by the solver (cfd/case.py PLANES)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    pts = m["points"]
    keep = np.array([bool(np.all((c := pts[f].mean(0)) >= lo) and np.all(c <= hi)) for f in m["faces"]], bool)
    used = np.unique(np.concatenate([m["faces"][i] for i in np.flatnonzero(keep)])) if keep.any() else np.zeros(0, int)
    new = np.full(len(pts), -1, np.int64)
    new[used] = np.arange(len(used))
    return {"points": pts[used], "faces": [new[m["faces"][i]] for i in np.flatnonzero(keep)],
            "cell_data": {k: v[keep] for k, v in m["cell_data"].items()},
            "point_data": {k: v[used] for k, v in m["point_data"].items()}}


def _surface_npz(vtk_path, fields, bounds=None):
    m = read_polydata(vtk_path)
    if bounds is not None:
        m = _crop(m, *bounds)
    faces = m["faces"]
    if not faces:
        raise ValueError(f"{vtk_path}: no faces" + (" inside the kept box" if bounds is not None else ""))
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
    crop = summary.get("openfoam_line") == "foundation"   # its planes come uncut (cfd/case.py PLANES)
    tdir = sorted((case / "postProcessing" / "surfacesOut").iterdir(), key=lambda p: float(p.name))[-1]
    np.savez_compressed(out / "surface.npz", **_surface_npz(tdir / "car.vtk", ["p", "wallShearStress", "yPlus",
                                                                              "pMean", "wallShearStressMean"]))
    planes = {}
    for nm in ("wake_x45", "sym_y0", "floor_z"):
        d = _surface_npz(tdir / f"{nm}.vtk", ["U", "p", "pTotal", "UMean", "pMean", "pTotalMean"],
                         bounds=PLANE_BOUNDS[nm] if crop else None)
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
            assert any(n in {f"log.{s}" for s in SOLVER.values()} for n in tar.getnames())
        if json.loads((out / "summary.json").read_text()).get("field_avg_start") is not None:
            assert len(s["pMean"]) == len(s["wallShearStressMean"]) == len(s["p"])
        return True
    except Exception:  # noqa: BLE001 - any failure means "not verified"
        return False


def set_end_time(case, end):
    """Point the case at a later last iteration. It is also the write interval, as write_case sets it:
    the solver counts iterations from 0 across continuations, so it writes once, at the end."""
    p = case / "system" / "controlDict"
    text = p.read_text()
    for key in ("endTime", "writeInterval"):
        text, n = re.subn(rf"^({key}\s+)\d+;", rf"\g<1>{end};", text, flags=re.M)
        if n != 1:
            raise ValueError(f"{p}: {n} top-level {key} entries, expected 1")
    p.write_text(text)


def drop_fields(case, iteration):
    """Delete the solver fields of an earlier end point, once a continuation has written later ones."""
    for d in case.glob("processor*"):
        if any(t.name.isdigit() and int(t.name) > iteration for t in d.iterdir()):
            shutil.rmtree(d / str(iteration), ignore_errors=True)


def field_average(case, start, end):
    """How many iterations each saved field average covers, from the state OpenFOAM keeps beside the last
    written fields (in one file of all function objects, or on the openfoam.org line in one of its own).
    "complete" is False if any average does not cover every iteration from start to end:
    a continuation that restarts the averages says so only in the solver's log (h05l_long)."""
    state = case / "processor0" / str(end) / "uniform"
    files = [state / "functionObjects" / "functionObjectProperties", state / "fieldAverage1Properties"]
    text = "".join(p.read_text(errors="replace") for p in files if p.exists())
    n = {k: int(v) for k, v in re.findall(r"(\w+)\s*\{\s*totalIter\s+(\d+);", text)}
    want = end - start + 1
    return {"window": [start, end], "iterations": n,
            "complete": {"p", "wallShearStress"} <= set(n) and all(v == want for v in n.values())}


def geometry_hash(case):
    h = hashlib.sha256()
    for p in sorted((case / "constant" / "triSurface").glob("*.stl")):
        h.update(p.read_bytes())
    return h.hexdigest()


def run_case(case_id, params, h0, runs_root, data_root, end_iter=END_ITER, n_procs=N_PROCS, keep_scratch=False,
             mem_limit_mb=None, mesh_gate=True, speed=U_INF, max_iter=None, line=None, avg_fields=False):
    """Run one case. mem_limit_mb: kill the run if the OpenFOAM processes together exceed it
    (used by the mesh study to find the largest level that fits in memory).
    mesh_gate: run the preflight's stage 2 between the mesh and the solver. A case the gate
    rejects is not solved; its summary says "rejected_at": "mesh" and it leaves rejected.json.
    speed: free-stream speed, m/s. It is recorded beside the parameters, never among them (cfd/speed.py).
    max_iter: if set, a case whose average misses the rule D-105 after end_iter iterations continues,
    average.CHECK_EVERY at a time, until it passes or has run max_iter. None: every case stops at end_iter.
    line: the OpenFOAM line to write the case for and run it with, a key of cfd.case.LINES (default LINE).
    avg_fields: also save the surface pressure, wall shear stress and plane fields averaged over the same
    iterations as the forces (from average.WINDOW_START + 1 to the end), whatever length the case runs."""
    if not speed > 0:
        raise ValueError(f"speed must be positive, not {speed}")
    line = LINE if line is None else line
    if line not in LINES:
        raise ValueError(f"line must be one of {sorted(LINES)}, not {line!r}")
    from cfd import case as _case
    window_start = average.WINDOW_START + 1
    avg_start = window_start if avg_fields else _case.FIELD_AVG_START
    if max_iter is not None and avg_start not in (None, window_start):
        raise ValueError(f"with max_iter the fields average the iterations the forces do, from {window_start}, not {avg_start}")
    if avg_start is not None and avg_start >= end_iter:
        raise ValueError(f"no field average: it would start at iteration {avg_start} of {end_iter}")
    case = Path(runs_root) / case_id
    out = Path(data_root) / case_id
    meta = write_case(case, params, h0, end_iter=end_iter, n_procs=n_procs, speed=speed, line=line,
                      field_avg_start=avg_start)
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
        subprocess.run(["pkill", "-f", "snappyHexMesh|simpleFoam|potentialFoam|checkMesh|foamRun"], capture_output=True)

    def _phase(name):
        current["proc"] = subprocess.Popen(launch(line, f"./Allrun {name}"), cwd=case, stdout=subprocess.PIPE,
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
        end = end_iter
        while max_iter is not None and rc == 0 and not mem.tripped and end < max_iter \
                and not average.judge(*forces(case, "forcesAll"), speed)["passes"]:
            before, end = end, min(end + average.CHECK_EVERY, max_iter)
            set_end_time(case, end)
            rc, more = _phase(f"continue {end}")
            stdout += more
            if rc == 0:
                drop_fields(case, before)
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
        "max_iter": max_iter,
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
        "openfoam_line": line,
        "openfoam": LINES[line],
        "openfoam_version": openfoam_version(case)["version"],   # read from the logs: the version that ran
        "openfoam_build": openfoam_version(case)["build"],
        "boot_time_unix": boot_time(),
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "labels": {"forces": "measured (this CFD)", "CFD against reality": "not assessed"},
        **shape_id(),
        "omit": sorted(__import__("carscript.geometry", fromlist=["x"]).OMIT),
        "field_avg_start": avg_start,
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
            ran = int(hist["all"][0][-1])
            summary["solve_s_per_iter"] = round(st["solve_s"] / ran, 3)
            summary["solve_s_per_iter_per_Mcell"] = round(st["solve_s"] / ran / (summary["cells"] / 1e6), 3)
        summary["residuals"] = residuals(case)
        summary["forces"] = {k: summarise_forces(*v, speed) for k, v in hist.items()}
        summary["average"] = average.judge(*hist["all"], speed)
        summary["wheel_contact"] = wheel_contact(case)
        summary["balance"] = balance(case)
        summary["yplus"] = yplus(case)
        if avg_start is not None:
            summary["field_average"] = field_average(case, avg_start, int(hist["all"][0][-1]))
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
    ap.add_argument("--max-iters", type=int, default=None, help="let a case whose average misses the rule D-105 run on "
                    f"to this many iterations (the batch uses {average.MAX_ITER}; use the same for the hidden-speed cases)")
    ap.add_argument("--params", default=None, help="JSON object; default is the nominal car")
    ap.add_argument("--keep-scratch", action="store_true")
    ap.add_argument("--mem-limit-mb", type=float, default=None)
    ap.add_argument("--revision", default=None, help="shape revision to build (default: dims.SHAPE_REVISION)")
    ap.add_argument("--avg", type=int, default=0, help="average fields over the last N iterations (fieldAverage)")
    ap.add_argument("--avg-fields", action="store_true", help="average fields over the same iterations as the forces "
                    "(rule D-105); works with --max-iters")
    ap.add_argument("--speed", type=float, default=U_INF, help="free-stream speed, m/s (default: %(default)s, the training speed)")
    ap.add_argument("--omit", default="", help="comma-separated parts to leave out (isolation runs only): front_wing")
    ap.add_argument("--line", choices=sorted(LINES), default=LINE,
                    help="OpenFOAM line to write the case for and run it with (default: %(default)s), D-106")
    a = ap.parse_args()
    from carscript import dims as _dims
    from carscript.dims import NOMINAL
    from cfd import case as _case

    if a.revision:
        _dims.SHAPE_REVISION = a.revision
    if a.avg and a.avg_fields:
        ap.error("--avg and --avg-fields are two different windows; give one")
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
                 mem_limit_mb=a.mem_limit_mb, speed=a.speed, max_iter=a.max_iters, line=a.line,
                 avg_fields=a.avg_fields)
    buf = io.StringIO()
    json.dump({k: s.get(k) for k in ("case_id", "openfoam_line", "openfoam_version", "freestream_speed", "cells", "wall_s", "stage_s", "peak_rss_MB", "killed_for_memory", "checks", "average",
                                     "kept_files_verified")} | {"forces_all": s.get("forces", {}).get("all")}, buf, indent=1)
    print(buf.getvalue())
