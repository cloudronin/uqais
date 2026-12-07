# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""RV-FLOOR-BODY (2022 Technical Regulations, Appendix 1 §5) built from the text, step by step.

Car frame, millimetres: X rearward from the front axle (XF), XR = XF - wheelbase, Y to the
right, Z up from the reference plane. Arcs are sampled finely (ARC_N points), so the
volume matches the text to well under 1 mm.

Only the regulation text is used (sources.md, "The pinned regulation"). Used by the step 2A
donor floor to keep the test piece legal by construction, and to report what the rules
removed from it.
"""

import numpy as np

from .dims import dim
from .geometry import box, extrude_y, extrude_z

ARC_N = 120
YMAX = 1100.0


def XR(x):
    return x + dim("wheelbase")


def _arc_pts(c, p0, p1, n=ARC_N):
    a0 = np.arctan2(p0[1] - c[1], p0[0] - c[0])
    a1 = np.arctan2(p1[1] - c[1], p1[0] - c[0])
    d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi      # minor arc
    r = np.hypot(p0[0] - c[0], p0[1] - c[1])
    t = a0 + d * np.linspace(0, 1, n)
    return [(c[0] + r * np.cos(u), c[1] + r * np.sin(u)) for u in t]


def arc_tangent_x(pt, other, n=ARC_N):
    """Minor arc tangent to X at pt, through other; returned from pt to other."""
    dx, dy = other[0] - pt[0], other[1] - pt[1]
    rho = (dx * dx + dy * dy) / (2 * abs(dy))
    c = (pt[0], pt[1] + np.sign(dy) * rho)
    return _arc_pts(c, pt, other, n)


def arc_radius(p0, p1, r, pick, n=ARC_N):
    """Minor arc of radius r from p0 to p1; pick(centre) chooses between the two centres."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    m = 0.5 * (p0 + p1)
    v = p1 - p0
    L = np.linalg.norm(v)
    h = np.sqrt(r * r - 0.25 * L * L)
    nrm = np.array([-v[1], v[0]]) / L
    cs = [m + h * nrm, m - h * nrm]
    c = [c for c in cs if pick(c)]
    assert len(c) == 1, "arc centre choice is ambiguous"
    return _arc_pts(c[0], p0, p1, n)


# ----------------------------------------------------------------- outlines (Y >= 0) ---
# Each outline is the right half (Y >= 0) as a closed polygon whose centre-line edge sits at
# Y = -1, so the two mirrored halves overlap by 2 mm and unite cleanly.
def _half(pts):
    return [(x, -1.0 if y == 0.0 else y) for x, y in pts]


def sym_extrude_z(half, z0, z1):
    e = extrude_z(half, z0, z1)
    return e + e.mirror([0, 1, 0])


def rs_floor_plan_half():
    """§2.1 (on Z=450), right half."""
    xa = XR(450.0)
    e = arc_tangent_x((xa, 375.0), (XR(-350.0), 495.0))                       # §2.1e
    h = arc_tangent_x((2000.0, 800.0), (XR(-350.0), 650.0))[::-1]             # §2.1h
    f = arc_radius((1290.0, 800.0), (960.0, 685.0), 2000.0, lambda c: c[0] < 960)   # §2.1f
    g = arc_radius((960.0, 685.0), (650.0, 0.0), 2000.0, lambda c: c[0] > 960)      # §2.1g
    pts = [(650.0, 0.0), (xa, 0.0)] + e + h + [(1290.0, 800.0)] + f[1:] + g[1:-1]
    return _half(pts)


def inner_half_5_2():
    """§5.2: the region inside which the floor must stay above the §5.4 line, right half."""
    xa = XR(450.0)
    c = arc_tangent_x((xa, 365.0), (XR(-350.0), 430.0))                       # §5.2c
    d = arc_tangent_x((2000.0, 590.0), (XR(-350.0), 430.0))[::-1]             # §5.2d
    e = arc_tangent_x((2000.0, 590.0), (960.0, 685.0))                        # §5.2e
    f = arc_radius((960.0, 685.0), (650.0, 0.0), 2000.0, lambda c: c[0] > 960)      # §5.2f
    pts = [(650.0, 0.0), (xa, 0.0)] + c + d[1:] + e[1:] + f[1:-1]
    return _half(pts)


def inner_boundary_5_2(x):
    """Y of the §5.2 boundary at XF x (for 960 <= x <= XR450)."""
    sel = sorted((px, py) for px, py in inner_half_5_2() if py > 0 and px >= 959.0)
    xs, ys = zip(*sel)
    return float(np.interp(x, xs, ys))


def central_half_5_10():
    xa = XR(450.0)
    d = arc_tangent_x((2100.0, 375.0), (325.0, 25.0))                         # §5.10d
    e = arc_tangent_x((xa, 100.0), (XR(-350.0), 180.0))                       # §5.10e
    f = arc_tangent_x((2100.0, 375.0), (XR(-350.0), 180.0))[::-1]             # §5.10f
    pts = [(325.0, 0.0), (xa, 0.0)] + e + f[1:] + d[1:]
    return _half(pts)


def rs_floor_mid_half():
    """§3.1: RS-FLOOR-MID (on Z=0), right half; the floor must lie on Z=0 over it."""
    rear = arc_tangent_x((XR(-1380.0), 270.0), (XR(-550.0), 150.0))           # §3.1e, XR-1380 -> XR-550
    front = arc_radius((575.0, 50.0), (1800.0, 270.0), 6000.0, lambda c: c[0] > 1800)   # §3.1d
    pts = [(575.0, 0.0), (XR(-550.0), 0.0)] + rear[::-1] + front[::-1][1:]
    return _half(pts)


def keel_halfwidth(x):
    """Half-width of RS-FLOOR-MID at XF x (50 mm ahead of XF575, 0 behind XR-550)."""
    sel = sorted((px, py) for px, py in rs_floor_mid_half() if py > 0)
    xs, ys = zip(*sel)
    if x < 575.0:
        return 50.0
    if x > XR(-550.0):
        return 0.0
    return float(np.interp(x, xs, ys))


def edge_outline_5_14():
    e = arc_tangent_x((2000.0, 700.0), (XR(-350.0), 495.0))                   # §5.14e
    return [(1000.0, 700.0)] + e + [(XR(-350.0), 800.0), (1000.0, 800.0)]


# ------------------------------------------------------------------- side lines (XZ) ---
def line_5_4():
    """§5.4: tunnel line on Y=0 (from XF550 to XR450)."""
    c = arc_tangent_x((2000.0, 50.0), (550.0, 175.0))[::-1]            # XF550 -> XF2000
    return c + [(XR(-450.0), 50.0), (XR(450.0), 200.0)]


def line_5_12():
    """§5.12: upper limit on Y=0 (from XF325 to XR450)."""
    c = arc_radius((325.0, 425.0), (2100.0, 110.0), 8000.0, lambda c: c[1] > 0)
    return c + [(XR(-700.0), 75.0), (XR(450.0), 310.0)]


def line_5_16():
    """§5.16: floor-edge region lower limit (from XF970 to XR-350)."""
    c = arc_radius((970.0, 325.0), (2000.0, 65.0), 3000.0, lambda c: c[1] > 0)
    return c + [(XR(-700.0), 35.0), (XR(-350.0), 35.0)]


def z_on(line, x):
    xs, zs = zip(*line)
    return float(np.interp(x, xs, zs))


def _below(line, x0, x1, zbot=-200.0):
    """Solid below a side line (extended flat beyond its ends), all Y."""
    xs = np.linspace(x0, x1, 400)
    prof = [(x0, zbot)] + [(x, z_on(line, x)) for x in xs] + [(x1, zbot)]
    return extrude_y(prof, -YMAX, YMAX)


def _above(line, x0, x1, ztop=2000.0):
    xs = np.linspace(x0, x1, 400)
    prof = [(x0, ztop)] + [(x, z_on(line, x)) for x in xs] + [(x1, ztop)]
    return extrude_y(prof, -YMAX, YMAX)


def _keep_above_plane(solid, p1, p2, p3, keep_point):
    p1, p2, p3 = (np.asarray(p, float) for p in (p1, p2, p3))
    n = np.cross(p2 - p1, p3 - p1)
    if n @ (np.asarray(keep_point, float) - p1) < 0:
        n = -n
    n = n / np.linalg.norm(n)
    return solid.trim_by_plane(list(n), float(n @ p1))


def rv_floor_body():
    """The fully defined volume of §5.20, as a closed solid (mm, car frame)."""
    x0, x1 = 200.0, XR(450.0) + 1.0
    v51 = sym_extrude_z(rs_floor_plan_half(), 0.0, 450.0)                      # §5.1
    v53 = sym_extrude_z(inner_half_5_2(), 0.0, 450.0)                          # §5.2-5.3
    v56 = v53 ^ _below(line_5_4(), 540.0, x1)                                  # §5.4-5.6
    v = v51 - v56                                                              # §5.7
    v = _keep_above_plane(v, (635, 630, 42), (550, 0, 25), (2200, 800, 0), (2000, 0, 400))   # §5.8-5.9
    v = v + sym_extrude_z(central_half_5_10(), 0.0, 450.0)                    # §5.10-5.11
    v = v ^ _below(line_5_12(), 300.0, x1)                                     # §5.12-5.13
    edge = extrude_z(edge_outline_5_14(), 0.0, 450.0)                          # §5.14-5.15
    edge = edge + edge.mirror([0, 1, 0])
    v517 = edge ^ _above(line_5_16(), 960.0, XR(-350.0) + 1.0)                # §5.16-5.17
    v = v - v517                                                               # §5.18
    v = _keep_above_plane(v, (425, 0, 50), (325, 0, 450), (325, 25, 450), (2000, 0, 0))     # §5.19-5.20
    return v


def plane_5_8():
    """§5.8: the plane through [XF=635, 630, 42], [XF=550, 0, 25], [XF=2200, 800, 0], as
    (unit normal pointing up, offset): points above it have n @ p > offset."""
    p1, p2, p3 = (np.array(p, float) for p in ((635.0, 630, 42), (550.0, 0, 25), (2200.0, 800, 0)))
    n = np.cross(p2 - p1, p3 - p1)
    n = n if n[2] > 0 else -n
    n = n / np.linalg.norm(n)
    return n, float(n @ p1)


def rv_floor_fence_half():
    """App. 1 §7.1: the outline of RV-FLOOR-FENCE on Z=0, right half (Y >= 0)."""
    f = arc_radius((550.0, 50.0), (730.0, 520.0), 2000.0, lambda c: c[0] > 730)       # §7.1f
    i = arc_radius((475.0, 505.0), (730.0, 520.0), 2120.0, lambda c: c[0] < 600)      # §7.1i
    h = arc_radius((960.0, 685.0), (475.0, 625.0), 2000.0, lambda c: c[0] < 700)      # §7.1h
    g = arc_radius((1290.0, 800.0), (960.0, 685.0), 2000.0, lambda c: c[0] < 960)     # §7.1g
    pts = ([(1290.0, 800.0), (1700.0, 800.0), (1700.0, 0.0), (550.0, 0.0)] + f + i[::-1][1:]
           + [(475.0, 625.0)] + h[::-1][1:] + g[::-1][1:-1])
    return _half(pts)


def rv_floor_fence():
    """App. 1 §7.1-7.6: RV-FLOOR-FENCE (mm, car frame), both sides."""
    v = sym_extrude_z(rv_floor_fence_half(), 0.0, 450.0)                       # §7.1-7.2
    v = v ^ _below(line_5_12(), 300.0, 1800.0)                                 # §7.3
    # §7.4-7.5: on Y=800 the line [XF=475, Z=385]-[XF=650, Z=0], extruded along Y to Y=400;
    # material forward of it is discarded (so only between Y=400 and Y=800, each side)
    fwd = [(300.0, -10.0), (650.0 + 175.0 / 385.0 * 10.0, -10.0), (475.0 - 175.0 / 385.0 * 100.0, 485.0), (300.0, 485.0)]
    cut = extrude_y(fwd, 400.0, 800.0)
    v = v - cut - cut.mirror([0, 1, 0])
    n, d = plane_5_8()                                                          # §7.6
    return v.trim_by_plane(list(n), d)
