# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The field map (D-108): match any point on a case's car surface to a point on the reference car
(revision D, nominal parameters), so surface fields from different shapes can be compared point
for point. How it is judged, and what it found: ../field-map.md.

The map uses the script's own motion of each piece and no fitting:
  body        the sprung body: one rigid motion, pitch about the front axle then lift (D-20, D-21)
  front wing  main plane and endplates: the body's motion plus the sub-millimetre nudge (D-60)
  front flap  each span station's section turned about its own leading edge (D-103)
  rear flap   the section turned about its leading edge
  fixed       wheels and brake drums: they do not move
  members     the 12 suspension members: same fraction along the member, same place on the section

Usage (from studies/racecar):
    python -m cfd.field_map check out.json [--only 0:8] [--jobs 4]   # the checks of field-map.md on generated shapes
    python -m cfd.field_map check-case <dataset_dir> [...]           # check J3 on solved cases (surface.npz)

In code:
    ref = Shape()                       # the reference car
    case = Shape(params)                # any case
    _, lab, on, _ = case.locate(points) # which piece each point lies on, and the point on the script's surface
    x_ref = carry(on, lab, case, ref)   # the same points on the reference car
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from carscript import dims as _dims
from carscript import geometry as g
from carscript.dims import NOMINAL, dim

# A point is "on the surface" within this distance (m). A numerical setting, not a pass limit:
# field-map.md repeats every share at a tenth and at ten times this value.
ON_SURFACE = 1e-4
# Two built copies of one piece agree to about the rounding of 32-bit millimetre coordinates.
SAME_SURFACE = 5e-6
LABELS = ("body", "front wing", "front flap", "rear flap", "fixed")
BODY, FRONT_WING, FRONT_FLAP, REAR_FLAP, FIXED, MEMBER0 = 0, 1, 2, 3, 4, 5


# ------------------------------------------------------------- exact distance to triangles ---
def _triangles(man):
    """(T, 3, 3) corner coordinates of a solid's surface triangles, outward winding."""
    m = man.to_mesh64() if hasattr(man, "to_mesh64") else man.to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3][np.asarray(m.tri_verts)]


def _bisect(tri, owner, max_edge):
    """Split triangles across their longest edge until none is longer than max_edge."""
    done_t, done_o = [], []
    while len(tri):
        e = np.linalg.norm(tri[:, [1, 2, 0]] - tri, axis=2)
        big = e.max(1) > max_edge
        done_t.append(tri[~big])
        done_o.append(owner[~big])
        t, k, o = tri[big], e[big].argmax(1), owner[big]
        r = np.arange(len(t))
        v0, v1, v2 = t[r, k], t[r, (k + 1) % 3], t[r, (k + 2) % 3]
        mid = 0.5 * (v0 + v1)
        tri = np.concatenate([np.stack([v0, mid, v2], 1), np.stack([mid, v1, v2], 1)])
        owner = np.concatenate([o, o])
    return np.concatenate(done_t), np.concatenate(done_o)


def _closest_on_triangle(p, a, b, c):
    """Closest point of triangle (a, b, c) to p, row by row (Ericson, Real-Time Collision
    Detection, 5.1.5: the regions are tested in his order; later lines below take priority)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    with np.errstate(divide="ignore", invalid="ignore"):
        den = va + vb + vc
        q = a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None]                 # inside
        m = (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)                             # edge bc
        w = ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None]
        q = np.where(m[:, None], b + w * (c - b), q)
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)                                       # edge ac
        q = np.where(m[:, None], a + (d2 / (d2 - d6))[:, None] * ac, q)
        q = np.where(((d6 >= 0) & (d5 <= d6))[:, None], c, q)                       # corner c
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)                                       # edge ab
        q = np.where(m[:, None], a + (d1 / (d1 - d3))[:, None] * ab, q)
        q = np.where(((d3 >= 0) & (d4 <= d3))[:, None], b, q)                       # corner b
        q = np.where(((d1 <= 0) & (d2 <= 0))[:, None], a, q)                        # corner a
    return np.where(np.isfinite(q), q, a)


class Soup:
    """Triangles with an owner each, and the exact nearest point on them."""

    def __init__(self, tri, owner, max_edge=0.008):
        self.tri0, self.owner0 = tri, np.asarray(owner)
        self.tri, self.owner = _bisect(tri, self.owner0, max_edge)
        # any point of a split triangle is within two thirds of its longest edge of its centroid
        self.cover = max_edge * 2.0 / 3.0
        self.tree = cKDTree(self.tri.mean(1))
        n = np.cross(self.tri[:, 1] - self.tri[:, 0], self.tri[:, 2] - self.tri[:, 0])
        self.normal = n / np.maximum(np.linalg.norm(n, axis=1), 1e-300)[:, None]

    def nearest(self, pts, chunk=20000):
        """(distance, owner, nearest point, outward normal there) for each point. Exact: every split
        triangle whose centroid could belong to the nearest one is tested."""
        pts = np.asarray(pts, float)
        dist, which, near = np.empty(len(pts)), np.empty(len(pts), np.int64), np.empty((len(pts), 3))
        for s in range(0, len(pts), chunk):
            sl = slice(s, s + chunk)
            dist[sl], which[sl], near[sl] = self._nearest(pts[sl], 16)
        return dist, self.owner[which], near, self.normal[which]

    def within(self, pts, tol, chunk=20000):
        """Whether each point lies within tol of the triangles. Points whose nearest centroid is farther
        than tol + cover cannot, and are not looked at further."""
        pts = np.asarray(pts, float)
        out = self.tree.query(pts, distance_upper_bound=(tol + self.cover) * (1 + 1e-9))[0] < np.inf
        out[out] = self.nearest(pts[out], chunk)[0] <= tol
        return out

    def _nearest(self, p, k):
        k = min(k, len(self.tri))
        d, i = self.tree.query(p, k=k)
        d, i = d.reshape(len(p), k), i.reshape(len(p), k)
        # the triangle with the nearest centroid first: it bounds the distance, and only a triangle whose
        # centroid lies within that bound + cover can do better
        t = self.tri[i[:, 0]]
        near = _closest_on_triangle(p, t[:, 0], t[:, 1], t[:, 2])
        dist, own = np.linalg.norm(near - p, axis=1), i[:, 0].copy()
        r, c = np.nonzero(d[:, 1:] <= dist[:, None] + self.cover)
        if len(r):
            j = i[r, c + 1]
            t = self.tri[j]
            q = _closest_on_triangle(p[r], t[:, 0], t[:, 1], t[:, 2])
            dd = np.linalg.norm(q - p[r], axis=1)
            o = np.lexsort((c, dd, r))                       # per point: nearest first, then lowest column
            o = o[np.concatenate([[True], r[o][1:] != r[o][:-1]])]
            o = o[dd[o] < dist[r[o]]]
            dist[r[o]], own[r[o]], near[r[o]] = dd[o], j[o], q[o]
        # the nearest split triangle's centroid lies within (its distance + cover) of the point, and its
        # distance is at most the best found so far: if the k-th centroid is farther, none was missed
        more = (d[:, -1] < dist + self.cover) & (k < len(self.tri))
        if more.any():
            dist[more], own[more], near[more] = self._nearest(p[more], k * 4)
        return dist, own, near


# ---------------------------------------------------------------------------- the shape ---
def _rot_xz(x, z, a):
    """Turn (x, z) by angle a (rad), the sense of geometry.inverted_element and _body_to_ground."""
    c, s = np.cos(a), np.sin(a)
    return x * c - z * s, x * s + z * c


def front_flap_stations():
    """Span stations of the front wing loft (mm, y >= 0), as geometry._front_wing_391 sets them."""
    span = dim("fw_main_span_y")
    y_end = dim("fw_endplate_legal")[0] + 1.0
    ys = np.unique(np.concatenate([np.arange(-span, span + 0.1, 10.0), np.arange(-120.0, 120.1, 5.0), [-y_end, y_end]]))
    return ys[ys >= 0]


def front_flap_axis(flap_angle):
    """Per station (mm, rad): y, leading-edge x and z, and the flap's angle, read off the script's
    own flap sections (geometry._fw391_sections: outline point 0 is the trailing edge, point n-1
    the leading edge)."""
    span = dim("fw_main_span_y")
    rows = []
    for y in front_flap_stations():
        sec = g._fw391_sections(flap_angle, min(y, span))[1]
        le, te = sec[59], sec[0]   # naca4 n = 60
        rows.append((y, le[0] + g._fw391_shift(y), le[1], math.atan2(te[1] - le[1], te[0] - le[0])))
    return np.array(rows).T


def front_flap_solid(flap_angle):
    """The front flap alone, in the body's frame (mm): the flap loft of geometry._front_wing_391."""
    span = dim("fw_main_span_y")
    ys = front_flap_stations()
    ys = np.concatenate([-ys[:0:-1], ys])
    rings = []
    for y in ys:
        sec = g._fw391_sections(flap_angle, min(abs(y), span))[1]
        rings.append(np.column_stack([sec[:, 0] + g._fw391_shift(y), np.full(len(sec), y), sec[:, 1]]))
    return g._loft_y(rings)


def rear_flap_axis():
    """Leading edge (x, z; mm) of the rear flap, as geometry.rear_wing places it."""
    le = (dim("wheelbase") + dim("rw_main_le_xr"), dim("rw_main_le_z"))
    te_x, te_z = g.te_of(dim("rw_main_chord"), *le, dim("rw_main_angle_deg"))
    return te_x - dim("slot_overlap_x"), te_z + dim("slot_gap_z")


def rear_flap_solid(flap_angle):
    span = dim("rw_span_y")
    return g.extrude_y(g.inverted_element(dim("rw_flap_naca"), dim("rw_flap_chord"), *rear_flap_axis(), flap_angle), -span, span)


def member_frames(p, alpha_deg, nudge):
    """Per member, as geometry.corner_parts builds it (mm): inboard point, unit vectors along the
    chord, across it and along the load line, and the length."""
    r = dim("tyre_diameter") / 2
    zc = r - dim("tyre_squash")
    out = []
    for key, xc, width in (("susp_front", 0.0, dim("tyre_width_front")), ("susp_rear", dim("wheelbase"), dim("tyre_width_rear"))):
        yc = g.tyre_outer_y(key == "susp_front") - width / 2
        for name, pin, pout, _chord, _thick in dim(key):
            a = g._body_to_ground((pin[0] + nudge, pin[1], pin[2]), alpha_deg, p["front_ride_height"])
            b = np.array([xc + pout[0], yc + pout[1], zc + pout[2]])
            phi = 0.0
            if _dims.at_least("D"):
                inc = dim("susp_incidence_e" if _dims.has("E") else "susp_incidence_d")[f"{key}.{name}"]
                phi = g._phi_for_incidence(a, b, inc, alpha_deg)
            t, u, v = g._member_frame(a, b, phi)
            out.append((f"{key}.{name}", a, u, v, t, float(np.linalg.norm(b - a))))
    return out


class Shape:
    """One car shape: its surface in the CFD frame (metres, half car, y >= 0, above the ground),
    which piece each part of that surface belongs to, and each piece's motion."""

    def __init__(self, params=None, max_edge=0.008):
        if not (_dims.at_least("D") and dim("fw391")):
            raise ValueError("the field map is written for revision D onward with the D-103 front wing")
        p = dict(NOMINAL)
        p.update(params or {})
        self.params = p
        hf, hr = p["front_ride_height"], p["rear_ride_height"]
        self.hf = hf
        self.alpha_deg = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
        self.alpha = math.radians(self.alpha_deg)
        car = g.build_car(p, half=True, detail=True)
        self.nudge = car["_nudge"]
        self.members = member_frames(p, self.alpha_deg, self.nudge)
        self.labels = LABELS + tuple(n for n, *_ in self.members)
        self.ff_axis = front_flap_axis(p["fw_flap_angle"])
        self.ff_axis0 = front_flap_axis(NOMINAL["fw_flap_angle"])
        self.rf_turn = math.radians(p["rw_flap_angle"] - NOMINAL["rw_flap_angle"])

        place = lambda m: m.translate([self.nudge, 0, 0]).rotate([0, -self.alpha_deg, 0]).translate([0, 0, hf]).scale([1e-3] * 3)  # noqa: E731
        unnudged = lambda m: m.rotate([0, -self.alpha_deg, 0]).translate([0, 0, hf]).scale([1e-3] * 3)  # noqa: E731
        # the moving pieces alone, to tell which part of the built surface is whose (later entries win)
        pieces = [(FRONT_WING, place(g.front_wing(p["fw_flap_angle"]))),
                  (FRONT_FLAP, place(front_flap_solid(p["fw_flap_angle"]))),
                  (REAR_FLAP, unnudged(rear_flap_solid(p["rw_flap_angle"]))),
                  (FIXED, car["wheel_front"]), (FIXED, car["wheel_rear"])]
        pieces += [(FIXED, d) for d in car["_drums"]]
        pieces += [(MEMBER0 + i, m) for i, (_, m) in enumerate(car["_members"])]

        wet = (car["body"] + car["wheel_front"] + car["wheel_rear"]).trim_by_plane([0, 1, 0], 0.0).trim_by_plane([0, 0, 1], 0.0)
        tri = _triangles(wet)
        cap = (np.abs(tri[:, :, 1]).max(1) < 1e-9) | (np.abs(tri[:, :, 2]).max(1) < 1e-9)   # the cuts' own faces
        tri = tri[~cap]
        cen = tri.mean(1)
        owner = np.zeros(len(tri), np.int16)
        for lab, man in pieces:
            t = _triangles(man)
            lo, hi = t.reshape(-1, 3).min(0) - 1e-3, t.reshape(-1, 3).max(0) + 1e-3
            inside = np.all((cen >= lo) & (cen <= hi), axis=1)
            if inside.any():
                owner[np.flatnonzero(inside)[Soup(t, np.zeros(len(t), np.int16), 0.02).within(cen[inside], SAME_SURFACE)]] = lab
        self.surface = Soup(tri, owner, max_edge)

    # -- which piece, and where on the script's surface
    def locate(self, points):
        """(distance to the script's surface, piece label, nearest point on that surface, the
        surface's outward normal there)."""
        return self.surface.nearest(points)

    # -- the body's rigid motion (geometry._body_to_ground), metres
    def _to_body(self, x):
        bx, bz = _rot_xz(x[:, 0], x[:, 2] - self.hf * 1e-3, -self.alpha)
        return np.column_stack([bx, x[:, 1], bz])

    def _to_ground(self, b):
        gx, gz = _rot_xz(b[:, 0], b[:, 2], self.alpha)
        return np.column_stack([gx, b[:, 1], gz + self.hf * 1e-3])

    def _flap_turn(self, y_m):
        """Front flap at span y: leading edge (x, z; m) and the turn from the nominal flap (rad)."""
        y = np.abs(y_m) * 1e3
        ys, lx, lz, ang = self.ff_axis
        return (np.interp(y, ys, lx) * 1e-3, np.interp(y, ys, lz) * 1e-3,
                np.interp(y, ys, ang) - np.interp(y, ys, self.ff_axis0[3]))

    def material(self, points, labels):
        """Where each point sits on its piece, in coordinates that do not depend on the case."""
        x = np.asarray(points, float)
        m = x.copy()
        rigid = labels < FIXED
        b = self._to_body(x[rigid])
        lab = labels[rigid]
        b[lab != BODY, 0] -= self.nudge * 1e-3
        k = lab == FRONT_FLAP
        if k.any():
            lx, lz, turn = self._flap_turn(b[k, 1])
            dx, dz = _rot_xz(b[k, 0] - lx, b[k, 2] - lz, -turn)
            b[k, 0], b[k, 2] = lx + dx, lz + dz
        k = lab == REAR_FLAP
        if k.any():
            lx, lz = (v * 1e-3 for v in rear_flap_axis())
            dx, dz = _rot_xz(b[k, 0] - lx, b[k, 2] - lz, -self.rf_turn)
            b[k, 0], b[k, 2] = lx + dx, lz + dz
        m[rigid] = b
        for i, (_, a, u, v, t, length) in enumerate(self.members):
            k = labels == MEMBER0 + i
            if k.any():
                s = (x[k] * 1e3 - a) @ np.column_stack([u, v, t])
                s[:, 2] = np.where(s[:, 2] >= 0, s[:, 2] / length, s[:, 2])   # a fraction outside the body, mm buried
                m[k] = s
        return m

    def place(self, material, labels):
        """The inverse of material(): where those piece coordinates are on this shape."""
        m = np.asarray(material, float)
        x = m.copy()
        rigid = labels < FIXED
        b = m[rigid].copy()
        lab = labels[rigid]
        k = lab == FRONT_FLAP
        if k.any():
            lx, lz, turn = self._flap_turn(b[k, 1])
            dx, dz = _rot_xz(b[k, 0] - lx, b[k, 2] - lz, turn)
            b[k, 0], b[k, 2] = lx + dx, lz + dz
        k = lab == REAR_FLAP
        if k.any():
            lx, lz = (v * 1e-3 for v in rear_flap_axis())
            dx, dz = _rot_xz(b[k, 0] - lx, b[k, 2] - lz, self.rf_turn)
            b[k, 0], b[k, 2] = lx + dx, lz + dz
        b[lab != BODY, 0] += self.nudge * 1e-3
        x[rigid] = self._to_ground(b)
        for i, (_, a, u, v, t, length) in enumerate(self.members):
            k = labels == MEMBER0 + i
            if k.any():
                s = m[k].copy()
                s[:, 2] = np.where(s[:, 2] >= 0, s[:, 2] * length, s[:, 2])
                x[k] = (a + s @ np.column_stack([u, v, t]).T) * 1e-3
        return x

    def frames(self, material, labels):
        """(N, 3, 3) rotation of each point's piece, from its piece coordinates to the CFD frame.
        Vectors (wall shear stress) are carried with it: carry_vectors()."""
        m = np.asarray(material, float)
        r = np.tile(np.eye(3), (len(m), 1, 1))
        ang = np.full(len(m), self.alpha)
        k = labels == FRONT_FLAP
        if k.any():
            ang[k] += self._flap_turn(m[k, 1])[2]
        ang[labels == REAR_FLAP] += self.rf_turn
        rigid = labels < FIXED
        c, s = np.cos(ang[rigid]), np.sin(ang[rigid])
        z, o = np.zeros_like(c), np.ones_like(c)
        r[rigid] = np.stack([np.stack([c, z, -s], 1), np.stack([z, o, z], 1), np.stack([s, z, c], 1)], 1)
        for i, (_, _a, u, v, t, _l) in enumerate(self.members):
            r[labels == MEMBER0 + i] = np.column_stack([u, v, t])
        return r


def carry(points, labels, src, dst):
    """The points of shape src's surface, as they sit on shape dst."""
    return dst.place(src.material(points, labels), labels)


def carry_vectors(vectors, points, labels, src, dst):
    """Vectors at src's surface points (wall shear stress), turned with their piece onto dst."""
    m = src.material(points, labels)
    rs, rd = src.frames(m, labels), dst.frames(m, labels)
    return np.einsum("nij,nkj,nk->ni", rd, rs, np.asarray(vectors, float))


# ------------------------------------------------------- fields from one surface to another ---
def _nearest_same_piece(q, q_lab, src, src_lab, ok=None):
    """Index into src of the nearest src row on the same piece (-1: the piece has none)."""
    idx = np.full(len(q), -1)
    for lab in np.unique(q_lab):
        pick = np.flatnonzero((src_lab == lab) if ok is None else ((src_lab == lab) & ok))
        k = q_lab == lab
        if len(pick):
            idx[k] = pick[cKDTree(src[pick]).query(q[k])[1]]
    return idx


class Faces:
    """A surface mesh's faces on one shape: centres and area vectors, and for each face the piece
    it lies on, its point on the script's surface, and its unit normal pointing out of the car."""

    def __init__(self, shape, centres, area_vec):
        self.shape, self.centres, self.area_vec = shape, np.asarray(centres, float), np.asarray(area_vec, float)
        self.off, self.labels, self.on, n_script = shape.locate(self.centres)
        self.area = np.linalg.norm(self.area_vec, axis=1)
        self.normal = self.area_vec / np.maximum(self.area, 1e-300)[:, None]
        # a solved case's area vectors may point into the car: use the script's side for matching only
        if np.median((self.normal * n_script).sum(1)) < 0:
            self.normal = -self.normal
        self.size = float(np.sqrt(np.mean(self.area)))


class Link:
    """A case's faces tied to the reference faces. Values go from one to the other from the
    nearest face on the same piece and the same side: "nearest" counts the distance between the
    two points plus the difference of their unit normals times one face size, so the two sides
    of a thin part (a wing's trailing edge, a fairing) are not mixed."""

    def __init__(self, ref, case, sides=True, back=True):
        """back=False: only the way to the reference car is tied (to_reference); to_case is not
        available. Half the work, for cases whose fields are only ever read onto the reference car."""
        self.ref, self.case, self.back = ref, case, back
        # reference points on the case, and whether they are open there
        self.x = carry(ref.on, ref.labels, ref.shape, case.shape)
        self.d_fwd = case.shape.locate(self.x)[0]
        self.n_fwd = carry_vectors(ref.normal, ref.on, ref.labels, ref.shape, case.shape)
        if back:
            # the case's faces on the reference car, and whether the reference car has surface there
            self.xi = carry(case.on, case.labels, case.shape, ref.shape)
            self.d_back = ref.shape.locate(self.xi)[0]
            self.n_back = carry_vectors(case.normal, case.on, case.labels, case.shape, ref.shape)
        self.match(sides)

    def match(self, sides=True):
        """Pick each face's source face. sides=False: by distance alone."""
        ref, case = self.ref, self.case
        lam = ref.size if sides else 0.0
        self.from_case = _nearest_same_piece(np.hstack([self.x, lam * self.n_fwd]), ref.labels,
                                             np.hstack([case.centres, lam * case.normal]), case.labels)
        self.open = (self.d_fwd <= ON_SURFACE) & (self.from_case >= 0)
        if not self.back:
            return
        self.from_ref = _nearest_same_piece(np.hstack([self.xi, lam * self.n_back]), case.labels,
                                            np.hstack([ref.on, lam * ref.normal]), ref.labels, self.open)
        self.matched = (self.d_back <= ON_SURFACE) & (self.from_ref >= 0)

    def to_reference(self, values):
        """Per-face scalars of the case, at the reference faces. Where self.open is False the
        reference point is covered in this case and the value is only the nearest one."""
        v = np.asarray(values, float)
        return np.where(self.from_case >= 0, v[np.maximum(self.from_case, 0)], np.nan)

    def vectors_to_reference(self, vectors):
        """Per-face vectors of the case (wall shear stress), turned with their piece and given
        at the reference faces, in the reference car's frame."""
        c = self.case
        v = carry_vectors(vectors, c.on, c.labels, c.shape, self.ref.shape)
        return np.where((self.from_case >= 0)[:, None], v[np.maximum(self.from_case, 0)], np.nan)

    def vectors_to_case(self, ref_vectors):
        """Vectors held at the reference faces, in the reference car's frame (wall shear stress), on
        the case's faces: from the same face to_case reads, turned with its piece onto the case."""
        r, i = self.ref, np.maximum(self.from_ref, 0)
        v = carry_vectors(np.asarray(ref_vectors, float)[i], r.on[i], r.labels[i], r.shape, self.case.shape)
        return np.where((self.from_ref >= 0)[:, None], v, np.nan)

    def to_case(self, ref_values):
        """Scalars held at the reference faces, on the case's faces: from the nearest reference
        face that is open in this case. Where self.matched is False the case's face has no point
        on the reference car and the value is only the nearest one."""
        v = np.asarray(ref_values, float)
        return np.where(self.from_ref >= 0, v[np.maximum(self.from_ref, 0)], np.nan)


# -------------------------------------------------------------------- faces to check with ---
def grid_faces(shape, h, seed=0, shift=0.0):
    """Cut the shape's surface into faces by a grid of size h fixed to the ground: one face per
    grid cell and side (the six main directions of the normal). A stand-in for a solved case's
    surface mesh, whose faces also follow a ground-fixed grid and so differ from case to case.
    shift moves the grid (m), to cut the same shape a second, different way."""
    rng = np.random.default_rng(seed)
    tri = shape.surface.tri0
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    keep = area > 0
    tri, n, area = tri[keep], n[keep] / (2 * area[keep, None]), area[keep]
    cnt = np.maximum(1, np.ceil(area / (h / 4) ** 2).astype(int))
    idx = np.repeat(np.arange(len(tri)), cnt)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    s = np.sqrt(r1)
    pts = (1 - s)[:, None] * tri[idx, 0] + (s * (1 - r2))[:, None] * tri[idx, 1] + (s * r2)[:, None] * tri[idx, 2]
    w = (area / cnt)[idx]
    side = np.abs(n).argmax(1) * 2 + (n[np.arange(len(n)), np.abs(n).argmax(1)] > 0)
    cell = np.floor((pts + shift) / h).astype(np.int64) + 2 ** 15
    key = ((cell[:, 0] << 34) | (cell[:, 1] << 18) | (cell[:, 2] << 3)) + side[idx]
    _, inv = np.unique(key, return_inverse=True)
    wsum = np.bincount(inv, w)
    cen = np.column_stack([np.bincount(inv, w * pts[:, k]) for k in range(3)]) / wsum[:, None]
    av = np.column_stack([np.bincount(inv, w * n[idx, k]) for k in range(3)])
    return Faces(shape, cen, av)


def npz_faces(shape, dataset_dir):
    """A solved case's saved surface (surface.npz) as Faces, with its fields. The averaged fields
    are used when the case saved them."""
    from cfd.breakdown import face_geometry

    d = dict(np.load(Path(dataset_dir) / "surface.npz"))
    av, cen = face_geometry(d["points"].astype(float), d["face_sizes"], d["face_conn"])
    mean = "pMean" in d and "wallShearStressMean" in d
    fields = {"p": d["pMean"] if mean else d["p"], "wallShearStress": d["wallShearStressMean"] if mean else d["wallShearStress"]}
    return Faces(shape, cen, av), fields, mean


# ------------------------------------------------------------------------------ the checks ---
def sphere_rule(faces):
    return 1.0 - 2.25 * (1.0 - faces.normal[:, 0] ** 2)


def waves(faces):
    return np.sin(2 * np.pi * faces.centres[:, 0] / 0.30) * np.cos(2 * np.pi * faces.centres[:, 2] / 0.20)


def two_sides(faces):
    """Added after the first results (field-map.md, part 2): +1 on faces that look up, -1 on faces
    that look down, as a wing's two sides carry very different pressures."""
    return faces.normal[:, 2]


MADE_UP = {"sphere rule": sphere_rule, "waves in space": waves, "two sides": two_sides}


def _by_piece(shape, labels, weight, flag):
    out = {}
    for lab in np.unique(labels[flag]):
        name = shape.labels[lab] if lab < MEMBER0 else "suspension members"
        out[name] = out.get(name, 0.0) + float(weight[flag & (labels == lab)].sum())
    return out


def check_pair(ref, case, fields):
    """Checks J1 to J3 of field-map.md for one case against the reference faces.
    fields: {name: per-face pressure coefficient on the case}."""
    k = Link(ref, case)
    back = carry(k.x, ref.labels, case.shape, ref.shape)
    d_fwd, d_back = k.d_fwd, k.d_back
    a_ref, a_case = ref.area.sum(), case.area.sum()
    out = {"params": case.shape.params, "nudge_mm": case.shape.nudge, "faces": len(case.centres),
           "area_m2": float(a_case),
           "J1_there_and_back_max_m": float(np.abs(back - ref.on).max()),
           "J2_on_surface_max_m": float(d_fwd[d_fwd <= ON_SURFACE].max()),
           "J2_on_surface_p999_m": float(np.quantile(d_fwd[d_fwd <= ON_SURFACE], 0.999)),
           "J2_distance_counts": {f"up to {e:g} m": int((d_fwd <= e).sum()) for e in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2, np.inf)},
           "J2_reference_area_covered": {f"{e:g}": float(ref.area[d_fwd > e].sum() / a_ref) for e in (1e-5, 1e-4, 1e-3)},
           "J2_case_area_unmatched": {f"{e:g}": float(case.area[d_back > e].sum() / a_case) for e in (1e-5, 1e-4, 1e-3)},
           "J2_covered_by_piece_m2": _by_piece(ref.shape, ref.labels, ref.area, d_fwd > ON_SURFACE),
           "J2_unmatched_by_piece_m2": _by_piece(case.shape, case.labels, case.area, d_back > ON_SURFACE),
           "J3": {}}
    for rule, sides in (("same side", True), ("distance alone", False)):
        k.match(sides)
        for name, cp in fields.items():
            again = k.to_case(k.to_reference(cp))
            diff = np.nan_to_num(again - cp)
            # full car: twice the half; x is drag, z is lift, per unit dynamic pressure (m2)
            direct = 2 * (cp[:, None] * case.area_vec).sum(0)
            change = 2 * (diff[:, None] * case.area_vec).sum(0)
            res = {"CDA_direct_m2": float(direct[0]), "CLA_direct_m2": float(direct[2]),
                   "CDA_change_m2": float(change[0]), "CLA_change_m2": float(change[2]),
                   "cp_rms_change": float(np.sqrt((case.area * diff**2).sum() / a_case)),
                   "faces_without_a_value": int(np.isnan(again).sum())}
            if sides:
                res["CLA_change_by_piece_m2"] = _by_piece(case.shape, case.labels, 2 * diff * case.area_vec[:, 2],
                                                          np.ones(len(diff), bool))
            out["J3"][name if sides else f"{name} (distance alone)"] = res
    k.match(True)
    return out


def check_shapes():
    """The shapes field-map.md fixed before the map was built: the reference car, the first 40
    planned cases in run order, and 24 corners."""
    here = Path(__file__).resolve().parents[1]
    rows = list(csv.DictReader(open(here / "design.csv")))[:40]
    shapes = [("reference", dict(NOMINAL))]      # cut by a grid moved half a cell: _check_one
    shapes += [(r["case_id"], {k: float(r[k]) for k in NOMINAL}) for r in rows]
    for hf in (15.0, 25.0, 55.0):
        for hr in (60.0, 130.0):
            for ff in (12.0, 22.0):
                for rf in (20.0, 50.0):
                    shapes.append((f"corner_f{hf:g}_r{hr:g}_fw{ff:g}_rw{rf:g}",
                                   dict(NOMINAL, front_ride_height=hf, rear_ride_height=hr, fw_flap_angle=ff, rw_flap_angle=rf)))
    return shapes


GRID_H = 0.0063   # m; set once so the reference car gets about 341,844 faces (field-map.md, J3)


_REF = None


def _check_one(job):
    name, params, h = job
    # the reference car onto itself is cut by a grid moved half a cell: with the same grid the two
    # sets of faces would be the same and the check would show nothing
    case = grid_faces(Shape(params), h, seed=1 + sum(map(ord, name)), shift=h / 2 if name == "reference" else 0.0)
    res = check_pair(_REF, case, {n: f(case) for n, f in MADE_UP.items()})
    res["case"] = name
    return res


def run_check(out, only=None, jobs=1, h=GRID_H):
    global _REF
    shapes = check_shapes()
    if only:
        lo, hi = (int(v) if v else None for v in only.split(":"))
        shapes = shapes[lo:hi]
    _REF = grid_faces(Shape(), h, seed=0)       # built once; the worker processes share it
    work = [(n, p, h) for n, p in shapes]
    if jobs > 1:
        from multiprocessing import get_context
        with get_context("fork").Pool(jobs, maxtasksperchild=1) as pool:
            res = pool.map(_check_one, work, chunksize=1)
    else:
        res = [_check_one(w) for w in work]
    Path(out).write_text(json.dumps({"grid_h_m": h, "on_surface_m": ON_SURFACE, "faces_on_reference": len(_REF.centres),
                                     "results": res}, indent=1))
    return res


def check_case(dataset_dir, ref_dir=None):
    """Check J3 on a solved case: its own pressure, carried to the reference car and back.
    The reference faces are the reference case's saved surface when ref_dir is given, else a grid cut."""
    from cfd.case import RHO
    from cfd.speed import case_speed

    meta = json.loads((Path(dataset_dir) / "summary.json").read_text())
    case, f, mean = npz_faces(Shape(meta["params"]), dataset_dir)
    ref = npz_faces(Shape(), ref_dir)[0] if ref_dir else grid_faces(Shape(), GRID_H)
    q = 0.5 * case_speed(dataset_dir) ** 2          # p is kinematic: divide by U^2 / 2 for cp
    res = check_pair(ref, case, {"solved pressure": f["p"] / q})
    res["case"], res["fields"], res["rho"] = str(dataset_dir), "mean" if mean else "last iteration", RHO
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "check":
        opt = dict(zip(a[2::2], a[3::2]))
        for r in run_check(a[1], opt.get("--only"), int(opt.get("--jobs", 1))):
            j = r["J3"]
            print(f"{r['case']:28s} covered {100 * r['J2_reference_area_covered']['0.0001']:.3f} %  "
                  f"unmatched {100 * r['J2_case_area_unmatched']['0.0001']:.3f} %  "
                  + "  ".join(f"{k}: dCLA {v['CLA_change_m2']:+.4f} dCDA {v['CDA_change_m2']:+.4f}" for k, v in j.items()))
    elif a and a[0] == "check-case":
        opt = [x for x in a[1:] if not x.startswith("--ref=")]
        ref_dir = next((x[6:] for x in a[1:] if x.startswith("--ref=")), None)
        print(json.dumps([check_case(d, ref_dir) for d in opt], indent=1))
    else:
        print(__doc__)
