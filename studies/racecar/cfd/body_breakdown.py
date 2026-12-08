# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The top of the body: where its lift sits, by part, along the car and in plan.

Usage (from studies/racecar):
    python -m cfd.body_breakdown <dataset_dir>[@REV] [...] [--out DIR]

For each case: the step-3 part labels (cfd/parts_breakdown.py), then for the top-of-body parts
(everything that is not a wing, the floor, its tunnels or a tyre) the net, up-facing, down-facing
and side downforce, in 0.25 m bins of X, and the largest lift tiles in plan (0.25 m x 0.10 m).
With --out it also draws body_top.png: Cp seen from above, and the lift per unit plan area of the
top-of-body parts seen from above and from below. Averaged fields (pMean) are used when the case
has them. Full car, newtons, downforce positive (a negative number is lift)."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from carscript import dims as _dims
from cfd.breakdown import face_geometry
from cfd.case import RHO, U_INF
from cfd.parts_breakdown import parts, sample

BODY = ("nose+chassis (body loft)", "sidepods", "airbox / engine cover", "mirrors", "helmet", "halo",
        "cockpit opening (cut)", "airbox inlet (cut)", "brake drums", "front suspension", "rear suspension")
XB = np.round(np.arange(-1.5, 4.76, 0.25), 2)   # the whole car: nose tip at -1.2, tail at 4.3
Q = 0.5 * U_INF**2


def label(case, rev=None, built={}):
    """rev: the case's shape revision; else summary.json's; else the current one."""
    sj = Path(case) / "summary.json"
    rev = rev or (json.loads(sj.read_text()).get("shape_revision") if sj.exists() else None)
    _dims.SHAPE_REVISION = rev or _dims.SHAPE_REVISION
    if _dims.SHAPE_REVISION not in built:
        P = parts()
        names = list(P)
        pts, lab = [], []
        for i, k in enumerate(names):
            s = sample(P[k])
            pts.append(s)
            lab.append(np.full(len(s), i))
        built[_dims.SHAPE_REVISION] = (names, cKDTree(np.vstack(pts)), np.concatenate(lab))
    names, tree, lab = built[_dims.SHAPE_REVISION]
    d = dict(np.load(Path(case) / "surface.npz"))
    mean = "pMean" in d and "wallShearStressMean" in d
    p = d["pMean"] if mean else d["p"]
    tau = d["wallShearStressMean"] if mean else d["wallShearStress"]
    av, c = face_geometry(d["points"].astype(float), d["face_sizes"], d["face_conn"])
    area = np.linalg.norm(av, axis=1)
    f = (p[:, None] * av - tau * area[:, None]) * RHO * 2
    dist, j = tree.query(c)
    L = np.array(names + ["tyres"], dtype=object)[np.where(dist < 0.03, lab[j], len(names))]
    x, y, z = c.T
    tyre = ((np.abs(x) < 0.37) | (np.abs(x - 3.6) < 0.37)) & (y > 0.53) & (z < 0.73) & (dist > 0.004)
    L[tyre] = "tyres"
    return {"d": d, "p": p, "av": av, "c": c, "area": area, "f": f, "L": L, "nz": -av[:, 2] / area,
            "mean": mean, "rev": _dims.SHAPE_REVISION}


def tables(r):
    f, L, nz, c = r["f"], r["L"], r["nz"], r["c"]
    df = -f[:, 2]
    out = {"revision": r["rev"], "fields": "mean" if r["mean"] else "last iteration", "parts": {}, "x_edges": XB.tolist()}
    body = np.isin(L, BODY)
    for k in BODY + ("_top_of_body",):
        m = body if k == "_top_of_body" else (L == k)
        out["parts"][k] = {"net": float(df[m].sum()), "up": float(df[m & (nz > 0.3)].sum()),
                           "down": float(df[m & (nz < -0.3)].sum()), "side": float(df[m & (np.abs(nz) <= 0.3)].sum()),
                           "drag": float(f[m, 0].sum()),
                           "xbins": np.histogram(c[m, 0], bins=XB, weights=df[m])[0].round(1).tolist(),
                           "xbins_up": np.histogram(c[m & (nz > 0.3), 0], bins=XB, weights=df[m & (nz > 0.3)])[0].round(1).tolist(),
                           "xbins_down": np.histogram(c[m & (nz < -0.3), 0], bins=XB, weights=df[m & (nz < -0.3)])[0].round(1).tolist()}
    # plan tiles (half car, y >= 0; values are full car)
    tx, ty = np.arange(-1.0, 4.51, 0.25), np.arange(0.0, 1.01, 0.10)
    H = np.histogram2d(c[body, 0], c[body, 1], bins=[tx, ty], weights=df[body])[0]
    order = np.argsort(H.ravel())[:10]
    tiles = []
    for o in order:
        i, k = np.unravel_index(o, H.shape)
        m = body & (c[:, 0] >= tx[i]) & (c[:, 0] < tx[i + 1]) & (c[:, 1] >= ty[k]) & (c[:, 1] < ty[k + 1])
        parts_in = {p: round(float(df[m & (L == p)].sum()), 1) for p in BODY if (m & (L == p)).any()}
        tiles.append({"x": [float(tx[i]), float(tx[i + 1])], "y": [round(float(ty[k]), 2), round(float(ty[k + 1]), 2)],
                      "net_N": round(float(H[i, k]), 1),
                      "up_N": round(float(df[m & (nz > 0.3)].sum()), 1), "down_N": round(float(df[m & (nz < -0.3)].sum()), 1),
                      "by_part": parts_in, "mean_Cp_up_facing": round(float(r["p"][m & (nz > 0.3)].mean() / Q), 2) if (m & (nz > 0.3)).any() else None})
    out["worst_tiles"] = tiles
    return out


def picture(r, out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    d, c, L, nz = r["d"], r["c"], r["L"], r["nz"]
    offs = np.concatenate([[0], np.cumsum(d["face_sizes"])])
    pts = d["points"].astype(float)
    conn = d["face_conn"]

    def polys(mask):
        idx = np.flatnonzero(mask)
        idx = idx[np.argsort(c[idx, 2])]           # low first, so the top surface is drawn last
        P = [pts[conn[offs[i]:offs[i + 1]]][:, :2] for i in idx]
        return P + [q * [1, -1] for q in P], np.concatenate([idx, idx])

    cp = r["p"] / Q
    dens = (-r["f"][:, 2]) / (2 * np.maximum(np.abs(r["av"][:, 2]), 1e-12))   # full-car N per m² of plan area (half-car face, x2 in f)
    body = np.isin(L, BODY)
    fig, axs = plt.subplots(3, 1, figsize=(13, 13))
    specs = [
        (axs[0], np.ones(len(cp), bool) & (nz > -0.3), cp, ("RdBu_r", -2.0, 1.0), "Cp, whole car seen from above (faces not facing down)"),
        (axs[1], body & (nz > 0.3), dens, ("RdBu", -1500, 1500), "top of body, faces looking up: downforce per m² of plan (red = lift)"),
        (axs[2], body & (nz < -0.3), dens, ("RdBu", -1500, 1500), "top of body, faces looking down (seen from below, drawn as from above): downforce per m² of plan"),
    ]
    for ax, mask, val, (cm, lo, hi), t in specs:
        P, idx = polys(mask)
        norm = matplotlib.colors.Normalize(lo, hi)
        pc = PolyCollection(P, facecolors=plt.get_cmap(cm)(norm(val[idx])), edgecolors="none")
        ax.add_collection(pc)
        ax.set_xlim(-1.5, 4.6); ax.set_ylim(-1.05, 1.05); ax.set_aspect("equal")
        ax.set_xticks(np.arange(-1.5, 4.6, 0.5)); ax.grid(alpha=0.3, lw=0.5)
        ax.set_title(t, fontsize=10); ax.set_xlabel("X (m), front axle at 0, rear axle at 3.6; flow left to right")
        sm = plt.cm.ScalarMappable(norm=norm, cmap=cm)
        fig.colorbar(sm, ax=ax, shrink=0.8, label="Cp" if val is cp else "N/m² (full car)")
    fig.suptitle(title + ". Measured by this CFD; not a claim about any real car.", fontsize=10)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main(argv):
    out_dir = None
    if "--out" in argv:
        i = argv.index("--out")
        out_dir = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    res = {}
    for arg in argv:
        case, _, rev = arg.partition("@")        # <dataset_dir>[@REV] when summary.json lacks it
        r = label(case, rev or None)
        t = tables(r)
        res[Path(case).name] = t
        print(f"== {case}  revision {t['revision']}, {t['fields']}")
        for k, v in t["parts"].items():
            print(f"{k:28s} net {v['net']:7.0f} up {v['up']:6.0f} down {v['down']:6.0f} side {v['side']:5.0f} drag {v['drag']:5.0f}")
        if out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)
            picture(r, out_dir / f"{Path(case).name}_body_top.png", f"{Path(case).name}, revision {t['revision']} ({t['fields']})")
    if out_dir:
        (out_dir / "body_breakdown.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
