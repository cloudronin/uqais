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
    st = dim("body_stations_b") if _dims.SHAPE_REVISION == "B" else dim("body_stations")
    xs = np.array([s[0] for s in st], float)
    cols = [PchipInterpolator(xs, [s[k] for s in st]) for k in (1, 2, 3)]
    rings = []
    for x in np.unique(np.concatenate([np.linspace(xs[0], xs[-1], 90), xs])):
        w, zb, zt = (float(c(x)) for c in cols)
        rings.append((x, superellipse(0.0, 0.5 * (zb + zt), w, 0.5 * (zt - zb), dim("body_exponent"))))
    return loft(rings)


def sidepods():
    st = dim("sidepod_stations")
    xs = np.array([s[0] for s in st], float)
    cols = [PchipInterpolator(xs, [s[k] for s in st]) for k in (1, 2, 3, 4)]
    rings_r = []
    for x in np.unique(np.concatenate([np.linspace(xs[0], xs[-1], 50), xs])):
        yi, yo, zb, zt = (float(c(x)) for c in cols)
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
    if _dims.SHAPE_REVISION == "B":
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
    edge = np.array([_interp(plan, x) for x in xs2])
    outer = np.maximum(edge - dim("floor_skirt_width"), keel + 40.0)
    right = [(x, k) for x, k in zip(xs2, keel)] + [(x, o) for x, o in zip(xs2[::-1], outer[::-1])]
    left = [(x, -y) for x, y in right]
    pl = extrude_z(right, -30.0, 600.0) + extrude_z(left, -30.0, 600.0)
    return side ^ pl


def front_wing(flap_angle):
    sweep = dim("fw_sweep")
    x_le = dim("fw_le_x_at_y0")
    c_m, z_m, a_m = dim("fw_main_chord"), dim("fw_main_le_z"), dim("fw_main_angle_deg")
    main = extrude_y(inverted_element(dim("fw_main_naca"), c_m, x_le, z_m, a_m), -dim("fw_main_span_y"), dim("fw_main_span_y"))
    te_x, te_z = te_of(c_m, x_le, z_m, a_m)
    flap_le = (te_x - dim("slot_overlap_x"), te_z + dim("slot_gap_z"))
    flap = extrude_y(inverted_element(dim("fw_flap_naca"), dim("fw_flap_chord"), *flap_le, flap_angle),
                     -dim("fw_flap_span_y"), dim("fw_flap_span_y"))
    y0, y1, ex0, ex1, ez0, ez1 = dim("fw_endplate")
    ep = box(ex0, ex1, y0, y1, ez0, ez1)
    wing = main + flap
    wing = wing.warp_batch(lambda p: np.column_stack([p[:, 0] + sweep * np.abs(p[:, 1]), p[:, 1], p[:, 2]]))
    return wing + ep + ep.mirror([0, 1, 0])


def rear_wing(flap_angle):
    xr0 = dim("wheelbase")
    c_m, a_m = dim("rw_main_chord"), dim("rw_main_angle_deg")
    le = (xr0 + dim("rw_main_le_xr"), dim("rw_main_le_z"))
    span = dim("rw_span_y")
    main = extrude_y(inverted_element(dim("rw_main_naca"), c_m, *le, a_m), -span, span)
    te_x, te_z = te_of(c_m, *le, a_m)
    flap_le = (te_x - dim("slot_overlap_x"), te_z + dim("slot_gap_z"))
    flap = extrude_y(inverted_element(dim("rw_flap_naca"), dim("rw_flap_chord"), *flap_le, flap_angle), -span, span)
    y0, y1, ex0, ex1, ez0, ez1 = dim("rw_endplate")
    ep = box(xr0 + ex0, xr0 + ex1, y0, y1, ez0, ez1)
    hw, px0, px1, pz0, pz1 = dim("rw_pylon")
    pylon = box(xr0 + px0, xr0 + px1, -hw, hw, pz0, pz1)
    return main + flap + ep + ep.mirror([0, 1, 0]) + pylon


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
    x, y, z, ax, ay, az = dim("mirror")
    p, q, r = dim("mirror_stalk")
    right = Manifold.sphere(1.0, 32).scale([ax, ay, az]).translate([x, y, z]) + capsule(p, q, r, 16)
    return _mirror_pair(right)


def rw_beam():
    naca, c, le_xr, le_z, ang, span = dim("rw_beam")
    return extrude_y(inverted_element(naca, c, dim("wheelbase") + le_xr, le_z, ang), -span, span)


def _body_to_ground(p, alpha_deg, hf):
    a = math.radians(alpha_deg)
    x, y, z = p
    return np.array([x * math.cos(a) - z * math.sin(a), y, x * math.sin(a) + z * math.cos(a) + hf])


def _faired_member(p_in, p_out, chord, thick, y_cut, burial=40.0):
    """D-60: a suspension member in its fairing, a symmetric NACA section normal to the load line
    (Art. 3.14.1, 10.3.6), chord flow-aligned, centroid on the load line; trimmed inside the drum."""
    t = p_out - p_in
    length = float(np.linalg.norm(t))
    t = t / length
    u = np.array([1.0, 0.0, 0.0]) - t[0] * t
    u /= np.linalg.norm(u)
    v = np.cross(t, u)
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
    yo = dim("tyre_outer_y")
    rd, ld_f, ld_r, ov = dim("drum")
    drums, members = [], []
    for key, xc, width, ld in (("susp_front", 0.0, dim("tyre_width_front"), ld_f),
                               ("susp_rear", dim("wheelbase"), dim("tyre_width_rear"), ld_r)):
        y_in = yo - width
        yc = yo - width / 2
        drum = Manifold.cylinder(ld + ov, rd, rd, SEG).rotate([90, 0, 0]).translate([xc, y_in + ov, zc])
        drums.append(drum)
        for name, pin, pout, chord, thick in dim(key):
            a = _body_to_ground((pin[0] + nudge, pin[1], pin[2]), alpha_deg, p["front_ride_height"])
            b = np.array([xc + pout[0], yc + pout[1], zc + pout[2]])
            y_cut = y_in - 15.0
            s = (y_cut - a[1]) / (b[1] - a[1])
            c = a + s * (b - a)
            t = (b - a) / np.linalg.norm(b - a)
            u = np.array([1.0, 0.0, 0.0]) - t[0] * t
            u /= np.linalg.norm(u)
            v = np.cross(t, u)
            k = dim("susp_section_centroid")
            for e in (c - k * chord * u, c + (1 - k) * chord * u, c + 0.5 * thick * v, c - 0.5 * thick * v):
                if math.hypot(e[0] - xc, e[2] - zc) > rd - 5.0:
                    raise ValueError(f"{key}.{name} leaves the drum at the cut plane")
            members.append((f"{key}.{name}", _faired_member(a, b, chord, thick, y_cut, dim("susp_burial"))))
    return drums, members


# ------------------------------------------------------------------------- assembly ---
def _pinches_at_float32(solid):
    """True if two distinct vertices of the solid coincide once written as 32-bit floats (STL)."""
    v = np.asarray(solid.to_mesh().vert_properties)[:, :3].astype(np.float32)
    return len(np.unique(v, axis=0)) < len(v)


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


def build_car(params=None, half=True, detail=False):
    """Return {'body': Manifold, 'wheel_front': Manifold, 'wheel_rear': Manifold} in metres.
    detail=True also returns the revision-B pieces the H0.3 check looks at separately."""
    p = dict(NOMINAL)
    if params:
        p.update(params)
    check_params(p)
    body = body_loft() + sidepods() + floor_solid(p["diffuser_exit_height"])
    body = body + front_wing(p["fw_flap_angle"]) + rear_wing(p["rw_flap_angle"])
    rev_b = _dims.SHAPE_REVISION == "B"
    if rev_b:
        body = body + airbox() + rw_beam() + mirrors()
    body = body - tunnel_cavity(p["diffuser_exit_height"])
    if rev_b:
        body = body - cockpit_cut() - airbox_inlet()
        body = body + helmet() + halo()

    # Ride height: rigid pitch of the sprung body about the front axle, then lift (D-20, D-21).
    hf, hr = p["front_ride_height"], p["rear_ride_height"]
    alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
    body = body.rotate([0, -alpha, 0]).translate([0, 0, hf])   # rotate about y: rear goes up
    extra = {}
    if rev_b:
        bare = body
        for nudge in dim("susp_nudge"):
            drums, members = corner_parts(p, alpha, nudge)
            corners = Manifold.batch_boolean(drums + [m for _, m in members], OpType.Add)
            body = bare + (corners if half else _mirror_pair(corners))
            if not _pinches_at_float32(body.scale([1e-3, 1e-3, 1e-3])):
                break
        else:
            raise ValueError("every nudge gives a surface that pinches at STL precision")
        if detail:
            extra = {"_bare_body": bare, "_drums": drums, "_members": members, "_nudge": nudge}

    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    yo = dim("tyre_outer_y")
    wf = wheel(dim("tyre_width_front"), 0.0, yo - dim("tyre_width_front")).translate([0, 0, zc])
    wr = wheel(dim("tyre_width_rear"), dim("wheelbase"), yo - dim("tyre_width_rear")).translate([0, 0, zc])

    if half:
        body = body.trim_by_plane([0, 1, 0], dim("half_car_trim_y"))
    else:
        wf = wf + wf.mirror([0, 1, 0])
        wr = wr + wr.mirror([0, 1, 0])
    parts = {"body": body, "wheel_front": wf, "wheel_rear": wr}
    out = {k: v.scale([1e-3, 1e-3, 1e-3]) for k, v in parts.items()}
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
