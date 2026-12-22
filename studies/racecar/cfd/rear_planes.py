# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Where the rear wing's lost total pressure comes from, and where the floor carries its load
(Vishnu, 2026-12-08: the ranked list for the rear). On a finished, kept whole-car case; no solving.

    python -m cfd.rear_planes run    <case_dir>     # cutting planes of pTotalMean (postProcess, 6 processes)
    python -m cfd.rear_planes report <case_dir> [<case_dir> ...]   # rear_planes.json, rear_planes.png

1. Planes x = 2.2, 2.8, 3.3 m (ground frame) across the car's upper body, behind the airbox, the
   engine cover and the halo: the total-pressure deficit (1 - Cp0, Cp0 = p0 / (U^2 / 2)) integrated
   over bands of Y and Z. A deficit is air that has lost energy on the car upstream of the plane.
   The same bands at the rear-wing probe plane (cfd/flow_probe.py) show which of it reaches the wing.
2. Floor load by X (rough): downforce of the downward-facing faces (the region "floor_under" of
   cfd/breakdown.py, averaged fields; it includes the nose's underside) in 0.5 m bins of X. The floor
   part alone, by X: `python -m cfd.parts_breakdown <dataset_dir> --by-x`.
"""

import glob
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from cfd.breakdown import face_geometry, regions
from cfd.case import RHO
from cfd.flow_probe import rw_plane
from cfd.speed import case_speed
from cfd.vtkio import read_polydata

N_PROCS = 6
XS = (2.2, 2.8, 3.3)
Y_BANDS = ((0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.48), (0.48, 0.75))
Z_BANDS = ((0.30, 0.50), (0.50, 0.65), (0.65, 0.80), (0.80, 0.95), (0.95, 1.20))


def write(case):
    planes = [("x%03d" % round(x * 100), x) for x in XS] + [("xrw", rw_plane())]
    surf = "\n".join(f"  {n} {{ type cuttingPlane; point ({x:.4f} 0 0); normal (1 0 0); interpolate false;"
                     f" bounds (-10 0 0.25) (10 0.8 1.3); }}" for n, x in planes)
    (case / "system/rearPlanes").write_text(
        "FoamFile { version 2.0; format ascii; class dictionary; object rearPlanes; }\n"
        "functions { rearPlanes { type surfaces; libs (sampling); surfaceFormat vtk;"
        " formatOptions { vtk { format binary; legacy true; } }; interpolate false; fields (pTotalMean UMean);\n"
        "surfaces {\n" + surf + "\n} } }\n")
    return planes


def run(case):
    write(case)
    t = sorted((p.name for p in (case / "processor0").iterdir() if p.name.replace(".", "").isdigit()), key=float)[-1]
    subprocess.run(["openfoam", "-c", f"mpirun -np {N_PROCS} postProcess -parallel -time {t} "
                    f"-fields '(UMean pTotalMean)' -dict system/rearPlanes > log.rearPlanes 2>&1"], cwd=case, check=True)


def _plane(case, name):
    fs = sorted(glob.glob(str(case / f"postProcessing/rearPlanes/*/{name}.vtk")))
    if not fs:
        return None
    m = read_polydata(fs[-1])
    sz = np.array([len(c) for c in m["faces"]])
    av, cen = face_geometry(m["points"].astype(float), sz, np.concatenate(m["faces"]))
    A = np.linalg.norm(av, axis=1)
    cp0 = m["cell_data"]["pTotalMean"] / (0.5 * case_speed(case)**2)
    return cen, A, cp0


def deficit(case, name):
    """Integrated total-pressure deficit, sum of (1 - Cp0) dA over cells with Cp0 < 0.98 (m^2),
    by Z band (rows) and Y band (columns), half car."""
    pl = _plane(case, name)
    if pl is None:
        return None
    cen, A, cp0 = pl
    d = np.clip(1.0 - cp0, 0.0, None) * (cp0 < 0.98) * A
    y, z = cen[:, 1], cen[:, 2]
    tab = {}
    for zl, zh in Z_BANDS:
        tab[f"z {zl:.2f}-{zh:.2f}"] = {f"y {yl:.2f}-{yh:.2f}": round(float(d[(z >= zl) & (z < zh) & (y >= yl) & (y < yh)].sum()), 4)
                                       for yl, yh in Y_BANDS}
    return {"x_m": round(float(cen[:, 0].mean()), 3), "total_m2": round(float(d.sum()), 4), "bands": tab}


def floor_by_x(data_dir):
    d = np.load(Path(data_dir) / "surface.npz")
    av, cent = face_geometry(d["points"].astype(float), d["face_sizes"], d["face_conn"])
    f = (d["pMean"][:, None] * av - d["wallShearStressMean"] * np.linalg.norm(av, axis=1)[:, None]) * RHO * 2.0
    reg = regions(cent, -av)
    m = reg == "floor_under"
    out = {}
    for lo in np.arange(-0.5, 4.5, 0.5):
        k = m & (cent[:, 0] >= lo) & (cent[:, 0] < lo + 0.5)
        out[f"x {lo:.1f}-{lo + 0.5:.1f}"] = round(float(-f[k, 2].sum()), 1)
    out["front half (x < 1.8)"] = round(float(-f[m & (cent[:, 0] < 1.8), 2].sum()), 1)
    out["rear half (x >= 1.8)"] = round(float(-f[m & (cent[:, 0] >= 1.8), 2].sum()), 1)
    return out


def report(cases):
    res = {}
    for c in cases:
        c = Path(c)
        names = ["x%03d" % round(x * 100) for x in XS] + ["xrw"]
        r = {"planes": {n: deficit(c, n) for n in names}}
        ds = Path(str(c).replace("/runs/", "/dataset/"))
        if (ds / "surface.npz").exists():
            r["floor_under_by_x_N"] = floor_by_x(ds)
        (c / "rear_planes.json").write_text(json.dumps(r, indent=1))
        res[c.name] = r
    print(json.dumps(res, indent=1))
    try:
        _picture(cases)
    except Exception as e:  # the numbers above stand without the picture
        print("picture not written:", e)
    return res


def _picture(cases):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = ["x%03d" % round(x * 100) for x in XS] + ["xrw"]
    fig, axs = plt.subplots(len(cases), len(names), figsize=(3.2 * len(names), 3.0 * len(cases)), squeeze=False)
    for i, c in enumerate(cases):
        c = Path(c)
        for j, n in enumerate(names):
            ax = axs[i][j]
            pl = _plane(c, n)
            if pl is None:
                ax.set_axis_off()
                continue
            cen, A, cp0 = pl
            sc = ax.scatter(cen[:, 1], cen[:, 2], c=cp0, s=1.5, vmin=0.0, vmax=1.0, cmap="viridis", linewidths=0)
            ax.set_xlim(0, 0.8)
            ax.set_ylim(0.25, 1.3)
            ax.set_aspect("equal")
            ax.set_title(f"{c.name}  x = {cen[:, 0].mean():.2f} m", fontsize=8)
            ax.tick_params(labelsize=6)
    fig.colorbar(sc, ax=axs, shrink=0.6, label="Cp0 (pTotalMean / q)")
    out = Path(cases[-1]) / "rear_planes.png"
    fig.savefig(out, dpi=130)
    print("picture:", out)


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a[0] == "run":
        run(Path(a[1]))
    elif a[0] == "report":
        report([Path(x) for x in a[1:]])


if __name__ == "__main__":
    main()
