# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Mesh-only trials of prism layers on the wheel (wheel-layer.md, W2c): no solve.

Each trial writes the W2c case, changes only snappyHexMesh's layer settings, runs `Allrun mesh`
(blockMesh, snappyHexMesh, checkMesh) and records the cells, checkMesh's verdict, the share of the
wheel's faces extruded, the mean number of layers and the stack's share of its target thickness,
and the peak memory. One trial at a time. Before each, a memory guard: if macOS reports memory
pressure above normal, or less than 25 % of memory free, the trial is not started (exit code 3),
so a whole-car run alongside is not slowed into swap.

    python -m cfd.wheel_layer_trials <trial_name> key=value ...   # e.g. layers=8 first=5e-5
Keys: layers, first, ratio, surf (wheel surface levels, e.g. 5,6), minThickness, featureAngle, nGrow, maxThicknessToMedialRatio,
minMedialAxisAngle, nRelaxedIter, slipFeatureAngle; relaxed=key:value,... adds a relaxed
mesh-quality set (meshQualityControls) used after nRelaxedIter layer iterations.
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from cfd import wheel_benchmark as WB

ROOT = Path("/Users/vishnu/racecar/runs/wh_w2c_trials")


def memory_ok():
    lvl = int(subprocess.run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True).stdout)
    free = re.search(r"free percentage: (\d+)%", subprocess.run(["memory_pressure"], capture_output=True, text=True).stdout)
    free = int(free.group(1)) if free else 0
    return lvl == 1 and free >= 25, {"pressure_level": lvl, "free_pct": free}


def _set(text, key, value):
    pat = rf"(\n\s*{key}\s+)[^;]*;"
    if re.search(pat, text):
        return re.sub(pat, rf"\g<1>{value};", text, count=1)
    return text.replace("addLayersControls\n{", f"addLayersControls\n{{\n    {key} {value};", 1)


def trial(name, **kw):
    ok, mem0 = memory_ok()
    if not ok:
        print(json.dumps({"trial": name, "started": False, "memory": mem0}))
        sys.exit(3)
    v = dict(WB.VARIANTS["w2c"])
    n, first, ratio = v["wall"]
    n, first, ratio = int(kw.pop("layers", n)), float(kw.pop("first", first)), float(kw.pop("ratio", ratio))
    v["wall"] = (n, first, ratio)
    if "surf" in kw:                      # wheel surface refinement levels, e.g. surf=5,6
        v["surf"] = tuple(int(x) for x in kw.pop("surf").split(","))
    WB.VARIANTS["trial"] = v
    case = ROOT / name
    WB.write(case, "trial")
    d = case / "system/snappyHexMeshDict"
    t = d.read_text()
    for key, value in kw.items():
        if key == "relaxed":     # relaxed mesh-quality set for layer addition, e.g. maxNonOrtho:75,minDeterminant:1e-6
            body = " ".join(f"{k} {x};" for k, x in (kv.split(":") for kv in value.split(",")))
            t = t.replace("meshQualityControls\n{", f"meshQualityControls\n{{\n    relaxed {{ {body} }}", 1)
        else:
            t = _set(t, key, value)
    d.write_text(t)
    from cfd.run_case import MemSampler
    mem = MemSampler()
    mem.start()
    t0 = time.time()
    subprocess.run(["openfoam", "-c", "./Allrun mesh"], cwd=case)
    mem.stop_flag = True
    log = (case / "log.snappyHexMesh").read_text()
    ext = re.findall(r"Extruding (\d+) out of (\d+) faces", log)
    row = re.search(r"\n(wheel_front)\s+(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.eE+-]+)\s+([\d.]+)", log)
    cm = (case / "log.checkMesh").read_text()
    failed = re.search(r"Failed (\d+) mesh checks", cm)
    neg = re.search(r"Number of negative volume cells: (\d+)", cm)
    cells = re.search(r"cells:\s+(\d+)", cm)
    out = {"trial": name, "layers": n, "first_m": first, "ratio": ratio, "extra": kw,
           "cells": int(cells.group(1)) if cells else None,
           "checkMesh_ok": "Mesh OK." in cm, "checks_failed": int(failed.group(1)) if failed else 0,
           "negative_cells": int(neg.group(1)) if neg else 0,
           "face_share_extruded": round(int(ext[-1][0]) / int(ext[-1][1]), 3) if ext else None,
           "mean_layers": float(row.group(4)) if row else None,
           "thickness_pct": float(row.group(6)) if row else None,
           # this trial's own processes only: h05f's solver may be running alongside
           "peak_rss_MB": round(max((v for k, v in mem.peak_by.items() if "Foam" not in k), default=0.0), 1),
           "minutes": round((time.time() - t0) / 60, 2),
           "memory_before": mem0}
    from carscript.preflight import stage2
    g = stage2(case)
    out["gate_reject"] = [r for r in g["reject"] if not r.startswith("S4")]   # S4: car patches, not here
    out["gate_warn"] = g["warn"]
    out["passes_gate"] = not out["gate_reject"] and (out["face_share_extruded"] or 0) >= 0.60
    with (ROOT / "trials.jsonl").open("a") as f:
        f.write(json.dumps(out) + "\n")
    print(json.dumps(out))
    return out


if __name__ == "__main__":
    name, *pairs = sys.argv[1:]
    trial(name, **dict(p.split("=", 1) for p in pairs))
