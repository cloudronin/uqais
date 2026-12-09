# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Preflight R2c (D-103): Art. 3.9.1 on the front-wing profiles, clause by clause, from the text.

a sections <= 4; c gap 5-15 mm; e TE of every section but the rearmost hidden from above; g lower-surface
slope > 0 within 40 mm of the TE; h upper-to-lower distance within 40 mm of the TE <= 8 mm outboard of
Y 500, 15 mm inboard; i first two sections >= 25 mm thick in Z inboard of Y 300; j surface normal within
25 deg of the vertical plane normal to RS-FW-SECTION (App. 1 §26); k TE in plan one tangent-continuous
curve, radius >= 200 mm; l RS-FW-PROFILES (App. 1 §24.1) hidden from below. Clauses b, d and f were
checked once by hand on the D-103 wing (gate report) and are not repeated here.
Sections are cut every `step` mm of Y; the check is approximate at that spacing."""
import numpy as np

from .dims import dim
from .geometry import front_wing

S_DIR = np.array([375.0, 975.0, 0.0]); S_DIR /= np.linalg.norm(S_DIR)       # RS-FW-SECTION (A1-26.1) line in plan
RS_FW_PROFILES = [(-1320, 0), (-990, 900), (-525, 900), (-525, 800)]       # A1-24.1, (XF, Y), at Z 400


def sections_at(r, lo, y):
    z = y if lo[2] <= y <= lo[5] else -y
    P = [np.asarray(p) for p in r.slice(z).to_polygons() if len(p) > 2]
    P = [np.column_stack([p[:, 0], -p[:, 1]]) for p in P]
    return sorted(P, key=lambda p: p[:, 0].min())


def split(P):
    """Upper and lower surface polylines from LE (min x) to TE (max x)."""
    i0, i1 = int(np.argmin(P[:, 0])), int(np.argmax(P[:, 0]))
    n = len(P)
    a = [P[(i0 + k) % n] for k in range((i1 - i0) % n + 1)]
    b = [P[(i0 - k) % n] for k in range((i0 - i1) % n + 1)]
    a, b = np.array(a), np.array(b)
    return (a, b) if a[:, 1].mean() > b[:, 1].mean() else (b, a)


def seg_dist(p, L):
    d = np.inf
    for q0, q1 in zip(L[:-1], L[1:]):
        v = q1 - q0; t = np.clip(((p - q0) @ v) / max(v @ v, 1e-12), 0, 1)
        d = min(d, np.linalg.norm(p - (q0 + t * v)))
    return d


def zthick(P):
    up, lo_ = split(P); best = 0.0
    for x in np.linspace(P[:, 0].min(), P[:, 0].max(), 300)[1:-1]:
        best = max(best, np.interp(x, up[:, 0], up[:, 1]) - np.interp(x, lo_[:, 0], lo_[:, 1]))
    return best


def dense(P, n=10):
    Q = np.vstack([P, P[:1]])
    return np.vstack([a + (b - a) * t for a, b in zip(Q[:-1], Q[1:]) for t in np.linspace(0, 1, n, endpoint=False)])


def check(flap, step=25.0):
    """Clause -> list of failures, and the clause-j summary. With D-103 the Y 900 ends are carried
    into the tip fill (A1-21.15), so their caps are not exposed profile surface."""
    ys = np.arange(5.0, 900.0, step)
    covered_caps = bool(dim("fw391"))
    w = front_wing(flap, profiles_only=True)
    r = w.rotate([90, 0, 0]); lo = r.bounding_box()
    fails = {k: [] for k in "acegihjkl"}
    te = {}
    for y in ys:
        S = sections_at(r, lo, y)
        if not S:
            continue
        if len(S) > 4: fails["a"].append((y, len(S)))
        for k in range(len(S) - 1):
            g = np.sqrt(((dense(S[k])[:, None] - dense(S[k + 1])[None]) ** 2).sum(-1)).min()
            if not 5.0 <= g <= 15.0: fails["c"].append((y, k, round(g, 1)))
        rear = max(range(len(S)), key=lambda k: S[k][:, 0].max())
        for k, P in enumerate(S):
            up, lw = split(P); t = P[np.argmax(P[:, 0])]
            te.setdefault(k, []).append((y, t[0]))
            if k != rear:   # e: hidden from above by another section
                hid = any(Q[:, 0].min() <= t[0] <= Q[:, 0].max() and np.interp(t[0], *split(Q)[0][:, :2].T) > t[1] for j, Q in enumerate(S) if j != k)
                if not hid: fails["e"].append((y, k))
            near = lambda L: L[np.linalg.norm(L - t, axis=1) <= 40.0]
            ln = near(lw)
            if len(ln) > 1 and (np.diff(ln[:, 1]) / np.where(np.abs(np.diff(ln[:, 0])) < 1e-9, 1e-9, np.diff(ln[:, 0])) <= 0).any():
                fails["g"].append((y, k))
            un = near(up); lim = 8.0 if y > 500 else 15.0
            dmax = max((seg_dist(p, lw) for p in un), default=0.0)
            if dmax > lim + 0.05: fails["h"].append((y, k, round(dmax, 1)))
        if y < 300:
            for k in range(min(2, len(S))):
                if zthick(S[k]) < 25.0: fails["i"].append((y, k, round(zthick(S[k]), 1)))
        # l: RS-FW-PROFILES chord needed at this Y, covered by the union of section x-ranges?
        xa = -1320 + 330 * y / 900
        xd = -525.0 if y >= 800 else -1320 + 795 * y / 800
        need = np.linspace(xa, xd, 60)
        cov = np.zeros_like(need, bool)
        for P in S: cov |= (need >= P[:, 0].min()) & (need <= P[:, 0].max())
        if not cov.all(): fails["l"].append((y, round(need[~cov].min()), round(need[~cov].max())))
    # k: TE curve per section index: radius from 3 consecutive stations (mirror for the centre)
    for k, pts in te.items():
        pts = np.array(pts)
        full = np.vstack([pts[::-1] * [-1, 1], pts])
        for p0, p1, p2 in zip(full[:-2], full[1:-1], full[2:]):
            a_, b_, c_ = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1), np.linalg.norm(p2 - p0)
            u_, w_ = p1 - p0, p2 - p0; area = abs(u_[0] * w_[1] - u_[1] * w_[0]) / 2
            if area > 1e-6 and a_ * b_ * c_ / (4 * area) < 200.0:
                fails["k"].append((k, round(p1[0]), round(p1[1])))
    # j: normals of the profile triangles against the vertical plane normal to RS-FW-SECTION
    m = w.to_mesh(); v = np.asarray(m.vert_properties)[:, :3]; t = np.asarray(m.tri_verts)
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); A = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    yc = v[t].mean(1)[:, 1]
    s = np.where(yc[:, None] >= 0, S_DIR, S_DIR * [1, -1, 1])
    ang = np.degrees(np.arcsin(np.clip(np.abs((n * s).sum(1)), 0, 1)))
    cap = (np.abs(yc) > 899.0) & (np.abs(n[:, 1]) > 0.99)   # Y 900 ends, carried into the tip fill (D-103)
    bad = (ang > 25.0) & ~(cap & covered_caps)
    if A[bad].sum() > 0:
        fails["j"].append(round(float(A[bad].sum())))
    j = {"area_mm2_over_25deg": round(float(A[bad].sum())), "max_deg": round(float(ang.max()), 1),
         "where_y": sorted({int(round(abs(y) / 50) * 50) for y in yc[bad]})}
    return fails, j


def fw_sections_ok(flap):
    """R2c: (ok, {clause: number of failures}) for the wing at this flap angle."""
    f, _ = check(flap)
    n = {k: len(v) for k, v in f.items() if v}
    return not n, n
