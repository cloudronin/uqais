# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Preflight: the checks every variant must pass before its CFD runs (Vishnu, 2026-12-06).

A variant that fails a **reject** check is not run. The batch replaces it with the next case of
the same pool from the reserve list (reserve.csv, drawn with its own seed and committed before
any batch case ran) and logs both. A **warn** check never stops a case; it is written into the
case's record so the analysis can look at it.

What a check may reject on, and what it may not:
  - It may reject on validity only: the geometry is broken, a parameter-dependent rule is
    broken, or the mesh cannot be trusted.
  - It may never reject on expected aerodynamics ("this one will make little downforce").
    Doing so would bias the dataset the surrogate learns from.

Stage 1, geometry and rules (seconds; no OpenFOAM). Built in the car's own frame, in mm:
  P1  reject  the parameters lie in the declared box (D-20..D-24)
  P2  reject  the car builds (no kernel error, no float32 pinch the nudges cannot clear, D-60)
  P3  reject  gate H0.3 passes: watertight, one piece per part, gaps, ground contact, drum
              overlap (carscript/check.py)
  R1  reject  rear main plane and flap inside RV-RW-PROFILES (A1-28.1, 28.2)
  R2  reject  front main plane and flap inside RV-FW-PROFILES, as far as the text defines it
              without the §21.7-21.8 trim of the low centre part (A1-21.1-21.6, 21.10-21.13).
              Tested on the vertices and on points spread over every face (D-99).
  R2b reject  front endplate and tip inside RV-FW-EP / RV-FW-TIP (A1-21.13-21.15), on the same
              surface points (D-100)
              Only the flap moves with a parameter; the main plane is checked once per car anyway.
  R3  reject  diffuser roof under the A1-5.12 line and at or below Z=310 at XR=450 (D-24). With D-104 on
              revision D or later: the donor floor (the floor in the car) has no volume outside
              RV-FLOOR-BODY outside the bib's block (under 1 cm3), which includes the A1-5.12 trim (before
              D-104, R3 tested the revision C floor)
  M1  reject  floor-to-ground gap of at least 1 cell at the gap box's level; warn under 3 cells
  M2  reject  the car lies inside its refinement boxes (near3, fwing4, rwing4), so every variant
              is meshed by the same rule
  M3  warn    the thinnest part (fence, 8 mm) spans at least 2 cells at the fine level

Stage 2, mesh (after snappyHexMesh and checkMesh, before the solver; cfd/run_case.py):
  S1  reject  snappyHexMesh finished without errors
  S2  reject  checkMesh finds no hard error (open cells, negative volumes or pyramids, bad
              topology, more than one region)
  S3  reject  highly skewed faces <= 100 and max non-orthogonality <= 80; warn on any skewed face
  S4  reject  every car patch (body, wheels) has faces
  S5  reject  memory estimate fits the limit. The estimate is read off the measured runs (D-109):
              a straight line between the highest measured peaks inside the measured range of cell
              counts, and the largest measured run scaled up in proportion above it
  S6  warn    ground prism layers cover >= 80 % of the ground faces near the car (lessons B4)

Not checkable before the solve, so it stays in the post-run checks (run_case.sanity):
y+ range (lessons B3), convergence, plausibility band, wheel contact speed.
"""

import math
import re

import numpy as np
from matplotlib.path import Path as MplPath

from . import dims as _dims_mod
from .dims import PARAMS, dim

TOL_MM = 0.5            # vertex-in-volume tolerance
GAP_BOX = "gap5"        # refinement box that holds the floor-to-ground gap (cfd/case.py)
FINE_THIN_MM = 8.0      # thinnest meshed part: floor fences (D-63)
MEM_LIMIT_MB = 6500.0   # the mesh study's limit on this 8 GB machine
# Measured peak memory of whole-car runs on the batch's machine with the batch's solver settings (D-109):
# cells, peak MB (the OpenFOAM processes' resident memory added up, cfd/run_case.py MemSampler), run.
# A new measured run is added as a row here and in D-109; the estimate follows from the rows alone.
MEM_MEASURED = (
    (1_319_421, 3537.0, "base car, h0 0.40 m, mesh study H0.6"),
    (2_144_794, 3579.0, "pilot car c215, h0 0.32 m"),
    (2_180_974, 3444.0, "pilot car c099, h0 0.32 m"),
    (2_194_641, 3638.0, "pilot car c179, h0 0.32 m"),
    (3_760_345, 4775.9, "base car, h0 0.25 m, mesh study H0.6"),
)
MAX_SKEW_FACES = 100
MAX_NON_ORTHO = 80.0
MIN_LAYER_COVER = 80.0  # percent


def _verts(solid):
    return np.asarray(solid.to_mesh().vert_properties)[:, :3]


def _inside(poly, pts):
    path = MplPath(np.asarray(poly, float))
    return path.contains_points(pts, radius=TOL_MM) | path.contains_points(pts, radius=-TOL_MM)


# A1-28.1, in (XR, Z); extruded along Y to Y=480 (28.2)
RV_RW_PROFILES = [(140, 670), (140, 825), (355, 825), (530, 910), (555, 910), (555, 670)]
# A1-21.1, in (Y, Z), extruded along X from XF=-1350 to -450 (21.2), trimmed below the 21.3 plane
RV_FW_UPPER = [(0, 135), (0, 280), (250, 315), (650, 315), (900, 200), (900, 475), (975, 475),
               (975, 100), (900, 100), (125, 135)]
RV_FW_PLANE = [(-825, 975, 100), (-475, 975, 125), (-475, 350, 160)]  # A1-21.3, (XF, Y, Z)
# A1-21.5, in (Y, Z), extruded along X to XF=-450 (21.6); the 21.7/21.8 trim is not applied
RV_FW_LOWER = [(0, 110), (0, 160), (445, 160), (165, 110)]
# A1-21.10, plan view (XF, Y), closed along Y=0
RV_FW_PLAN = [(-1350, 0), (-975, 975), (-475, 975), (-475, 900), (-550, 350), (-800, 0)]


def _above_plane(pts, plane):
    a, b, c = (np.array(p, float) for p in plane)
    n = np.cross(b - a, c - a)
    if n[2] < 0:
        n = -n
    return (pts - a) @ n >= -TOL_MM * np.linalg.norm(n)


def rw_profiles_ok(rw_profiles):
    v = _verts(rw_profiles)
    xr = v[:, 0] - dim("wheelbase")
    ok = _inside(RV_RW_PROFILES, np.column_stack([xr, v[:, 2]])) & (np.abs(v[:, 1]) <= 480 + TOL_MM)
    return bool(ok.all()), int((~ok).sum())


def _surface_points(solid, n=6):
    """The vertices plus a fixed barycentric lattice of points on every triangle (D-99): a
    vertex-only test misses a face that leaves the volume between its vertices."""
    m = solid.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].astype(float)
    t = np.asarray(m.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    pts = [v]
    for i in range(1, n):
        for j in range(1, n - i):
            u, w = i / n, j / n
            pts.append(a + u * (b - a) + w * (c - a))
    return np.vstack(pts)


def fw_profiles_ok(fw_profiles):
    v = _surface_points(fw_profiles)
    y = np.abs(v[:, 1])
    yz = np.column_stack([y, v[:, 2]])
    in_x = (v[:, 0] >= -1350 - TOL_MM) & (v[:, 0] <= -450 + TOL_MM)
    upper = _inside(RV_FW_UPPER, yz) & _above_plane(np.column_stack([v[:, 0], y, v[:, 2]]), RV_FW_PLANE)
    lower = _inside(RV_FW_LOWER, yz)
    plan = _inside(RV_FW_PLAN, np.column_stack([v[:, 0], y]))
    ok = in_x & (upper | lower) & plan & (y <= 900 + TOL_MM)
    return bool(ok.all()), int((~ok).sum())


def _in_rv_fw(pts):
    """Inside the RV-FW volume of A1-21.1-21.12 (the 21.7-21.8 trim not applied)."""
    x, y, z = pts[:, 0], np.abs(pts[:, 1]), pts[:, 2]
    yz = np.column_stack([y, z])
    in_x = (x >= -1350 - TOL_MM) & (x <= -450 + TOL_MM)
    upper = _inside(RV_FW_UPPER, yz) & _above_plane(np.column_stack([x, y, z]), RV_FW_PLANE)
    return in_x & (upper | _inside(RV_FW_LOWER, yz)) & _inside(RV_FW_PLAN, np.column_stack([x, y]))


def fw_endplate_ok(fw_full, fw_profiles):
    """R2b (D-100): the endplate and tip (the wing minus its profiles) lie in RV-FW-EP (above
    Z 200, outboard of Y 900, aft of the A1-21.14 plane) or RV-FW-TIP (Z 200 and below,
    outboard of Y 900, less the A1-21.15 trim: inboard of Y 910 above Z 170)."""
    v = _surface_points(fw_full - fw_profiles)
    v = v[np.abs(v[:, 1]) > 900 + TOL_MM]          # faces on Y = 900 are shared with the profiles
    x, y, z = v[:, 0], np.abs(v[:, 1]), v[:, 2]
    base = _in_rv_fw(v)
    ep = base & (z >= 200 - TOL_MM) & (x >= -975 + (z - 200) * 150 / 275 - TOL_MM)
    tip = base & (z <= 200 + TOL_MM) & ~((y < 910 - TOL_MM) & (z > 170 + TOL_MM))
    ok = ep | tip
    return bool(ok.all()), int((~ok).sum())


_DONOR_R3 = None


def donor_floor_r3():
    """R3 from revision D (D-104): the floor in the car is the donor floor, whose shape does not
    depend on the parameters, so A1-5.12 (with the rest of RV-FLOOR-BODY, A1-5) is tested on it once:
    the floor volume outside RV-FLOOR-BODY (Art. 3.5.1 a), in litres."""
    global _DONOR_R3
    if _DONOR_R3 is None:
        from . import donor_floor as _donor, rv_floor as _rv
        from .geometry import extrude_y

        floor, _ = _donor.donor_floor(dict(_donor.DONOR_T17, tail_cut=False))
        # the bib (Art. 3.5.4, its own volume) is not Floor Body: its block is set aside
        bib = extrude_y(dim("bib"), -dim("bib_halfwidth") - 1.0, dim("bib_halfwidth") + 1.0)
        _DONOR_R3 = (floor - _rv.rv_floor_body() - bib).volume() / 1e6
    return _DONOR_R3


def diffuser_ok(exit_height):
    from . import dims as _d
    if _d.at_least("D") and dim("d104"):
        out = donor_floor_r3()
        return bool(out < 1e-3), out   # 1 cm3: boolean slivers along the RV edges (measured < 0.1 cm3)
    from .geometry import roof_profile

    roof = roof_profile(exit_height)
    xr = np.linspace(-700, 450, 116)
    z = np.array([float(roof(x + dim("wheelbase"))) for x in xr])
    line = 75 + (310 - 75) * (xr + 700) / 1150
    return bool((z <= line + TOL_MM).all() and exit_height <= 310), float((z - line).max())


def _boxes():
    from cfd.case import BOXES

    return {n: (lv, np.array(a), np.array(b)) for n, lv, a, b in BOXES}


def _outside(lo, hi, a, b):
    """True if the bounding box lo..hi leaves the box a..b. The low-Y side is not compared: the
    half car is cut a little past the symmetry plane on purpose (half_car_trim_y) and the mesh
    domain itself starts at Y=0."""
    keep = np.array([True, False, True])
    return bool((lo[keep] < a[keep] - 1e-6).any() or (hi > b + 1e-6).any())


def stage1(params, h0, nominal_volume=None):
    """Return {"reject": [...], "warn": [...], "values": {...}} for one parameter set."""
    from .check import check_one
    from .geometry import check_params, front_wing, rear_wing

    rej, warn, val = [], [], {}
    try:
        check_params(params)
    except (KeyError, ValueError) as e:
        return {"reject": [f"P1 parameters: {e}"], "warn": [], "values": {}}
    try:
        h03 = check_one(params, nominal_volume)
    except Exception as e:  # noqa: BLE001 - any kernel failure is a reject, with its message
        return {"reject": [f"P2 build: {type(e).__name__}: {e}"], "warn": [], "values": {}}
    if not h03["pass"]:
        rej.append(f"P3 H0.3: {h03['fails']}")
    ok, n = rw_profiles_ok(rear_wing(params["rw_flap_angle"], profiles_only=True))
    val["R1_vertices_outside"] = n
    if not ok:
        rej.append(f"R1 RV-RW-PROFILES: {n} vertices outside")
    ok, n = fw_profiles_ok(front_wing(params["fw_flap_angle"], profiles_only=True))
    val["R2_vertices_outside"] = n
    if not ok:
        rej.append(f"R2 RV-FW-PROFILES: {n} surface points outside")
    ok, n = fw_endplate_ok(front_wing(params["fw_flap_angle"]), front_wing(params["fw_flap_angle"], profiles_only=True))
    val["R2b_points_outside"] = n
    if not ok:
        rej.append(f"R2b RV-FW-EP / RV-FW-TIP: {n} surface points outside")
    if dim("fw391"):
        from .art391 import fw_sections_ok

        ok, n = fw_sections_ok(params["fw_flap_angle"])
        val["R2c_art391_fails"] = n
        if not ok:
            rej.append(f"R2c Art. 3.9.1: {n}")
    ok, worst = diffuser_ok(params["diffuser_exit_height"])
    if _dims_mod.at_least("D") and dim("d104"):
        val["R3_floor_outside_RV_FLOOR_BODY_L"] = worst
        if not ok:
            rej.append(f"R3 A1-5: donor floor {worst:.6f} L outside RV-FLOOR-BODY")
    else:
        val["R3_roof_minus_line_mm"] = round(worst, 1)
        if not ok:
            rej.append(f"R3 A1-5.12: roof {worst:.1f} mm above the line")

    boxes = _boxes()
    lv = boxes[GAP_BOX][0]
    cell = h0 * 1000 / 2**lv
    gap = h03["body_ground_clearance_mm"]
    val["M1_gap_cells"] = round(gap / cell, 2)
    if gap < cell:
        rej.append(f"M1 floor gap {gap} mm is under one level-{lv} cell ({cell:.1f} mm)")
    elif gap < 3 * cell:
        warn.append(f"M1 floor gap {gap} mm is {gap / cell:.1f} level-{lv} cells")

    lo, hi = np.array(h03["body_bbox_m"]).reshape(2, 3)
    _, a, b = boxes["near3"]
    if _outside(lo, hi, a, b):
        rej.append(f"M2 car outside near3: bbox {lo.round(3).tolist()}..{hi.round(3).tolist()}")
    hf, hr = params["front_ride_height"], params["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    for name, solid in (("fwing4", front_wing(params["fw_flap_angle"], profiles_only=True)),
                        ("rwing4", rear_wing(params["rw_flap_angle"], profiles_only=True))):
        w = solid.rotate([0, -alpha, 0]).translate([0, 0, hf]).trim_by_plane([0, 1, 0], 0.0).scale([1e-3] * 3)
        wl, wh = np.array(w.bounding_box()).reshape(2, 3)
        _, a, b = boxes[name]
        if _outside(wl, wh, a, b):
            rej.append(f"M2 wing outside {name}: {wl.round(3).tolist()}..{wh.round(3).tolist()}")
    from cfd.case import FINE_LEVEL

    fine = h0 * 1000 / 2**FINE_LEVEL
    val["M3_thin_cells"] = round(FINE_THIN_MM / fine, 2)
    if FINE_THIN_MM < 2 * fine:
        warn.append(f"M3 {FINE_THIN_MM} mm fence spans {FINE_THIN_MM / fine:.1f} fine cells")
    val["H03"] = {k: h03[k] for k in ("body_ground_clearance_mm", "gap_body_wheel_front_mm",
                                      "gap_body_wheel_rear_mm") if k in h03}
    return {"reject": rej, "warn": warn, "values": val}


# ----------------------------------------------------------------------------- stage 2 ---
def _mem_envelope(points=MEM_MEASURED):
    """The highest measured peaks, by rising cell count (the upper hull of the measured points):
    no measured peak lies above the straight lines that join them."""
    best = {}
    for cells, mb, *_ in points:
        best[cells] = max(mb, best.get(cells, mb))
    hull = []
    for p in sorted(best.items()):
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) >= 0:   # hull[-1] on or under the line
                hull.pop()
            else:
                break
        hull.append(p)
    return hull


def mem_estimate(cells, points=MEM_MEASURED):
    """Peak memory (MB) expected for a mesh of this many cells, from the measured runs alone (D-109).
    Returns (MB, basis). Inside the measured range of cell counts: the straight line between the
    highest measured peaks, so the estimate is never under a measured run. Above the largest measured
    mesh: that run's peak scaled in proportion to the cell count (no run has measured it). Below the
    smallest: the smallest measured mesh's value. No margin is added: none has a source."""
    hull = _mem_envelope(points)
    (x0, y0), (xn, yn) = hull[0], hull[-1]
    if cells > xn:
        return yn * cells / xn, "above the largest measured mesh"
    if cells < x0:
        return y0, "below the smallest measured mesh"
    return float(np.interp(cells, [x for x, _ in hull], [y for _, y in hull])), "inside the measured range"


_HARD = ("open cells", "negative", "pyramid", "incorrectly oriented", "error", "wrong",
         "multiply connected", "not ok")


def stage2(case):
    """Mesh gate. case: the OpenFOAM case folder after the mesh phase."""
    rej, warn, val = [], [], {}
    snappy = (case / "log.snappyHexMesh")
    sn = snappy.read_text(errors="replace") if snappy.exists() else ""
    if "Finished meshing without any errors" not in sn:
        rej.append("S1 snappyHexMesh did not finish cleanly")
    cm_p = case / "log.checkMesh"
    cm = cm_p.read_text(errors="replace") if cm_p.exists() else ""
    m = re.search(r"^\s*cells:\s+(\d+)", cm, re.M)
    cells = int(m.group(1)) if m else 0
    val["cells"] = cells
    if not cells:
        rej.append("S2 checkMesh gave no cell count")
    for ln in cm.splitlines():
        s = ln.strip()
        if s.startswith("***"):
            low = s.lower()
            if "skew" in low or "non-orthogonal" in low:
                continue
            if any(h in low for h in _HARD):
                rej.append(f"S2 checkMesh: {s[3:80]}")
    m = re.search(r"Number of regions:\s+(\d+)", cm)
    if m and int(m.group(1)) != 1:
        rej.append(f"S2 {m.group(1)} mesh regions")
    m = re.search(r"(\d+) highly skew faces", cm)
    skew = int(m.group(1)) if m else 0
    val["skew_faces"] = skew
    m = re.search(r"non-orthogonality Max:\s+([\d.eE+-]+)", cm)
    nonortho = float(m.group(1)) if m else float("nan")
    val["max_non_ortho"] = nonortho
    if skew > MAX_SKEW_FACES:
        rej.append(f"S3 {skew} highly skewed faces")
    elif skew:
        warn.append(f"S3 {skew} highly skewed faces")
    if nonortho > MAX_NON_ORTHO:
        rej.append(f"S3 non-orthogonality {nonortho:.1f}")
    for patch in ("body", "wheel_front", "wheel_rear"):
        m = re.search(rf"^\s+{patch}\s+(\d+)\s+\d+", cm, re.M)
        n = int(m.group(1)) if m else 0
        val[f"faces_{patch}"] = n
        if n == 0:
            rej.append(f"S4 patch {patch} has no faces")
    est, basis = mem_estimate(cells)
    val["mem_estimate_MB"] = round(est)
    val["mem_estimate_basis"] = basis
    if est > MEM_LIMIT_MB:
        rej.append(f"S5 memory estimate {est:.0f} MB over {MEM_LIMIT_MB:.0f} MB")
    # final layer table: patch, faces, layers asked, layers made (mean), thickness [m], thickness [%]
    rows = re.findall(r"^\s*ground\s+\d+\s+\d+\s+([\d.]+)\s+([\d.eE+-]+)\s+([\d.]+)\s*$", sn, re.M)
    if rows:
        val["ground_layers_mean"] = float(rows[-1][0])
        val["ground_layer_thickness_m"] = float(rows[-1][1])
        val["ground_layer_thickness_pct"] = float(rows[-1][2])
    cover = _layer_cover(sn, val.get("ground_layers_mean"))
    if cover is not None:
        val["ground_layer_cover_pct"] = cover
        if cover < MIN_LAYER_COVER:
            warn.append(f"S6 ground layers cover {cover:.0f} % of faces")
    return {"reject": rej, "warn": warn, "values": val}


def _layer_cover(sn, mean_layers=None):
    """Percentage of ground faces that kept their layers: the last "Extruding N out of M faces"
    line of snappy's layer stage, or failing that, mean layers over the layers asked for."""
    hits = re.findall(r"Extruding\s+(\d+)\s+out of\s+(\d+)\s+faces", sn)
    if hits:
        n, m = (int(v) for v in hits[-1])
        return round(100.0 * n / m, 1) if m else None
    if mean_layers is not None:
        from cfd.case import GROUND_LAYERS

        return round(100.0 * mean_layers / GROUND_LAYERS, 1) if GROUND_LAYERS else None
    return None


# ------------------------------------------------------------------------ command line ---
def _one(item):
    cid, split, params, h0 = item
    r = stage1(params, h0)
    return cid, split, params, r


def main(argv=None):
    """python -m carscript.preflight [--h0 0.32] [--workers 2] [--out preflight-stage1.csv]
    Stage 1 over the nominal car, the 32 corners, design.csv and reserve.csv."""
    import argparse
    import csv
    from multiprocessing import Pool
    from pathlib import Path

    from . import dims as _dims
    from .check import corner_sets

    ap = argparse.ArgumentParser()
    ap.add_argument("--h0", type=float, default=0.32)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default="preflight-stage1.csv")
    a = ap.parse_args(argv)
    here = Path(__file__).resolve().parent.parent
    sets = [("nominal", "nominal", dict(_dims.NOMINAL))]
    sets += [(f"corner{i:02d}", "corner", p) for i, p in enumerate(corner_sets())]
    for fname, col in (("design.csv", "split"), ("reserve.csv", "pool")):
        for row in csv.DictReader(open(here / fname)):
            split = row[col] if fname == "design.csv" else f"reserve_{row[col]}"
            sets.append((row["case_id"], split, {n: float(row[n]) for n in PARAMS}))
    items = [(cid, split, p, a.h0) for cid, split, p in sets]
    cols = ["R1_vertices_outside", "R2_vertices_outside", "R2b_points_outside", "R2c_art391_fails",
            "R3_roof_minus_line_mm", "R3_floor_outside_RV_FLOOR_BODY_L", "M1_gap_cells", "M3_thin_cells"]
    order = {cid: i for i, (cid, _, _) in enumerate(sets)}
    with Pool(a.workers) as pool:
        rows = sorted(pool.imap_unordered(_one, items), key=lambda t: order[t[0]])
    n_rej = n_warn = 0
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "split", *PARAMS, "status", "reject", "warn", *cols])
        for cid, split, p, r in rows:
            n_rej += bool(r["reject"])
            n_warn += bool(r["warn"])
            w.writerow([cid, split, *(p[n] for n in PARAMS), "reject" if r["reject"] else "pass",
                        "; ".join(r["reject"]), "; ".join(r["warn"]), *(r["values"].get(c, "") for c in cols)])
    print(f"stage 1 on {len(rows)} cars (shape revision {_dims.SHAPE_REVISION}, fw391 {dim('fw391')}, "
          f"d104 {dim('d104')}, d104_track {dim('d104_track')}, h0 {a.h0}): "
          f"{len(rows) - n_rej} pass, {n_rej} rejected, {n_warn} with warnings")


if __name__ == "__main__":
    main()
