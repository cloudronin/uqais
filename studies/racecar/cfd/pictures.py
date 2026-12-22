# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Three pictures of a finished case, drawn from its kept dataset files only.

1. surface.png    pressure coefficient Cp on the car surface (3/4 view from above, and side)
2. underfloor.png Cp on the surfaces seen from below (the floor, tunnels and diffuser)
3. wake.png       total-pressure coefficient Cp0 on the plane x = 4.5 m behind the rear axle,
                  and on the symmetry plane

Cp = p / (U^2 / 2) with kinematic p; Cp0 = p_total / (U^2 / 2). Half car, mirrored for display.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

from cfd.speed import U_INF, case_speed  # noqa: E402


def _polys(points, sizes, conn):
    offs = np.concatenate([[0], np.cumsum(sizes)])
    return [points[conn[offs[i]:offs[i + 1]]] for i in range(len(sizes))]


def _mirror(polys, vals):
    m = [p * [1, -1, 1] for p in polys]
    return polys + m, np.concatenate([vals, vals])


def _label(fig, s):
    f = s["forces"]["all"]
    fig.text(0.01, 0.01, f"{s['case_id']}: downforce {f['downforce_N']:.0f} N, drag {f['drag_N']:.0f} N "
             f"(full car, {s.get('freestream_speed', U_INF):.0f} m/s; CLA {f['CLA_m2']:.2f} m², CDA {f['CDA_m2']:.2f} m²). "
             "Measured by this CFD; not a claim about any real car.", fontsize=8)


def surface(data_dir, out):
    s = json.loads((data_dir / "summary.json").read_text())
    d = np.load(data_dir / "surface.npz")
    polys = _polys(d["points"], d["face_sizes"], d["face_conn"])
    cp = d["p"] / (0.5 * case_speed(data_dir)**2)
    polys, cp = _mirror(polys, cp)
    norm = matplotlib.colors.Normalize(-2.0, 1.0)
    cmap = plt.get_cmap("RdBu_r")
    fig = plt.figure(figsize=(14, 7.5))
    for i, (title, elev, azim) in enumerate([("3/4 view from above", 25, -130), ("side", 0, -90)]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        pc = Poly3DCollection(polys, facecolors=cmap(norm(cp)), edgecolors="none")
        ax.add_collection3d(pc)
        ax.set_xlim(-1.5, 4.5); ax.set_ylim(-1.1, 1.1); ax.set_zlim(-0.05, 1.1)
        ax.set_box_aspect((6, 2.2, 1.15))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(title)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    fig.colorbar(sm, ax=fig.axes, shrink=0.5, label="Cp (surface pressure coefficient)")
    _label(fig, s)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def underfloor(data_dir, out):
    s = json.loads((data_dir / "summary.json").read_text())
    d = np.load(data_dir / "surface.npz")
    polys = _polys(d["points"], d["face_sizes"], d["face_conn"])
    cp = d["p"] / (0.5 * case_speed(data_dir)**2)
    # keep faces on the underside of the solid and low on the car. OpenFOAM patch normals point
    # out of the fluid, i.e. into the solid, so an underside face has a normal pointing UP.
    keep = []
    for i, p in enumerate(polys):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if n[2] > 0 and p[:, 2].mean() < 0.45:
            keep.append(i)
    polys = [polys[i] for i in keep]
    cp = cp[keep]
    polys, cp = _mirror(polys, cp)
    order = np.argsort([-p[:, 2].mean() for p in polys])  # draw high faces first, low faces on top (as seen from below)
    norm = matplotlib.colors.Normalize(-3.0, 1.0)
    fig, ax = plt.subplots(figsize=(14, 6))
    pc = PolyCollection([polys[i][:, :2] for i in order], array=cp[order], cmap="RdBu_r", norm=norm,
                        edgecolors="none")
    ax.add_collection(pc)
    ax.set_xlim(-1.5, 4.5); ax.set_ylim(-1.05, 1.05); ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.set_xlabel("x (m), flow left to right; front axle at 0, rear axle at 3.6")
    ax.set_ylabel("y (m), seen from below")
    ax.set_title("Underfloor: surface pressure coefficient seen from below")
    fig.colorbar(pc, ax=ax, label="Cp", shrink=0.8)
    _label(fig, s)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def _plane(pl, name, q):
    pts = pl[f"{name}/points"]
    polys = _polys(pts, pl[f"{name}/face_sizes"], pl[f"{name}/face_conn"])
    key = f"{name}/pTotal" if f"{name}/pTotal" in pl.files else f"{name}/point_pTotal"
    return polys, pl[key] / q, key.endswith("point_pTotal")


def wake(data_dir, out):
    s = json.loads((data_dir / "summary.json").read_text())
    pl = np.load(data_dir / "planes.npz")
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1, 2.2]})
    norm = matplotlib.colors.Normalize(0.0, 1.05)
    for ax, (name, ix, iy, title) in zip(axes, [("wake_x45", 1, 2, "Wake at x = 4.5 m (just behind the car), looking forward"),
                                                ("sym_y0", 0, 2, "Symmetry plane y = 0")]):
        polys, val, on_points = _plane(pl, name, 0.5 * case_speed(data_dir)**2)
        if on_points:
            sizes = pl[f"{name}/face_sizes"]
            conn = pl[f"{name}/face_conn"]
            offs = np.concatenate([[0], np.cumsum(sizes)])
            val = np.array([val[conn[offs[i]:offs[i + 1]]].mean() for i in range(len(sizes))])
        xy = [p[:, [ix, iy]] for p in polys]
        if name == "wake_x45":
            xy = xy + [p * [-1, 1] for p in xy]
            val = np.concatenate([val, val])
        pc = PolyCollection(xy, array=val, cmap="viridis", norm=norm, edgecolors="none")
        ax.add_collection(pc)
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=10)
    fig.colorbar(pc, ax=axes, label="Cp0 (total-pressure coefficient; 1 = undisturbed air)", shrink=0.8)
    _label(fig, s)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def all_pictures(data_dir, out_dir):
    data_dir, out_dir = Path(data_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / "surface.png", out_dir / "underfloor.png", out_dir / "wake.png"]
    surface(data_dir, paths[0])
    underfloor(data_dir, paths[1])
    wake(data_dir, paths[2])
    return paths


if __name__ == "__main__":
    print(all_pictures(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]))
