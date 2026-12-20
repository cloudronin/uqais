# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Mesh-only trials of the wheel's prism layers with cfMesh (wheel-layer.md, W2c; D-96): no solve.

cfMesh meshes the inside of one closed surface. Here that is the wheel case's tunnel (the same
box and patch names as the blockMesh case) minus our own half wheel (cfd/wheel_benchmark.py,
W2a's 4.6 mm sink). W2a's refinement boxes become cfMesh cell sizes (h0 / 2^level), and the
wheel's surface gets level 5 (5.8 mm), as in W2a. Layers are asked for on the wheel only.

Graded like the snappyHexMesh trials: the car's mesh gate on checkMesh (carscript/preflight
stage2: S2, S3; S1 is read from cartesianMesh's own log, S4 does not apply to a lone wheel), and
the layer cover, measured from the mesh itself: for each wheel face, the height of the cell on it
(cell volume / face area). A face counts as resolved when that height is under 0.1 mm (mean y+
about 1.3 at W2a's measured shear, against 77 without layers).

    python -m cfd.wheel_cfmesh_trials <trial_name> key=value ...   # layers=16 first=2.5e-5 ratio=1.3
Keys: layers, first, ratio, featureAngle (surfaceFeatureEdges, degrees), optimiseLayer (0/1),
maxNumIterations (layer optimisation), allowDiscontinuity (0/1), minCellSize (m; the floor of
cfMesh's automatic refinement), surfLevel (the wheel's surface cells, h0 / 2^level; W2a: 5, 5.8 mm), quality=key:value,... (cfMesh's
meshQualitySettings: the targets its optimiser counts bad faces against, e.g. maxNonOrthogonality:75),
groundBox=xhalf_mm,zmax_mm,level (a thin box of finer cells on the ground under the contact, over
the wedge box's y span: |x| <= xhalf, 0 <= z <= zmax, cells h0 / 2^level; the wedge box is level 7),
post=improve (after cartesianMesh: cfMesh's improveMeshQuality, then improveSymmetryPlanes; as that
can leave points off the plane (g2: checkMesh refused the patch as not planar), every point of the
symmetryY patch is then set to the plane's own y by snap_symmetry, and the largest move is recorded
as symmetry_snap_m (g3: 1.0 mm); nLoops, qualityThreshold pass through to improveMeshQuality),
mesher=cartesianMesh|pMesh (cfMesh's hexahedral or polyhedral mesher, same meshDict),
geom=w2a|w2b (the wheel: W2a's 4.6 mm sink, or W2b's 2.08 mm step, D-93; each with its own boxes).
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from manifold3d import Manifold

from cfd import wheel_benchmark as WB
from cfd.breakdown import face_geometry
from cfd.wheel_layer_trials import memory_ok

ROOT = Path("/Users/vishnu/racecar/runs/wh_w2c_cfmesh")
PATCHES = ("inlet", "outlet", "ground", "top", "side", "symmetryY", "wheel_front")
TYPES = {"inlet": "patch", "outlet": "patch", "top": "patch", "side": "patch", "ground": "wall",
         "symmetryY": "symmetryPlane", "wheel_front": "wall"}


def domain_surface(case, v):
    """The fluid volume's closed surface, triangles grouped into named patches (ASCII STL)."""
    st, h0 = WB.settings(v, 2001)
    (x0, x1), (y0, y1), (z0, z1) = st["DOMAIN"]["x"], st["DOMAIN"]["y"], st["DOMAIN"]["z"]
    box = Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
    solid, zc = WB.wheel_solid(v["sink"], v["step"])
    fluid = box - solid.trim_by_plane([0, 1, 0], -0.02)       # the same half wheel as WB.write
    m = fluid.to_mesh()
    p = np.asarray(m.vert_properties)[:, :3].astype(float)
    tri = np.asarray(m.tri_verts)
    t = p[tri]
    tol = 1e-5                                             # m; the mesh comes back in float32
    on = lambda k, c: np.all(np.abs(t[:, :, k] - c) < tol, axis=1)   # noqa: E731
    name = np.full(len(tri), "wheel_front", dtype=object)
    for pn, k, c in (("inlet", 0, x0), ("outlet", 0, x1), ("symmetryY", 1, y0), ("side", 1, y1),
                     ("ground", 2, z0), ("top", 2, z1)):
        name[on(k, c)] = pn
    lines = []
    for pn in PATCHES:
        lines.append(f"solid {pn}")
        for tr in t[name == pn]:
            nrm = np.cross(tr[1] - tr[0], tr[2] - tr[0])
            nrm = nrm / (np.linalg.norm(nrm) or 1.0)
            lines.append(f" facet normal {nrm[0]:.6e} {nrm[1]:.6e} {nrm[2]:.6e}\n  outer loop")
            lines += [f"   vertex {a:.9e} {b:.9e} {c:.9e}" for a, b, c in tr]
            lines.append("  endloop\n endfacet")
        lines.append(f"endsolid {pn}")
    out = case / "constant/triSurface/domain.stl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    return {pn: int((name == pn).sum()) for pn in PATCHES}, st, h0, zc


def mesh_dict(st, h0, layers, first, ratio, opt=1, iters=5, disc=0, min_cell=None, s1=None, quality=None, ground=None):
    s1 = WB.VARIANTS["w2a"]["surf"][1] if s1 is None else s1
    # cfMesh picks the coarsest octree level whose cell is no larger than the size asked for. W2a's
    # sizes are h0 / 2^level exactly, and printing them to 6 digits can round them a hair below the
    # octree's own size, which costs a whole extra level (half the cell). Ask 1 % above instead.
    up = 1.01
    boxes = []
    for nm, lv, lo, hi in st["BOXES"]:
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        ln = [b - a for a, b in zip(lo, hi)]
        boxes.append(f"    {nm} {{ type box; cellSize {up * h0 / 2 ** lv:.6g}; centre ({c[0]:.6g} {c[1]:.6g} {c[2]:.6g}); "
                     f"lengthX {ln[0]:.6g}; lengthY {ln[1]:.6g}; lengthZ {ln[2]:.6g}; }}")
    if ground:                       # (xhalf mm, zmax mm, level) on the wedge box's y span
        xh, zm, lv = ground
        _, _, lo, hi = next(b for b in st["BOXES"] if b[0] == "wedge")
        boxes.append(f"    groundSliver {{ type box; cellSize {up * h0 / 2 ** lv:.6g}; centre (0 {(lo[1] + hi[1]) / 2:.6g} {zm / 2e3:.6g}); "
                     f"lengthX {2 * xh / 1e3:.6g}; lengthY {hi[1] - lo[1]:.6g}; lengthZ {zm / 1e3:.6g}; }}")
    ren = "\n".join(f"        {pn} {{ newName {pn}; type {TYPES[pn]}; }}" for pn in PATCHES)
    return f"""FoamFile {{ version 2.0; format ascii; class dictionary; object meshDict; }}
surfaceFile "constant/triSurface/domain.fms";
maxCellSize {h0:.6g};
{"" if min_cell is None else f"minCellSize {min_cell:.6g};{chr(10)}"}objectRefinements
{{
{chr(10).join(boxes)}
}}
localRefinement
{{
    wheel_front {{ cellSize {up * h0 / 2 ** s1:.6g}; }}
}}
boundaryLayers
{{
    patchBoundaryLayers
    {{
        wheel_front {{ nLayers {layers}; thicknessRatio {ratio}; maxFirstLayerThickness {first}; allowDiscontinuity {disc}; }}
    }}
    optimiseLayer {opt};
    optimisationParameters {{ nSmoothNormals 3; maxNumIterations {iters}; featureSizeFactor 0.4; reCalculateNormals 1; relThicknessTol 0.1; }}
}}
{"" if not quality else "meshQualitySettings { " + " ".join(f"{k} {x};" for k, x in quality) + " }" + chr(10)}renameBoundary
{{
    newPatchNames
    {{
{ren}
    }}
}}
"""


def _foam_list(path, kind=float):
    """Read an ascii OpenFOAM list file (points, owner, a field's internalField)."""
    t = Path(path).read_text()
    if "internalField" in t:
        t = t[t.index("internalField"):]
    m = re.search(r"\n(\d+)\s*\n\(", t)
    n, body = int(m.group(1)), t[m.end():]
    if kind is tuple:
        v = np.array(re.findall(r"\(([-\d.eE+]+) ([-\d.eE+]+) ([-\d.eE+]+)\)", body[: body.index("\n)")]), float)
    else:
        v = np.array(body[: body.index(")")].split(), kind)
    assert len(v) == n, (path, len(v), n)
    return v


def layer_cover(case, zc):
    pm = case / "constant/polyMesh"
    pts = _foam_list(pm / "points", tuple)
    owner = _foam_list(pm / "owner", int)
    bnd = (pm / "boundary").read_text()
    m = re.search(r"wheel_front\s*\{[^}]*nFaces\s+(\d+);[^}]*startFace\s+(\d+);", bnd)
    nf, sf = int(m.group(1)), int(m.group(2))
    ft = (pm / "faces").read_text()
    ft = ft[re.search(r"\n(\d+)\s*\n\(", ft).end():]
    # each face is n(a b c ...), on one line or, for long faces, spread over several lines
    tok = re.findall(r"\d+|\(|\)", ft)
    conn, i = [], 0
    while len(conn) < sf + nf:
        n = int(tok[i])
        conn.append(np.array(tok[i + 2: i + 2 + n], int))
        i += n + 3
    conn = conn[sf:]
    sz = np.array([len(c) for c in conn])
    av, cen = face_geometry(pts, sz, np.concatenate(conn))
    area = np.linalg.norm(av, axis=1)
    vol = _foam_list(next(f for f in (case / "constant/cellVolume", case / "0/cellVolume") if f.exists()))   # checkMesh -constant writes to constant/
    h = vol[owner[sf: sf + nf]] / area
    x, y, z = cen.T
    r = np.hypot(x, z - zc)
    th = np.degrees(np.arctan2(zc - z, -x)) % 360
    tread = (np.abs(y) < WB.W / 2 - WB.R_SH) & (r > WB.R - 0.01)
    side = y > WB.W / 2 - 0.006
    res = h < 1e-4
    rows = {}
    for nm, mk in (("all", np.ones_like(res)), ("tread", tread), ("shoulders", ~tread & ~side), ("outer face and recess", side)):
        rows[nm] = {"faces": int(mk.sum()), "resolved_share": round(float(res[mk].mean()), 3), "median_h_mm": round(float(np.median(h[mk]) * 1e3), 3)}
    for lo, hi in ((0, 45), (45, 75), (75, 95), (95, 135), (135, 315), (315, 360)):
        mk = tread & (th >= lo) & (th < hi)
        if mk.any():
            rows[f"tread {lo}-{hi}"] = {"faces": int(mk.sum()), "resolved_share": round(float(res[mk].mean()), 3),
                                        "median_h_mm": round(float(np.median(h[mk]) * 1e3), 3)}
    return rows


def snap_symmetry(case, y0):
    """Put every point of the symmetryY patch at y = y0 exactly; returns the largest move (m)."""
    pm = case / "constant/polyMesh"
    t = (pm / "points").read_text()
    head = t[: re.search(r"\n(\d+)\s*\n\(", t).end()]
    pts = _foam_list(pm / "points", tuple)
    bnd = (pm / "boundary").read_text()
    m = re.search(r"symmetryY\s*\{[^}]*nFaces\s+(\d+);[^}]*startFace\s+(\d+);", bnd)
    nf, sf = int(m.group(1)), int(m.group(2))
    ft = (pm / "faces").read_text()
    tok = re.findall(r"\d+|\(|\)", ft[re.search(r"\n(\d+)\s*\n\(", ft).end():])
    ids, i, k = set(), 0, 0
    while k < sf + nf:
        n = int(tok[i])
        if k >= sf:
            ids.update(int(x) for x in tok[i + 2: i + 2 + n])
        i += n + 3
        k += 1
    ids = np.array(sorted(ids))
    move = float(np.abs(pts[ids, 1] - y0).max())
    pts[ids, 1] = y0
    (pm / "points").write_text(head + "\n".join(f"({a:.12g} {b:.12g} {c:.12g})" for a, b, c in pts) + "\n)\n")
    return move


def mesh_case(case, v, featureAngle=60, disc=1):
    """The mesh of a solve with a cfMesh wheel variant (wheel_benchmark, "mesher": "cfmesh"):
    exactly a trial's commands and meshDict (layers, first, ratio from v["wall"]), then the same
    gate, then decomposePar. Returns (passes, record); the solve must not start unless it passes."""
    import time as _t
    layers, first, ratio = v["wall"]
    counts, st, h0, zc = domain_surface(case, v)
    (case / "system/meshDict").write_text(mesh_dict(st, h0, layers, first, ratio, disc=disc))
    cd = case / "system/controlDict"
    cd.write_text(cd.read_text().replace("writeFormat     binary;", "writeFormat     ascii;"))
    with (case / "stages.txt").open("a") as f:
        f.write(f"{int(_t.time())} start\n{int(_t.time())} mesh_start\n")
    subprocess.run(["openfoam", "-c",
                    f"surfaceFeatureEdges -angle {featureAngle} constant/triSurface/domain.stl constant/triSurface/domain.fms > log.surfaceFeatureEdges 2>&1\n"
                    "cartesianMesh > log.cartesianMesh 2>&1\n"], cwd=case)
    with (case / "stages.txt").open("a") as f:
        f.write(f"{int(_t.time())} mesh_end\n")
    subprocess.run(["openfoam", "-c", "checkMesh -constant -writeFields '(cellVolume)' > log.checkMesh 2>&1 || true"], cwd=case)
    cl = (case / "log.cartesianMesh").read_text(errors="replace") if (case / "log.cartesianMesh").exists() else ""
    from carscript.preflight import stage2
    g = stage2(case)
    rec = {"patch_triangles": counts, "cartesianMesh_ok": "\nEnd" in cl and "FOAM FATAL" not in cl}
    rec["gate_reject"] = [r for r in g["reject"] if not r.startswith(("S1", "S4"))] + ([] if rec["cartesianMesh_ok"] else ["S1 cartesianMesh did not finish"])
    rec["cover"] = layer_cover(case, zc) if not rec["gate_reject"] else None
    ok = not rec["gate_reject"] and rec["cover"]["all"]["resolved_share"] >= 0.60
    if ok:
        subprocess.run(["openfoam", "-c", "decomposePar -force > log.decomposePar 2>&1"], cwd=case, check=True)
    return ok, rec


def trial(name, **kw):
    ok, mem0 = memory_ok()
    if not ok:
        print(json.dumps({"trial": name, "started": False, "memory": mem0}))
        sys.exit(3)
    geom = kw.get("geom", "w2a")
    v = dict(WB.VARIANTS[geom])
    mesher = kw.get("mesher", "cartesianMesh")
    layers, first, ratio = int(kw.get("layers", 16)), float(kw.get("first", 2.5e-5)), float(kw.get("ratio", 1.3))
    case = ROOT / name
    WB.write(case, geom)                                    # controlDict, schemes, 0.orig: the variant's own
    counts, st, h0, zc = domain_surface(case, v)
    (case / "system/meshDict").write_text(mesh_dict(st, h0, layers, first, ratio, int(kw.get("optimiseLayer", 1)),
                                                    int(kw.get("maxNumIterations", 5)), int(kw.get("allowDiscontinuity", 0)),
                                                    float(kw["minCellSize"]) if "minCellSize" in kw else None,
                                                    int(kw["surfLevel"]) if "surfLevel" in kw else None,
                                                    [q.split(":") for q in kw["quality"].split(",")] if "quality" in kw else None,
                                                    tuple(float(x) for x in kw["groundBox"].split(",")) if "groundBox" in kw else None))
    cd = case / "system/controlDict"
    cd.write_text(cd.read_text().replace("writeFormat     binary;", "writeFormat     ascii;"))
    ang = kw.get("featureAngle", 30)
    script = (f"surfaceFeatureEdges -angle {ang} constant/triSurface/domain.stl constant/triSurface/domain.fms > log.surfaceFeatureEdges 2>&1\n"
              f"{mesher} > log.{mesher} 2>&1\n")
    if kw.get("post") == "improve":
        opts = " ".join(f"-{k} {kw[k]}" for k in ("nLoops", "qualityThreshold") if k in kw)
        script += (f"improveMeshQuality {opts} > log.improveMeshQuality 2>&1\n"
                   "improveSymmetryPlanes > log.improveSymmetryPlanes 2>&1\n")
    check = "checkMesh -constant -writeFields '(cellVolume)' > log.checkMesh 2>&1 || true\n"
    (case / "Allmesh-cf").write_text("#!/bin/sh\ncd \"${0%/*}\" || exit 1\n" + script + check)
    (case / "Allmesh-cf").chmod(0o755)
    import cfd.run_case as RC
    from cfd.run_case import MemSampler
    RC.PROCS = tuple(dict.fromkeys(RC.PROCS + ("cartesianMesh", "pMesh", "surfaceFeatureEdges", "improveMeshQuality", "improveSymmetryPlanes")))   # sample cfMesh too
    mem = MemSampler()
    mem.start()
    t0 = time.time()
    # run the commands in the openfoam shell itself, not through Allmesh-cf's #!/bin/sh: macOS drops
    # DYLD_LIBRARY_PATH for /bin/sh, and cfMesh, built into the user folders, finds OpenFOAM's own
    # libraries only through it
    subprocess.run(["openfoam", "-c", script], cwd=case)
    out = {"trial": name, "layers": layers, "first_m": first, "ratio": ratio, "extra": kw, "patch_triangles": counts}
    if kw.get("post") == "improve" and (case / "constant/polyMesh/points").exists():
        out["symmetry_snap_m"] = snap_symmetry(case, st["DOMAIN"]["y"][0])
    subprocess.run(["openfoam", "-c", check], cwd=case)
    mem.stop_flag = True
    cl = (case / f"log.{mesher}").read_text(errors="replace") if (case / f"log.{mesher}").exists() else ""
    out["cartesianMesh_ok"] = "\nEnd" in cl and "FOAM FATAL" not in cl
    cm = (case / "log.checkMesh").read_text(errors="replace") if (case / "log.checkMesh").exists() else ""
    c = re.search(r"cells:\s+(\d+)", cm)
    out["cells"] = int(c.group(1)) if c else None
    out["checkMesh_ok"] = "Mesh OK." in cm
    from carscript.preflight import stage2
    g = stage2(case)
    out["gate_reject"] = [r for r in g["reject"] if not r.startswith(("S1", "S4"))] + ([] if out["cartesianMesh_ok"] else [f"S1 {mesher} did not finish"])
    out["gate_warn"] = [w for w in g["warn"] if not w.startswith("S6")]
    try:
        out["cover"] = layer_cover(case, zc) if out["cells"] else None
    except Exception as e:                                  # reported, not hidden
        out["cover"] = f"not measured: {e!r}"
    out["peak_rss_MB"] = round(max((v for k, v in mem.peak_by.items() if "Foam" not in k), default=0.0), 1)
    out["minutes"] = round((time.time() - t0) / 60, 2)
    out["memory_before"] = mem0
    cov = out["cover"]["all"]["resolved_share"] if isinstance(out["cover"], dict) else 0
    out["passes_gate"] = not out["gate_reject"] and cov >= 0.60
    with (ROOT / "trials.jsonl").open("a") as f:
        f.write(json.dumps(out) + "\n")
    print(json.dumps(out))
    return out


if __name__ == "__main__":
    name, *pairs = sys.argv[1:]
    trial(name, **dict(p.split("=", 1) for p in pairs))
