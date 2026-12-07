# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Step 2A: the donor floor. The Southampton diffuser body's underside, at the car's size and
inside the 2022 floor volume.

What is borrowed from the published test body (Senior 2002), each a stated design choice in
sources.md (D-70..D-79):
  - a flat roof close to the ground ahead of the diffuser (the body's flat underside);
  - a diffuser ramp at 17 degrees with its inlet rounded at R = d/2;
  - side plates that seal the underside (the body's diffuser side plates);
  - a sharp trailing edge at the exit (the body's square base).
What the rulebook fixes (RV-FLOOR-BODY, RS-FLOOR-MID, RS-FLOOR-PLAN; see rv_floor.py): the
keel strip on Z=0, the lowest legal roof (the §5.4 line), where the plates can stand, and the
top limit (§5.12) that ends the 17-degree ramp before the exit.
What is ours: the margins, the thicknesses, the keel's tail and the rule for R.

Not used: any car's drawings, CAD or mesh. No sliding skirts.

Units: mm, car frame (XF, Y, Z above the reference plane), as in geometry.py.
"""

import math

import numpy as np

from . import rv_floor as rv
from .dims import dim
from .geometry import box, extrude_y, extrude_z, rounded_bib_trim

DONOR = {
    "theta_deg": 17.0,          # D-70 (Senior §2.2, K-02)
    "fillet_over_d": 0.5,       # D-71 (Senior: R 0.0785 m with d 0.157 m)
    "roof_margin": 3.0,         # D-72: the roof sits 3 mm above the legal minimum line
    "top_margin": 3.0,          # D-72: the top sits 3 mm under the §5.12 limit
    "thickness": 15.0,          # D-08 (unchanged)
    "sheet": 8.0,               # D-73: the diffuser's last part, a sheet under the §5.12 limit
    "diff_in_x": 3150.0,        # D-74: XR=-450, where the §5.4 line starts to rise
    "keel_end_x": 3050.0,       # A1-3.1: RS-FLOOR-MID ends at XR=-550
    "plate_gap": 1.0,           # D-75: plate inner face 1 mm outboard of the §5.2 boundary
    "max_y": 790.0,             # D-09 (unchanged): the floor's outer edge
    "tail_deg": None,           # D-76 as built in fa_d00: None = the keel ends in a square step
}

# D-79 (step 2A follow-up, 2026-12-06): the keel tail as a ramp no steeper than the diffuser
DONOR_T17 = dict(DONOR, tail_deg=17.0)

# Step 2C (2026-12-07): floor fences (Art. 3.5.2, RV-FLOOR-FENCE) on the baseline floor, one
# change per run. Each fence: plan curve from (x0, y0) to (x1, y1), its angle to X rising
# linearly to a1 at x1 (a0 solved so the curve ends at y1); 8 mm plate (D-63), from 1 mm above
# the §5.8 plane up to 10 mm inside the tunnel roof's line (D-63). D-80 onward in sources.md.
FENCE_T = 8.0
VARIANTS = {
    # D-80: one fence per side, leading edge at Y=450 on RV-FLOOR-FENCE's front arc (§7.1f), curving
    # outboard to the plate's front end (XF=960, the §5.2 boundary + 1 mm), so air outboard of
    # Y=450 at the mouth is turned outboard of the plate
    "t17_e01": dict(DONOR_T17, fences=[{"x0": 700.0, "y0": 450.0, "x1": 975.0, "y1": 690.0, "a1": 48.0}]),
    # D-83: vortex fence (candidate 2): low angle to the flow (10 -> 20 deg), inboard of the dead
    # air (Y=400 at XF=700), trailing edge at the mouth (XF=1000, Y=485), so its lower edge sheds
    # a streamwise vortex that runs into the tunnel. e02: alone (if fence 1 is dropped);
    # e02k: added to fence 1 (if fence 1 is kept). Only one of the two will run.
    "t17_e02": dict(DONOR_T17, fences=[{"x0": 700.0, "y0": 400.0, "x1": 1000.0, "y1": 485.0, "a1": 20.0}]),
    "t17_e02k": dict(DONOR_T17, fences=[{"x0": 700.0, "y0": 450.0, "x1": 975.0, "y1": 690.0, "a1": 48.0},
                                        {"x0": 700.0, "y0": 400.0, "x1": 1000.0, "y1": 485.0, "a1": 20.0}]),
    # D-82: gap under the side plate along the diffuser (XF 3150 to the exit), lower edge at Z=20;
    # floor-alone test first (Vishnu, 2026-12-07)
    "t17_g01": dict(DONOR_T17, side_gap={"x0": 3150.0, "x1": 4100.0, "z": 20.0}),
}


def fence_curve(fs, n=80):
    """Plan curve of one fence: xs, ys, angles (deg). a0 is found so that y(x1) = y1."""
    x0, y0, x1, y1, a1 = fs["x0"], fs["y0"], fs["x1"], fs["y1"], fs["a1"]
    xs = np.linspace(x0, x1, n)

    def ys_for(a0):
        ang = np.radians(np.interp(xs, [x0, x1], [a0, a1]))
        return y0 + np.concatenate([[0.0], np.cumsum(np.tan(0.5 * (ang[1:] + ang[:-1])) * np.diff(xs))]), ang

    lo, hi = -10.0, 60.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if ys_for(mid)[0][-1] < y1:
            lo = mid
        else:
            hi = mid
    ys, ang = ys_for(0.5 * (lo + hi))
    return xs, ys, np.degrees(ang)


def donor_fences(p):
    """The fences of variant p (both sides), trimmed to RV-FLOOR-FENCE, and their numbers."""
    roof, _ = _roof_parts(p)
    n58, d58 = rv.plane_5_8()
    right, info = None, []
    for fs in p.get("fences", []):
        xs, ys, ang = fence_curve(fs)
        t = FENCE_T
        nx, ny = -np.sin(np.radians(ang)), np.cos(np.radians(ang))
        outline = ([(x + 0.5 * t * a, y + 0.5 * t * b) for x, y, a, b in zip(xs, ys, nx, ny)]
                   + [(x - 0.5 * t * a, y - 0.5 * t * b) for x, y, a, b in zip(xs[::-1], ys[::-1], nx[::-1], ny[::-1])])
        plate = extrude_z(outline, -50.0, 500.0)
        xr = np.linspace(xs[0] - 50, xs[-1] + 50, 80)
        under = extrude_y([(xr[0], -60.0)] + [(x, roof(x) + 10.0) for x in xr] + [(xr[-1], -60.0)], -1100, 1100)
        f = (plate ^ under).trim_by_plane(list(n58), d58 + 1.0)
        right = f if right is None else right + f
        info.append({**fs, "a0_deg": float(ang[0]), "max_angle_to_X_deg": float(ang.max()),
                     "y_end": float(ys[-1])})
    if right is None:
        return None, {}
    both = right + right.mirror([0, 1, 0])
    legal = rv.rv_floor_fence()
    kept = both ^ legal
    return kept, {"fences": info, "fence_volume_litres": kept.volume() / 1e6,
                  "fence_removed_by_RV_FLOOR_FENCE_litres": (both - legal).volume() / 1e6}


def tail_line(x, p=DONOR):
    """D-79: underside of the keel tail (mm above the reference plane) behind XR=-550. It leaves
    Z=0 at the end of RS-FLOOR-MID with the diffuser's own inlet radius (the arc starts there,
    since the keel must stay on Z=0 up to that point), then rises at tail_deg."""
    th = math.radians(p["tail_deg"])
    R = p["fillet_over_d"] * rv.inner_boundary_5_2(p["diff_in_x"])
    x0 = p["keel_end_x"]
    xa = x0 + R * math.sin(th)                       # end of the arc
    if x <= x0:
        return 0.0
    if x <= xa:
        return R - math.sqrt(max(R * R - (x - x0) ** 2, 0.0))
    return R * (1 - math.cos(th)) + (x - xa) * math.tan(th)


def _roof_parts(p=DONOR):
    """Roof height function R(x) (mm above the reference plane) and the numbers behind it."""
    m = p["roof_margin"]
    th = math.radians(p["theta_deg"])
    x_in = p["diff_in_x"]
    z_flat = rv.z_on(rv.line_5_4(), x_in) + m                      # 53
    cap = rv.line_5_12()
    # diffuser channel half-width at the inlet: the §5.2 boundary (the keel ends ahead of it)
    d = rv.inner_boundary_5_2(x_in)
    R = p["fillet_over_d"] * d
    tl = R * math.tan(th / 2)                                       # tangent length
    lim = lambda x: rv.z_on(cap, x) - p["sheet"] - p["top_margin"]  # noqa: E731
    ramp = lambda x: z_flat + (x - x_in) * math.tan(th)            # noqa: E731
    xs = np.linspace(x_in, rv.XR(450.0), 4000)
    x_cap = float(xs[np.argmax([ramp(x) >= lim(x) for x in xs])])
    xa = x_in - tl
    cz = z_flat + R                                                 # fillet centre (xa, cz)

    def roof(x):
        if x <= 2000.0:
            return rv.z_on(rv.line_5_4(), max(x, 550.0)) + m
        if x <= xa:
            return z_flat
        if x <= x_in + tl * math.cos(th):
            return cz - math.sqrt(max(R * R - (x - xa) ** 2, 0.0))
        if x <= x_cap:
            return ramp(x)
        return lim(min(x, rv.XR(450.0)))

    info = {"z_flat": z_flat, "fillet_R": R, "d_inlet_halfwidth": d, "x_cap": x_cap, "z_cap": roof(x_cap),
            "z_exit": roof(rv.XR(450.0)), "ramp17_length": x_cap - x_in,
            "mean_angle_deg": math.degrees(math.atan2(roof(rv.XR(450.0)) - z_flat, rv.XR(450.0) - x_in))}
    return roof, info


def roof_mm(x):
    return _roof_parts()[0](x)


def _top(roof, p=DONOR):
    cap = rv.line_5_12()
    return lambda x: min(roof(x) + p["thickness"], rv.z_on(cap, x) - p["top_margin"])  # noqa: E731


def _keel(x):
    """D-78: the keel is RS-FLOOR-MID itself (A1-3.1, arcs included), 50 mm wide ahead of XF575."""
    return rv.keel_halfwidth(min(x, 3049.0))


def _cavity(p, roof):
    """The air under the donor floor's roof: the two tunnels (keel to plate), the centre behind the
    keel and the keel tail's ramp. Returns (cavity, yout) with yout(x) the plate's inner face."""
    x_end = rv.XR(450.0)
    # tunnels: between the keel and the plate, under the roof
    xc = np.linspace(540.0, x_end + 100.0, 700)
    under_roof = extrude_y([(540.0, -50.0)] + [(x, roof(x)) for x in xc] + [(xc[-1], -50.0)], -1100, 1100)
    k_end = p["keel_end_x"]

    def yout(x):
        return rv.inner_boundary_5_2(x) + p["plate_gap"] if x >= 960.0 else 1000.0

    xt = np.linspace(540.0, k_end, 300)
    right = [(x, _keel(x)) for x in xt] + [(x, yout(x)) for x in xt[::-1]]
    xd = np.linspace(k_end, x_end + 100.0, 200)
    centre_right = [(x, -1.0) for x in xd] + [(x, yout(min(x, x_end))) for x in xd[::-1]]
    tunnels = extrude_z(right, -60.0, 600.0) + extrude_z(centre_right, -60.0, 600.0)
    tunnels = tunnels + tunnels.mirror([0, 1, 0])
    cav = tunnels ^ under_roof
    # keel tail (D-76): the keel ends at XR=-550 (RS-FLOOR-MID); its underside rises in a
    # straight line from Z=0 there to the roof at the diffuser inlet
    kw = _keel(k_end) + 1.0
    zin = roof(p["diff_in_x"])
    tail = [(k_end, -50.0), (k_end, 0.0), (p["diff_in_x"], zin)] + \
           [(x, roof(x)) for x in np.linspace(p["diff_in_x"], x_end + 100.0, 200)[1:]] + [(x_end + 100.0, -50.0)]
    if p.get("tail_cut", True):
        # redundant: the centre cavity already holds this air (D-76's history). Its roof faces
        # coincide with the main roof's and leave pinched vertices at the roof's corners, which
        # snappy meshes but the whole car's STL check rejects; revision D builds without it
        cav = cav + (extrude_y(tail, -kw, kw) ^ box(k_end - 1.0, x_end + 100.0, -kw, kw, -60.0, 600.0))
    return cav, yout


def donor_cavity(p=DONOR):
    """Revision D (whole car): the donor floor's tunnel air, cut from the rest of the car's body as
    tunnel_cavity is in revision C (the keel tail's solid is part of the floor)."""
    roof, _ = _roof_parts(p)
    return _cavity(p, roof)[0]


def donor_floor(p=DONOR):
    """The donor floor, legal by construction: (shape ∩ RV-FLOOR-BODY) + the bib.

    Returns (floor, pieces) where pieces maps a name to the volume (m³) the rulebook trim
    removed from the shape before the intersection."""
    roof, info = _roof_parts(p)
    x_end = rv.XR(450.0)
    # slab: planform, from Z=0 up to the top line
    # D-77: the planform is RS-FLOOR-PLAN's §2.1 outline itself, held to |Y| <= 790 (D-09)
    plan = rv.sym_extrude_z(rv.rs_floor_plan_half(), 0.0, 450.0) ^ box(0, 5000, -p["max_y"], p["max_y"], -1, 451)
    xs = np.linspace(540.0, x_end, 500)
    top_f = _top(roof, p)
    top = [(x, top_f(x)) for x in xs]
    slab = plan ^ extrude_y([(540.0, 0.0)] + top + [(x_end, 0.0)], -900, 900)
    cav, yout = _cavity(p, roof)
    k_end = p["keel_end_x"]
    shape = slab - cav
    if p.get("side_gap"):
        # D-82: a gap under the side plate: the plate's lower edge is raised to Z=z from XF x0 to
        # x1, outboard of the tunnel's outer wall (yout), so the leeward edge vortex can form
        sg = p["side_gap"]
        xg = np.linspace(sg["x0"], sg["x1"], 200)
        # inner edge 5 mm into the tunnel (air there), so no coincident faces
        gap = [(x, yout(x) - 5.0) for x in xg] + [(sg["x1"], 1100.0), (sg["x0"], 1100.0)]
        gap = extrude_z(gap, -60.0, sg["z"])
        gap = gap + gap.mirror([0, 1, 0])
        before = shape.volume()
        shape = shape - gap
        info["side_gap_removed_litres"] = (before - shape.volume()) / 1e6
    if p.get("tail_deg"):
        # D-79: solid between the tail's underside and the roof, as wide as the keel's end
        kt = _keel(k_end)
        xs_t = np.linspace(k_end, x_end, 400)
        bottom = [(x, min(tail_line(x, p), roof(x))) for x in xs_t]
        top = [(x, roof(x) + 2.0) for x in xs_t[::-1]]
        tail_solid = extrude_y(bottom + top, -kt, kt)
        info["tail_meets_roof_x"] = next((float(x) for x in xs_t if tail_line(x, p) >= roof(x)), None)
        info["tail_gap_to_roof_at_exit_mm"] = float(roof(x_end) - tail_line(x_end, p))
        shape = shape + tail_solid
    legal_box = rv.rv_floor_body()
    floor = shape ^ legal_box
    cut = shape - legal_box
    removed = cut.volume() / 1e9
    regions = {"front, x<1000": (0, 1000), "inlet, 1000-2000": (1000, 2000), "throat, 2000-3150": (2000, 3150),
               "diffuser, 3150-4050": (3150, 4100)}
    by_region = {}
    for name, (a, b) in regions.items():
        for side, boxes in {"|Y| < 460": [(-460, 460)], "|Y| > 460": [(460, 1000), (-1000, -460)]}.items():
            v = sum((cut ^ box(a, b, y0, y1, -100, 600)).volume() for y0, y1 in boxes) / 1e9
            if v > 1e-6:
                by_region[f"{name}, {side}"] = round(v * 1e3, 2)   # litres
    bib = extrude_y(dim("bib"), -dim("bib_halfwidth"), dim("bib_halfwidth")) ^ rounded_bib_trim()
    info.update({"shape_volume_m3": shape.volume() / 1e9, "removed_by_rules_m3": removed,
                 "removed_by_rules_litres_by_region": by_region,
                 "floor_volume_m3": floor.volume() / 1e9})
    fences, finfo = donor_fences(p)
    if fences is not None:
        info.update(finfo)
        return floor + bib + fences, info
    return floor + bib, info


def legality(floor_only=None):
    """Numerical checks of Art. 3.5.1 (a)-(d) on the donor floor without the bib.

    (a) inside RV-FLOOR-BODY: holds by construction; the volume outside is measured anyway.
    (b) RS-FLOOR-PLAN (§2.1 less 10 mm at the edges, §2.2-2.4) covered from below: the floor's
        plan projection must contain it.
    (c) RS-FLOOR-REAR (triangle on Y=350) covered from the side: the floor's side projection
        must contain it.
    (d) RS-FLOOR-MID: floor material lies on Z=0 over all of it."""
    from manifold3d import CrossSection, JoinType
    from .geometry import _cs
    if floor_only is None:
        floor_only, _ = donor_floor()
        # bodywork inside RV-FLOOR-BODY may be declared Floor Body; that includes the part of the
        # bib's block that overlaps the floor. The rest of the bib is the Bib (Art. 3.5.4).
        floor_only = floor_only ^ rv.rv_floor_body()
    out = {}
    out["a_volume_outside_RV_litres"] = (floor_only - rv.rv_floor_body()).volume() / 1e6
    plan = floor_only.project()
    rs = rv.sym_extrude_z(rv.rs_floor_plan_half(), 0, 1).project()
    rs = rs.offset(-10.0, JoinType.Miter)          # §2.2: 10 mm off the edges (approx.)
    # §2.3-2.4: outboard of the R2120 arc on Z=0 from (475,505) to (1550,800) is discarded
    arc = rv.arc_radius((475.0, 505.0), (1550.0, 800.0), 2120.0, lambda c: c[0] < 1000)
    keep = _cs([(300.0, -1.0), (300.0, 505.0)] + arc + [(1550.0, 1000.0), (5000.0, 1000.0), (5000.0, -1.0)])
    keep = keep + keep.mirror([0, 1])
    rs = rs ^ keep
    out["b_RS_FLOOR_PLAN_area_m2"] = rs.area() / 1e6
    out["b_uncovered_from_below_mm2"] = (rs - plan).area()
    side = floor_only.rotate([90, 0, 0]).project()              # (x, -z)
    tri = _cs([(rv.XR(-290.0), -65.0), (rv.XR(440.0), -65.0), (rv.XR(440.0), -180.0)])
    out["c_RS_FLOOR_REAR_uncovered_from_side_mm2"] = (tri - side).area()
    mid = _cs(rv.rs_floor_mid_half())
    mid = mid + mid.mirror([0, 1])
    on_ref = floor_only.slice(0.5)                               # material just above Z=0
    out["d_RS_FLOOR_MID_area_m2"] = mid.area() / 1e6
    out["d_RS_FLOOR_MID_not_on_Z0_mm2"] = (mid - on_ref).area()
    out["width_max_y_mm"] = floor_only.bounding_box()[4]
    return out
