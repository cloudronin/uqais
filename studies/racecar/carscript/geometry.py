# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Build the scripted 2022-rules car as closed (watertight) solids.

All shape numbers come from dims.py, where each one cites a regulation article or a design
choice. Construction follows the regulation's own method where it can: extrude a 2-D outline
along an axis and trim with other extrusions (Appendix 1, §1.3).

Output frame (the CFD frame): metres, x rearward along the flow, y to the right, z up from the
ground. The front-axle plane is x=0. Air moves in +x; the ground moves with it.
"""

import math

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.interpolate import PchipInterpolator

from . import dims as _dims
from .dims import NOMINAL, PARAMS, dim

SEG = 64  # points around a loft section and around a wheel (design choice D-18)
# Parts left out of build_car, for isolation runs only (D-91: the body without the front wing).
# Empty for every car the band grades.
OMIT = frozenset()


# --------------------------------------------------------------------------- helpers ---
def _ccw(pts):
    pts = np.asarray(pts, float)
    x, y = pts[:, 0], pts[:, 1]
    area = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
    return pts if area > 0 else pts[::-1]


def _cs(pts):
    return CrossSection([_ccw(pts)])


def extrude_z(pts_xy, z0, z1):
    """2-D outline in (x, y) extruded along Z."""
    return Manifold.extrude(_cs(pts_xy), z1 - z0).translate([0, 0, z0])


def extrude_y(pts_xz, y0, y1):
    """2-D outline in (x, z) extruded along Y from y0 to y1."""
    # rotate([90,0,0]) maps (u, v, w) -> (u, -w, v): the outline lands in x-z, depth along -y.
    return Manifold.extrude(_cs(pts_xz), y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])


def loft(stations):
    """Closed solid through rings. stations: list of (x, ring[N,2] in (y, z)), same N."""
    n = len(stations[0][1])
    verts, tris = [], []
    for x, ring in stations:
        for y, z in ring:
            verts.append((x, y, z))
    m = len(stations)
    for i in range(m - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = (i + 1) * n + j, (i + 1) * n + (j + 1) % n
            tris += [(a, b, d), (a, d, c)]
    for k, (x, ring) in ((0, stations[0]), (m - 1, stations[-1])):
        ci = len(verts)
        verts.append((x, *np.mean(ring, axis=0)))
        for j in range(n):
            a, b = k * n + j, k * n + (j + 1) % n
            tris.append((ci, b, a) if k == 0 else (ci, a, b))
    v = np.array(verts, np.float32)
    t = np.array(tris, np.uint32)
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    if np.einsum("ij,ij->i", p0, np.cross(p1, p2)).sum() < 0:
        t = t[:, ::-1].copy()
    solid = Manifold(Mesh(vert_properties=v, tri_verts=t))
    if solid.status().name != "NoError":
        raise ValueError(f"loft is not a valid solid: {solid.status()}")
    return solid


def superellipse(yc, zc, a, b, expo, n=SEG):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.column_stack([yc + a * np.sign(c) * np.abs(c) ** (2 / expo),
                            zc + b * np.sign(s) * np.abs(s) ** (2 / expo)])


def naca4(m, p, t, chord, n=60):
    """Closed NACA 4-digit outline (x rearward, z up), closed trailing edge."""
    beta = np.linspace(0, np.pi, n)
    x = 0.5 * (1 - np.cos(beta))
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    yc = np.where(x < p, m / p**2 * (2 * p * x - x**2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x**2))
    dyc = np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x))
    th = np.arctan(dyc)
    xu, zu = x - yt * np.sin(th), yc + yt * np.cos(th)
    xl, zl = x + yt * np.sin(th), yc - yt * np.cos(th)
    pts = np.concatenate([np.column_stack([xu, zu])[::-1], np.column_stack([xl, zl])[1:-1]])
    return pts * chord


def inverted_element(naca, chord, le_x, le_z, angle_deg):
    """An inverted (downforce) wing section: camber down, trailing edge raised by angle."""
    pts = naca4(*naca, chord)
    pts[:, 1] *= -1
    a = math.radians(angle_deg)
    rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    pts = pts @ rot.T
    return pts + [le_x, le_z]


def te_of(chord, le_x, le_z, angle_deg):
    a = math.radians(angle_deg)
    return le_x + chord * math.cos(a), le_z + chord * math.sin(a)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def _interp(table, x):
    xs, ys = zip(*table)
    return np.interp(x, xs, ys)


# ---------------------------------------------------------------------- components ---
def body_loft():
    st = dim("body_stations_b") if _dims.at_least("B") else dim("body_stations")
    xs = np.array([s[0] for s in st], float)
    cols = [PchipInterpolator(xs, [s[k] for s in st]) for k in (1, 2, 3)]
    rings = []
    for x in np.unique(np.concatenate([np.linspace(xs[0], xs[-1], 90), xs])):
        w, zb, zt = (float(c(x)) for c in cols)
        rings.append((x, superellipse(0.0, 0.5 * (zb + zt), w, 0.5 * (zt - zb), dim("body_exponent"))))
    return loft(rings)


def sidepods():
    st = dim("sidepod_stations_b") if _dims.at_least("B") else dim("sidepod_stations")
    xs = np.array([s[0] for s in st], float)
    cols = [PchipInterpolator(xs, [s[k] for s in st]) for k in (1, 2, 3, 4)]
    nose = dim("sidepod_nose_f") if _dims.has("F") else None     # D-94: the top and bottom ahead of XF 2000
    if nose:
        nx = np.array([s[0] for s in nose], float)
        ncol = [PchipInterpolator(nx, [s[k] for s in nose]) for k in (1, 2)]
        xs = np.concatenate([xs, nx])
    rings_r = []
    for x in np.unique(np.concatenate([np.linspace(xs.min(), xs.max(), 50), xs])):
        yi, yo, zb, zt = (float(c(x)) for c in cols)
        if nose and x < nx[-1]:
            zb, zt = (float(c(x)) for c in ncol)
        rings_r.append((x, superellipse(0.5 * (yi + yo), 0.5 * (zb + zt), 0.5 * (yo - yi),
                                        0.5 * (zt - zb), dim("sidepod_exponent"))))
    right = loft(rings_r)
    return right + right.mirror([0, 1, 0])


def floor_solid(diffuser_exit_height):
    t = dim("floor_thickness")
    plan = dim("floor_planform")
    outline = [(x, y) for x, y in plan] + [(x, -y) for x, y in plan[::-1]]
    slab = extrude_z(outline, 0.0, 450.0)
    roof = roof_profile(diffuser_exit_height)
    xs = np.linspace(550, dim("diffuser_exit_x"), 80)
    top = [(x, float(roof(x)) + t) for x in xs]
    profile = extrude_y([(550.0, 0.0)] + top + [(dim("diffuser_exit_x"), 0.0)], -900, 900)
    bib = extrude_y(dim("bib"), -dim("bib_halfwidth"), dim("bib_halfwidth"))
    if _dims.at_least("B"):
        bib = bib ^ rounded_bib_trim()
    return (slab ^ profile) + bib


def rounded_bib_trim():
    """Design revision B (D-50): a solid that rounds the bib's front in side and plan view."""
    (x0, x1), (z0, z1) = (lambda b: ((min(p[0] for p in b), max(p[0] for p in b)),
                                     (min(p[1] for p in b), max(p[1] for p in b))))(dim("bib"))
    ax, az, apx = dim("bib_nose_b")
    hw = dim("bib_halfwidth")
    zc, bz = 0.5 * (z0 + z1), 0.5 * (z1 - z0)
    t = np.linspace(0.5 * np.pi, 1.5 * np.pi, 33)
    side = [(x0 + ax + ax * np.cos(a), zc + bz * np.sin(a)) for a in t] + [(x1 + 10, z0 - 10), (x1 + 10, z1 + 10)]
    side[0], side[-3] = (x0 + ax, z1 + 10), (x0 + ax, z0 - 10)
    plan = [(x0 + apx + apx * np.cos(a), hw * np.sin(a)) for a in t] + [(x1 + 10, -hw - 10), (x1 + 10, hw + 10)]
    plan[0], plan[-3] = (x0 + apx, hw + 10), (x0 + apx, -hw - 10)
    return extrude_y(side, -hw - 10, hw + 10) ^ extrude_z(plan, z0 - 10, z1 + 10)


def roof_profile(diffuser_exit_height):
    pts = list(dim("tunnel_roof")) + [(dim("diffuser_exit_x"), diffuser_exit_height),
                                      (dim("diffuser_exit_x") + 100, diffuser_exit_height)]
    xs, zs = zip(*pts)
    return PchipInterpolator(xs, zs)


def tunnel_cavity(diffuser_exit_height):
    """The two underfloor tunnels: removed from the assembled body last."""
    roof = roof_profile(diffuser_exit_height)
    x0, x1 = 550.0, dim("diffuser_exit_x") + 100
    xs = np.linspace(x0, x1, 90)
    side = extrude_y([(x0, -20.0)] + [(x, float(roof(x))) for x in xs] + [(x1, -20.0)], -1100, 1100)
    xs2 = np.linspace(x0, x1, 120)
    keel = _interp(dim("floor_keel_halfwidth"), xs2)
    plan = dim("floor_planform")

    def plan_cut(edge):
        outer = np.maximum(edge - dim("floor_skirt_width"), keel + 40.0)
        if _dims.at_least("B"):
            inner_edge = np.array([_edge_region_inner(x) for x in xs2])
            outer = np.maximum(np.minimum(outer, inner_edge - dim("tunnel_edge_wall")), keel + 40.0)
        right = [(x, k) for x, k in zip(xs2, keel)] + [(x, o) for x, o in zip(xs2[::-1], outer[::-1])]
        left = [(x, -y) for x, y in right]
        return extrude_z(right, -30.0, 600.0) + extrude_z(left, -30.0, 600.0)

    cav = side ^ plan_cut(np.array([_interp(plan, x) for x in xs2]))
    if _dims.at_least("C"):
        # D-66: up to revision B the skirt followed the swept leading edge and closed each
        # tunnel's mouth. Ahead of the end of the sweep the skirt is now not built, so the mouth
        # is open across the leading edge. The extra cut is kept inside the floor's planform,
        # so it removes floor only (not the chassis or the bib ahead of the floor).
        mouth = side ^ plan_cut(np.array([_interp(plan, max(x, dim("tunnel_mouth_x"))) for x in xs2]))
        # (the outline is moved 10 mm forward so that its edge does not lie on the floor's own
        # leading edge, which gives coincident vertices at STL precision)
        outline = [(x - 10.0, y) for x, y in plan] + [(x - 10.0, -y) for x, y in plan[::-1]]
        cav = cav + (mouth ^ extrude_z(outline, -100.0, 700.0) ^ box(x0, dim("tunnel_mouth_x") + 50, -1100, 1100, -100, 700))
    return cav


def _blend(y, y0, y1):
    """0 below y0, 1 above y1, cosine in between (smooth: no step for 3.9.1 j, no kink for k)."""
    t = np.clip((y - y0) / (y1 - y0), 0.0, 1.0)
    return 0.5 * (1.0 - np.cos(np.pi * t))


def _fw391_sections(flap_angle, y):
    """D-103: (main, flap) outlines in (x, z) at span station |y|, before the sweep shift."""
    y = abs(y)
    m, p, t_main = dim("fw_main_naca")
    fm, fp, t_flap = dim("fw_flap_naca")
    tc_in, fy0, fy1 = dim("fw391_flap_tc")
    tc_out, my0, my1 = dim("fw391_main_tc_outer")
    yb0, yb1, z_tip, a_tip, f_tip, cf_tip = dim("fw391_tip")
    w = _blend(y, yb0, yb1)
    y_split, d_ang = dim("fw_flap_outer")
    hb = 0.5 * dim("fw391_flap_blend")
    c_m = dim("fw_main_chord")
    z_m = (1 - w) * dim("fw_main_le_z") + w * z_tip
    a_m = (1 - w) * dim("fw_main_angle_deg") + w * a_tip
    main_tc = t_main + (tc_out - t_main) * _blend(y, my0, my1)
    main = inverted_element((m, p, main_tc), c_m, 0.0, z_m, a_m)
    te_x, te_z = te_of(c_m, 0.0, z_m, a_m)
    a_f = (1 - w) * (flap_angle + d_ang * _blend(y, y_split - hb, y_split + hb)) + w * f_tip
    c_f = (1 - w) * dim("fw_flap_chord") + w * cf_tip
    flap_tc = tc_in + (t_flap - tc_in) * _blend(y, fy0, fy1)
    flap = inverted_element((fm, fp, flap_tc), c_f, te_x - dim("fw391_slot_overlap_x"), te_z + dim("slot_gap_z"), a_f)
    return main, flap


def _fw391_shift(y):
    """Sweep shift in x at span station y: sweep * |y|, with |y| rounded inside y0 (3.9.1 k)."""
    y0, ay = dim("fw391_round_y0"), abs(y)
    g = ay if ay >= y0 else 0.5 * y0 + ay * ay / (2.0 * y0)
    return dim("fw391_le_x0") + dim("fw_sweep") * g


def _loft_y(rings):
    """Closed solid through rings of 3-D points (same count), stacked along y."""
    n, m = len(rings[0]), len(rings)
    v = np.vstack(rings + [np.mean(rings[0], 0, keepdims=True), np.mean(rings[-1], 0, keepdims=True)]).astype(np.float32)
    tris = []
    for i in range(m - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = a + n, b + n
            tris += [(a, b, d), (a, d, c)]
    c0, c1 = m * n, m * n + 1
    for j in range(n):
        tris.append((c0, (j + 1) % n, j))
        tris.append((c1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n))
    t = np.array(tris, np.uint32)
    p0, p1, p2 = v[t[:, 0]].astype(float), v[t[:, 1]].astype(float), v[t[:, 2]].astype(float)
    if np.einsum("ij,ij->i", p0, np.cross(p1, p2)).sum() < 0:
        t = t[:, ::-1].copy()
    solid = Manifold(Mesh(vert_properties=v, tri_verts=t))
    if solid.status().name != "NoError":
        raise ValueError(f"wing loft is not a valid solid: {solid.status()}")
    return solid


def _front_wing_391(flap_angle, profiles_only):
    """The loft runs on past Y 900 into the plate (Y 911, the tip's part of RV-FW-TIP below Z 170, A1-21.15),
    so the profiles and the tip are one surface: no fill with faces next to the profiles' ends."""
    span = dim("fw_main_span_y")
    y_end = dim("fw_endplate_legal")[0] + 1.0
    ys = np.unique(np.concatenate([np.arange(-span, span + 0.1, 10.0), np.arange(-120.0, 120.1, 5.0),
                                   [-y_end, y_end]]))
    rings = ([], [])
    for y in ys:
        dx = _fw391_shift(y)
        for k, sec in enumerate(_fw391_sections(flap_angle, min(abs(y), span))):
            rings[k].append(np.column_stack([sec[:, 0] + dx, np.full(len(sec), y), sec[:, 1]]))
    wing = _loft_y(rings[0]) + _loft_y(rings[1])
    if profiles_only:
        return wing.trim_by_plane([0, -1, 0], -span).trim_by_plane([0, 1, 0], -span)
    a_tip = dim("fw391_tip")[3]
    ep = _legal_endplate(dim("fw_main_chord"), dim("fw391_le_x0"), dim("fw391_tip")[2], a_tip,
                         dim("fw_sweep"), fill=False)
    return wing + ep + ep.mirror([0, 1, 0])


def front_wing(flap_angle, profiles_only=False):
    """profiles_only=True: the main plane and flap alone (what must lie in RV-FW-PROFILES)."""
    if dim("fw391"):
        return _front_wing_391(flap_angle, profiles_only)
    sweep = dim("fw_sweep")
    x_le = dim("fw_le_x_at_y0")
    c_m, z_m, a_m = dim("fw_main_chord"), dim("fw_main_le_z"), dim("fw_main_angle_deg")
    main = extrude_y(inverted_element(dim("fw_main_naca"), c_m, x_le, z_m, a_m), -dim("fw_main_span_y"), dim("fw_main_span_y"))
    if dim("fw_main_outer"):
        # D-87 (step 2C wing work): the main plane outboard of Y split at its own angle, about the
        # same leading edge; the flap (inboard of the split) still hangs off the inboard section
        y_split, d_ang = dim("fw_main_outer")
        span = dim("fw_main_span_y")
        sec_o = inverted_element(dim("fw_main_naca"), c_m, x_le, z_m, a_m + d_ang)
        sec_i = inverted_element(dim("fw_main_naca"), c_m, x_le, z_m, a_m)
        main = (extrude_y(sec_i, -y_split - 5.0, y_split + 5.0) + extrude_y(sec_o, y_split - 5.0, span)
                + extrude_y(sec_o, -span, -y_split + 5.0))
    te_x, te_z = te_of(c_m, x_le, z_m, a_m)
    flap_le = (te_x - dim("slot_overlap_x"), te_z + dim("slot_gap_z"))
    flap = extrude_y(inverted_element(dim("fw_flap_naca"), dim("fw_flap_chord"), *flap_le, flap_angle),
                     -dim("fw_flap_span_y"), dim("fw_flap_span_y"))
    if _dims.at_least("B"):
        # D-65: the flap is flatter outboard, so the wing loads inboard and turns less air
        # onto the front tyres
        y_split, d_ang = dim("fw_flap_outer")
        span = dim("fw_flap_span_y")
        sec_o = inverted_element(dim("fw_flap_naca"), dim("fw_flap_chord"), *flap_le, flap_angle + d_ang)
        sec_i = inverted_element(dim("fw_flap_naca"), dim("fw_flap_chord"), *flap_le, flap_angle)
        flap = (extrude_y(sec_i, -y_split - 5.0, y_split + 5.0) + extrude_y(sec_o, y_split - 5.0, span)
                + extrude_y(sec_o, -span, -y_split + 5.0))
    if dim("fw_endplate_legal"):
        ep = _legal_endplate(c_m, x_le, z_m, a_m + (dim("fw_main_outer") or (0.0, 0.0))[1], sweep)
    else:
        y0, y1, ex0, ex1, ez0, ez1 = dim("fw_endplate")
        ep = box(ex0, ex1, y0, y1, ez0, ez1)
    wing = main + flap
    if dim("fw_sweep_exact"):
        # D-99: sweep each half by an exact shear (x += sweep * |Y|). A shear maps flat faces to
        # flat faces, so the result is the designed wing whatever vertices the mesh has.
        right = wing.trim_by_plane([0, 1, 0], 0.0).transform([[1, sweep, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
        left = wing.trim_by_plane([0, -1, 0], 0.0).transform([[1, -sweep, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
        wing = right + left
    else:
        # up to D-99 (every run before fa_e00s): the sweep moved vertices only, and the extruded
        # elements have vertices only at their ends, so pieces spanning Y = 0 stayed straight
        wing = wing.warp_batch(lambda p: np.column_stack([p[:, 0] + sweep * np.abs(p[:, 1]), p[:, 1], p[:, 2]]))
    if profiles_only:
        return wing
    return wing + ep + ep.mirror([0, 1, 0])


def _plane_keep(solid, p1, p2, p3, keep_point):
    """Trim solid by the plane through p1, p2, p3, keeping the side keep_point is on."""
    a, b, c = (np.array(p, float) for p in (p1, p2, p3))
    n = np.cross(b - a, c - a)
    if n @ (np.array(keep_point, float) - a) < 0:
        n = -n
    n = n / np.linalg.norm(n)
    return solid.trim_by_plane(list(n), float(n @ a))


def _legal_endplate(c_m, x_le, z_m, tip_angle, sweep, fill=True):
    """D-100: the endplate inside RV-FW-EP (above Z 200) and RV-FW-TIP (below), App. 1 §21.
    A plate Y y0..y1 (outboard of Y 910, so clear of the §21.15 trim), XF x0..x1, from the §21.3
    plane up to z_top (covers RS-FWEP-BODY from the side, Art. 3.9.2 c). Above Z 200 its front is
    trimmed by the §21.14 plane, below Z 200 by the A1-21.10 plan line. A fill joins the main
    plane's tip section to it (Y 900..y0, below Z tip_z, the part of RV-FW-TIP §21.15 leaves)."""
    y0, y1, x0, x1, z_top, tip_z = dim("fw_endplate_legal")
    toe = dim("fw_endplate_toe_deg")
    plate = box(x0, x1, y0, y1, 100.0, z_top)          # Z >= 100: A1-21.1 h
    if toe:
        # step 2C candidate (D-101): the plate turned in plan about its inboard leading corner,
        # trailing edge outboard (Art. 3.9.2 a i allows up to 10 deg to the X axis)
        plate = plate.translate([-x0, -y0, 0.0]).rotate([0.0, 0.0, toe]).translate([x0, y0, 0.0])
    plate = _plane_keep(plate, (-825, 975, 100), (-475, 975, 125), (-475, 350, 160), (-700, 950, 400))
    y_hi = 990.0 if toe else y1 + 5
    upper = _plane_keep(plate ^ box(x0 - 50, x1 + 50, y0 - 5, y_hi, 200.0, z_top + 5),
                        (-975, 975, 200), (-975, 900, 200), (-825, 975, 475), (-600, 950, 300))
    lower = plate ^ box(x0 - 50, x1 + 50, y0 - 5, y_hi, 80.0, 200.0)
    lower = _plane_keep(lower, (-1350, 0, 0), (-975, 975, 0), (-1350, 0, 500), (-600, 950, 100))
    if not fill:   # D-103: the profiles' loft carries on into the plate itself
        return upper + lower
    secs = [inverted_element(dim("fw_main_naca"), c_m, x_le, z_m, tip_angle)]
    fill = extrude_y(secs[0], 899.0, y0 + 1.0).transform([[1, sweep, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
    if toe:
        t = math.radians(toe)
        y_far = y0 + (x1 - x0) * math.tan(t) + 1.0
        fill = extrude_y(secs[0], 899.0, y_far).transform([[1, sweep, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
        fill = fill ^ box(-1100.0, -400.0, 899.0, y_far, 0.0, tip_z)
        # keep the fill inboard of the plate's outer face, so it ends inside the plate
        cx, cy = x0 - (y1 - y0) * math.sin(t), y0 + (y1 - y0) * math.cos(t)
        fill = _plane_keep(fill, (cx, cy, 0.0), (cx + math.cos(t), cy + math.sin(t), 0.0), (cx, cy, 100.0),
                           (x0, 0.0, 100.0))
    else:
        fill = fill ^ box(-1100.0, -400.0, 899.0, y0 + 1.0, 0.0, tip_z)
    return upper + lower + fill


def rear_wing(flap_angle, profiles_only=False):
    """profiles_only=True: the main plane and flap alone (what must lie in RV-RW-PROFILES)."""
    xr0 = dim("wheelbase")
    c_m, a_m = dim("rw_main_chord"), dim("rw_main_angle_deg")
    le = (xr0 + dim("rw_main_le_xr"), dim("rw_main_le_z"))
    span = dim("rw_span_y")
    main = extrude_y(inverted_element(dim("rw_main_naca"), c_m, *le, a_m), -span, span)
    te_x, te_z = te_of(c_m, *le, a_m)
    flap_le = (te_x - dim("slot_overlap_x"), te_z + dim("slot_gap_z"))
    flap = extrude_y(inverted_element(dim("rw_flap_naca"), dim("rw_flap_chord"), *flap_le, flap_angle), -span, span)
    if profiles_only:
        return main + flap
    y0, y1, ex0, ex1, ez0, ez1 = dim("rw_endplate")
    ep = box(xr0 + ex0, xr0 + ex1, y0, y1, ez0, ez1)
    if dim("d104"):   # Art. 3.10.2 b (25 mm) and A1-33.1 e
        hw, px0, px1a, px1b, pz0, pz1 = dim("rw_pylon_d104")
        pylon = extrude_y([(xr0 + px0, pz0), (xr0 + px1a, pz0), (xr0 + px1b, pz1), (xr0 + px0, pz1)], -hw, hw)
    else:
        hw, px0, px1, pz0, pz1 = dim("rw_pylon")
        pylon = box(xr0 + px0, xr0 + px1, -hw, hw, pz0, pz1)
    return main + flap + ep + ep.mirror([0, 1, 0]) + pylon


def tyre_outer_y(front=True):
    """Outer tyre face Y (mm): D-07's Y 1000, or with D-104 the wheels moved inboard (Art. 10.10.1)."""
    if dim("d104_track"):
        return dim("tyre_outer_y_d104")[0 if front else 1]
    return dim("tyre_outer_y")


def wheel(width, x_c, y_inner):
    """Closed tyre with rounded shoulders, axis along y, centred on (x_c, ., 0) in car-free frame."""
    r = dim("tyre_diameter") / 2
    rc = dim("tyre_shoulder_radius")
    a1 = np.linspace(-np.pi / 2, 0, 12)
    a2 = np.linspace(0, np.pi / 2, 12)
    prof = [(0.0, 0.0)]
    prof += [(r - rc + rc * math.cos(a), rc + rc * math.sin(a)) for a in a1]
    prof += [(r - rc + rc * math.cos(a), width - rc + rc * math.sin(a)) for a in a2]
    prof += [(0.0, width)]
    solid = Manifold.revolve(_cs(prof), SEG)            # axis = +z, height 0..width
    solid = solid.rotate([90, 0, 0])                    # axis -> y, occupies y in [-width, 0]
    return solid.translate([x_c, y_inner + width, 0.0])


# ------------------------------------------------- design revision B: realism parts ---
def _ellipse(cx, cy, a, b, t0=0.0, t1=2 * np.pi, n=48, endpoint=False):
    t = np.linspace(t0, t1, n, endpoint=endpoint)
    return [(cx + a * np.cos(u), cy + b * np.sin(u)) for u in t]


def extrude_x(pts_yz, x0, x1):
    """2-D outline in (y, z) extruded along X from x0 to x1."""
    # rotate([0,90,0]) maps (u, v, w) -> (w, v, -u): give the outline as (-z, y).
    return Manifold.extrude(_cs([(-z, y) for y, z in pts_yz]), x1 - x0).rotate([0, 90, 0]).translate([x0, 0, 0])


def capsule(p, q, r, seg=24):
    return Manifold.batch_hull([Manifold.sphere(r, seg).translate(list(p)), Manifold.sphere(r, seg).translate(list(q))])


def _mirror_pair(solid):
    return solid + solid.mirror([0, 1, 0])


def airbox():
    """D-53: airbox and roll-hoop spine from C-C rearward, with a blind inlet (no engine flow)."""
    st = dim("airbox_stations")
    xs = np.array([s[0] for s in st], float)
    cols = [PchipInterpolator(xs, [s[k] for s in st]) for k in (1, 2, 3)]
    rings = []
    for x in np.unique(np.concatenate([np.linspace(xs[0], xs[-1], 60), xs])):
        w, zb, zt = (float(c(x)) for c in cols)
        rings.append((x, superellipse(0.0, 0.5 * (zb + zt), w, 0.5 * (zt - zb), dim("body_exponent"))))
    return loft(rings)


def airbox_inlet():
    x0, x1, zc, hw, hh = dim("airbox_inlet")
    return extrude_x(_ellipse(0.0, zc, hw, hh), x0, x1)


def cockpit_cut():
    """D-54: the cockpit opening, cut down to the (unmodelled) driver at z_floor."""
    xf, xr, hw, zf = dim("cockpit_opening")
    rc = 50.0
    front = _ellipse(xf + 150.0, 0.0, 150.0, hw, 0.5 * np.pi, 1.5 * np.pi, 33, True)
    rear = (_ellipse(xr - rc, -hw + rc, rc, rc, 1.5 * np.pi, 2.0 * np.pi, 9, True)
            + _ellipse(xr - rc, hw - rc, rc, rc, 0.0, 0.5 * np.pi, 9, True))
    return extrude_z(front + rear, zf, 1300.0)


def helmet():
    x, z, ax, ay, az = dim("helmet")
    return Manifold.sphere(1.0, 48).scale([ax, ay, az]).translate([x, 0.0, z])


def halo():
    pts = dim("halo_path")
    r = dim("halo_radius")
    right = None
    for p, q in zip(pts[:-1], pts[1:]):
        c = capsule(p, q, r)
        right = c if right is None else right + c
    return _mirror_pair(right)


def mirrors():
    if dim("d104"):
        # D-104, Art. 3.6.4: the body an ellipsoid along the box's face line, inside the 80 x 160 x 75 mm
        # box; the inner stay in two pieces, the second inside the box
        x, y, z, a_long, a_across, az, face = dim("mirror_d104")
        th = 90.0 - face                       # face line from the Y axis, outer edge rearward
        body = Manifold.sphere(1.0, 48).scale([a_across, a_long, az]).rotate([0, 0, -th]).translate([x, y, z])
        segs, r = dim("mirror_stay_d104")
        for p, q in segs:
            body = body + capsule(p, q, r, 16)
        return _mirror_pair(body)
    x, y, z, ax, ay, az = dim("mirror")
    p, q, r = dim("mirror_stalk")
    right = Manifold.sphere(1.0, 32).scale([ax, ay, az]).translate([x, y, z]) + capsule(p, q, r, 16)
    return _mirror_pair(right)


def rw_beam():
    naca, c, le_xr, le_z, ang, span = dim("rw_beam")
    return extrude_y(inverted_element(naca, c, dim("wheelbase") + le_xr, le_z, ang), -span, span)


def _edge_region_inner(x):
    return float(_interp(dim("floor_edge_region"), x))


def floor_edge_cut(floor):
    """D-61: in the floor-edge region (A1-5.14..5.17) keep only a thin shelf of the floor."""
    pts = dim("floor_edge_region")
    poly = [(x, y) for x, y in pts] + [(pts[-1][0], 900.0), (pts[0][0], 900.0)]
    region = extrude_z(poly, -100.0, 700.0)
    z0, z1 = dim("floor_edge_shelf_z")
    region_lr = region + region.mirror([0, 1, 0])
    shelf_lr = floor ^ region_lr ^ box(pts[0][0] - 10, pts[-1][0] + 10, -1000, 1000, z0, z1)
    return (floor - region_lr) + shelf_lr


def floor_edge_wing():
    """D-62: a small wing along the floor edge inside RV-FLOOR-EDGE (Art. 3.5.3)."""
    chord, tc, ang, zc, path = dim("floor_edge_wing")
    sec = naca4(0.0, 0.5, tc, chord, 40)               # (u along chord, v thickness)
    sec[:, 0] -= 0.5 * chord
    a = math.radians(ang)
    # chord across the edge (y), outer end lower; section given as (y, z) about (0, zc)
    yz = [(u * math.cos(a) + v * math.sin(a), zc - u * math.sin(a) + v * math.cos(a)) for u, v in sec]
    xs, ys = zip(*path)
    w = extrude_x(yz, xs[0], xs[-1])
    w = w.refine_to_length(60.0)
    w = w.warp_batch(lambda q: np.column_stack([q[:, 0], q[:, 1] + np.interp(q[:, 0], xs, ys), q[:, 2]]))
    sx, sc, stc = dim("floor_edge_wing_struts")
    z_shelf = dim("floor_edge_shelf_z")[1]
    for x in sx:
        sec = naca4(0.0, 0.5, stc, sc, 30)
        sec[:, 0] += x - 0.5 * sc
        sec[:, 1] += float(np.interp(x, xs, ys))
        w = w + extrude_z(sec, z_shelf - 5.0, zc + 5.0)
    return _mirror_pair(w)


def floor_fences(diffuser_exit_height):
    """D-63: plate fences hanging from the tunnel roof (Art. 3.5.2, RV-FLOOR-FENCE)."""
    t = dim("floor_fence_thickness")
    roof = roof_profile(diffuser_exit_height)
    # the plane of A1-5.8; fence material below it is discarded
    p1, p2, p3 = np.array([635.0, 630, 42]), np.array([550.0, 0, 25]), np.array([2200.0, 800, 0])
    n = np.cross(p2 - p1, p3 - p1)
    n = n if n[2] > 0 else -n
    n = n / np.linalg.norm(n)
    right = None
    for y0, x0, x1, a0, a1 in dim("floor_fences"):
        xs = np.linspace(x0, x1, 40)
        ang = np.radians(np.interp(xs, [x0, x1], [a0, a1]))
        ys = y0 + np.concatenate([[0.0], np.cumsum(np.tan(0.5 * (ang[1:] + ang[:-1])) * np.diff(xs))])
        nx, ny = -np.sin(ang), np.cos(ang)
        outline = ([(x + 0.5 * t * a, y + 0.5 * t * b) for x, y, a, b in zip(xs, ys, nx, ny)]
                   + [(x - 0.5 * t * a, y - 0.5 * t * b) for x, y, a, b in zip(xs[::-1], ys[::-1], nx[::-1], ny[::-1])])
        plate = extrude_z(outline, -50.0, 500.0)
        under_roof = extrude_y([(x0 - 50, -60.0)] + [(x, float(roof(x)) + 10.0) for x in np.linspace(x0 - 50, x1 + 50, 60)]
                               + [(x1 + 50, -60.0)], -1100, 1100)
        f = (plate ^ under_roof).trim_by_plane(list(n), float(n @ p1))
        right = f if right is None else right + f
    return _mirror_pair(right)


def _body_to_ground(p, alpha_deg, hf):
    a = math.radians(alpha_deg)
    x, y, z = p
    return np.array([x * math.cos(a) - z * math.sin(a), y, x * math.sin(a) + z * math.cos(a) + hf])


def _member_frame(p_in, p_out, phi_deg=0.0):
    """Unit vectors of a member: t along the load line, u along the chord (leading to trailing
    edge), v = t x u. With phi_deg = 0 the chord is X projected normal to the load line (D-60);
    phi_deg turns the section about the load line (D-81)."""
    t = p_out - p_in
    t = t / np.linalg.norm(t)
    u = np.array([1.0, 0.0, 0.0]) - t[0] * t
    u /= np.linalg.norm(u)
    v = np.cross(t, u)
    if phi_deg:
        c, s = math.cos(math.radians(phi_deg)), math.sin(math.radians(phi_deg))
        u, v = c * u + s * v, c * v - s * u
    return t, u, v


def member_incidence(u, alpha_deg):
    """Art. 3.14.1 h: angle (deg) between the chord and the car's Z=0 plane, positive nose down
    (trailing edge above the leading edge). The body is pitched rear-up by alpha_deg."""
    a = math.radians(alpha_deg)
    return math.degrees(math.asin(float(np.dot(u, [-math.sin(a), 0.0, math.cos(a)]))))


def _phi_for_incidence(p_in, p_out, target_deg, alpha_deg):
    """D-81: the turn about the load line that gives the chord the target incidence (the smaller
    of the two solutions)."""
    t, u, v = _member_frame(p_in, p_out)
    a = math.radians(alpha_deg)
    zc = np.array([-math.sin(a), 0.0, math.cos(a)])
    A, B = float(np.dot(u, zc)), float(np.dot(v, zc))
    R, d = math.hypot(A, B), math.atan2(B, A)
    s = math.sin(math.radians(target_deg)) / R
    if abs(s) > 1:
        raise ValueError("incidence not reachable by turning about the load line")
    sols = [d + math.acos(s), d - math.acos(s)]
    sols = [math.degrees(math.atan2(math.sin(x), math.cos(x))) for x in sols]
    return min(sols, key=abs)


def _faired_member(p_in, p_out, chord, thick, y_cut, burial=40.0, phi_deg=0.0):
    """D-60: a suspension member in its fairing, a symmetric NACA section normal to the load line
    (Art. 3.14.1, 10.3.6), chord flow-aligned, centroid on the load line; trimmed inside the drum.
    phi_deg: the section turned about the load line (D-81, revision D)."""
    length = float(np.linalg.norm(p_out - p_in))
    t, u, v = _member_frame(p_in, p_out, phi_deg)
    sec = naca4(0.0, 0.5, thick / chord, chord, 40)[:, :2]
    sec[:, 0] -= dim("susp_section_centroid") * chord
    m = Manifold.extrude(_cs(sec), length + burial).translate([0, 0, -burial])
    m = m.transform(np.column_stack([u, v, t, p_in]))
    return m.trim_by_plane([0.0, -1.0, 0.0], -y_cut)


def corner_parts(p, alpha_deg, nudge=0.0):
    """D-59, D-60: brake drums and the six faired suspension members per wheel, right side, in
    the ground frame. Inboard ends move with the sprung body, outboard ends with the wheel."""
    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    rd, ld_f, ld_r, ov = dim("drum")
    drums, members = [], []
    for key, xc, width, ld in (("susp_front", 0.0, dim("tyre_width_front"), ld_f),
                               ("susp_rear", dim("wheelbase"), dim("tyre_width_rear"), ld_r)):
        yo = tyre_outer_y(key == "susp_front")
        y_in = yo - width
        yc = yo - width / 2
        drum = Manifold.cylinder(ld + ov, rd, rd, SEG).rotate([90, 0, 0]).translate([xc, y_in + ov, zc])
        drums.append(drum)
        for name, pin, pout, chord, thick in dim(key):
            if dim("d104"):   # Art. 3.14.1 g
                thick = max(thick, math.ceil(chord / dim("susp_aspect_d104")))
            a = _body_to_ground((pin[0] + nudge, pin[1], pin[2]), alpha_deg, p["front_ride_height"])
            b = np.array([xc + pout[0], yc + pout[1], zc + pout[2]])
            y_cut = y_in - 15.0
            s = (y_cut - a[1]) / (b[1] - a[1])
            c = a + s * (b - a)
            phi = 0.0
            if _dims.at_least("D"):
                phi = _phi_for_incidence(a, b, dim("susp_incidence_e" if _dims.has("E") else "susp_incidence_d")[f"{key}.{name}"], alpha_deg)
            t, u, v = _member_frame(a, b, phi)
            k = dim("susp_section_centroid")
            for e in (c - k * chord * u, c + (1 - k) * chord * u, c + 0.5 * thick * v, c - 0.5 * thick * v):
                if math.hypot(e[0] - xc, e[2] - zc) > rd - 5.0:
                    raise ValueError(f"{key}.{name} leaves the drum at the cut plane")
            members.append((f"{key}.{name}", _faired_member(a, b, chord, thick, y_cut, dim("susp_burial"), phi)))
    return drums, members


# ------------------------------------------------------------------------- assembly ---
def _pinches_at_float32(solid):
    """True if two distinct vertices of the solid coincide once written as 32-bit floats (STL), or
    once read back and merged on trimesh's 1e-8 m grid, as the H0.3 check does (o020, D-104:
    two vertices 7.5e-9 m apart were distinct at float32 but merged on read-back)."""
    v = np.asarray(solid.to_mesh().vert_properties)[:, :3].astype(np.float32)
    if len(np.unique(v, axis=0)) < len(v):
        return True
    grid = np.round(v.astype(np.float64) * 1e8).astype(np.int64)
    return len(np.unique(grid, axis=0)) < len(v)


def check_params(params):
    for k, spec in PARAMS.items():
        if k not in params:
            raise KeyError(f"missing parameter {k}")
        lo = min(b[0] for b in (spec["train"], spec["oor"]) if b)
        hi = max(b[1] for b in (spec["train"], spec["oor"]) if b)
        if not lo - 1e-9 <= params[k] <= hi + 1e-9:
            raise ValueError(f"{k}={params[k]} outside declared range [{lo}, {hi}]")
    extra = set(params) - set(PARAMS)
    if extra:
        raise KeyError(f"unknown parameters {sorted(extra)}")


def build_car(params=None, half=True, detail=False, fine=False):
    """Return {'body': Manifold, 'wheel_front': Manifold, 'wheel_rear': Manifold} in metres.
    detail=True also returns the revision-B pieces the H0.3 check looks at separately.
    fine=True also returns '_fine': the thin parts (fences, floor-edge wing) for the CFD's extra
    refinement region (they are already part of the body)."""
    p = dict(NOMINAL)
    if params:
        p.update(params)
    check_params(p)
    rev_d = _dims.at_least("D")
    if rev_d:
        # Revision D (Vishnu, 2026-12-07): the donor floor with its keel tail (DONOR_T17, D-70..D-79),
        # which carries both floor compliance fixes (planform D-77, keel D-78). No floor-edge
        # wing and no fences (Step 2A's floor had none). diffuser_exit_height has no effect.
        from . import donor_floor as _donor
        donor = dict(_donor.DONOR_T17, tail_cut=False)   # same solid, no pinched vertices
        floor = _donor.donor_floor(donor)[0]
        body = body_loft() + sidepods()
    else:
        floor = floor_solid(p["diffuser_exit_height"])
        if _dims.at_least("B"):
            floor = floor_edge_cut(floor)
        body = body_loft() + sidepods() + floor
    rev_b = _dims.at_least("B")
    fw = Manifold() if "front_wing" in OMIT else front_wing(p["fw_flap_angle"])
    # revision B adds the front wing inside the nudge loop below (D-60): it is far from every
    # cut that follows, so adding it last gives the same solid
    body = (body if rev_b else body + fw) + rear_wing(p["rw_flap_angle"])
    if rev_b:
        body = body + airbox() + rw_beam() + mirrors()
    body = body - (_donor.donor_cavity(donor) if rev_d else tunnel_cavity(p["diffuser_exit_height"]))
    if rev_b:
        body = body - cockpit_cut() - airbox_inlet()
        body = body + helmet() + halo()
        if not rev_d:
            body = body + floor_edge_wing() + floor_fences(p["diffuser_exit_height"])
    if rev_d:
        body = body + floor

    # Ride height: rigid pitch of the sprung body about the front axle, then lift (D-20, D-21).
    hf, hr = p["front_ride_height"], p["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    body = body.rotate([0, -alpha, 0]).translate([0, 0, hf])   # rotate about y: rear goes up
    thin = None
    if rev_b and fine and not rev_d:
        thin = (floor_edge_wing() + floor_fences(p["diffuser_exit_height"])).rotate([0, -alpha, 0]).translate([0, 0, hf])
    extra = {}
    if rev_b:
        bare = body
        for nudge in dim("susp_nudge"):
            drums, members = corner_parts(p, alpha, nudge)
            corners = Manifold.batch_boolean(drums + [m for _, m in members], OpType.Add)
            fw_n = fw.translate([nudge, 0, 0]).rotate([0, -alpha, 0]).translate([0, 0, hf])
            body = bare + fw_n + (corners if half else _mirror_pair(corners))
            if not _pinches_at_float32(body.scale([1e-3, 1e-3, 1e-3])):
                break
        else:
            raise ValueError("every nudge gives a surface that pinches at STL precision")
        if detail:
            extra = {"_bare_body": bare + fw_n, "_drums": drums, "_members": members, "_nudge": nudge}

    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    wf = wheel(dim("tyre_width_front"), 0.0, tyre_outer_y(True) - dim("tyre_width_front")).translate([0, 0, zc])
    wr = wheel(dim("tyre_width_rear"), dim("wheelbase"), tyre_outer_y(False) - dim("tyre_width_rear")).translate([0, 0, zc])

    if half:
        body = body.trim_by_plane([0, 1, 0], dim("half_car_trim_y"))
    else:
        wf = wf + wf.mirror([0, 1, 0])
        wr = wr + wr.mirror([0, 1, 0])
    parts = {"body": body, "wheel_front": wf, "wheel_rear": wr}
    out = {k: v.scale([1e-3, 1e-3, 1e-3]) for k, v in parts.items()}
    if thin is not None:
        out["_fine"] = (thin.trim_by_plane([0, 1, 0], 0.0) if half else thin).scale([1e-3, 1e-3, 1e-3])
    if detail and extra:
        sc = lambda m: m.scale([1e-3, 1e-3, 1e-3])  # noqa: E731
        out["_bare_body"] = sc(extra["_bare_body"])
        out["_drums"] = [sc(m) for m in extra["_drums"]]
        out["_members"] = [(n, sc(m)) for n, m in extra["_members"]]
        out["_nudge"] = extra["_nudge"]
    return out


def wheel_centres():
    """Wheel centres in metres (right-hand wheels), for the rotating-wall boundary condition."""
    zc = (dim("tyre_diameter") / 2 - dim("tyre_squash")) * 1e-3
    return {"wheel_front": (0.0, zc), "wheel_rear": (dim("wheelbase") * 1e-3, zc)}
