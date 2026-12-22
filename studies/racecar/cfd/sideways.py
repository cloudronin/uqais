# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Sideways flow behind the front tyre (Vishnu, 2026-12-07: report it for every wing run).
Mean fields if the case has them, else the snapshot. Usage (from studies/racecar): python -m cfd.sideways <case> [<case> ...]
Per plane x = 0.45 and 0.60 m:
  inwash   = area-mean Uy/U_inf over Y 0.60-0.80 m, z 0-0.12 m (negative = toward the centreline)
  inwash_in = the same over Y 0.40-0.60 m
  edge(z)  = the wake's inner edge: the smallest Y (1 cm bins, Y 0.20-0.90 m) where Cp0 < 0.5,
             in z bands 0-0.04, 0.04-0.08, 0.08-0.12 m"""
import sys, glob
from pathlib import Path
import numpy as np
from cfd import floor_alone as F
from cfd.speed import case_speed
for cs in sys.argv[1:]:
    case = Path(cs)
    u_inf = case_speed(case)
    q = 0.5 * u_inf ** 2
    for xp in (0.45, 0.60):
        n = f"in{int(round(xp * 100)):03d}"
        files = sorted(glob.glob(str(case / f"postProcessing/inflowPlanes/*/{n}.vtk")))
        if not files:
            print(case.name, xp, "no plane"); continue
        m = F.read_polydata(files[-1])
        sz = np.array([len(c) for c in m["faces"]])
        av, cen = F.face_geometry(m["points"].astype(float), sz, np.concatenate(m["faces"]))
        a = np.linalg.norm(av, axis=1); d = m["cell_data"]
        mean = "UMean" in d
        uy = (d["UMean"] if mean else d["U"])[:, 1] / u_inf
        cp0 = (d["pTotalMean"] if "pTotalMean" in d else d["pTotal"]) / q
        y, z = cen[:, 1], cen[:, 2]
        def amean(f, k): return (f[k] * a[k]).sum() / a[k].sum()
        out = [f"{case.name:16s} x={xp:.2f} {'mean' if mean else 'snap'}",
               f"inwash Y.60-.80 {amean(uy, (y >= .6) & (y < .8) & (z < .12)):+.3f}",
               f"Y.40-.60 {amean(uy, (y >= .4) & (y < .6) & (z < .12)):+.3f}"]
        for z0, z1 in ((0, .04), (.04, .08), (.08, .12)):
            edge = None
            for y0 in np.arange(0.20, 0.90, 0.01):
                k = (y >= y0) & (y < y0 + .01) & (z >= z0) & (z < z1)
                if a[k].sum() > 0 and amean(cp0, k) < 0.5:
                    edge = y0 + 0.005; break
            out.append(f"edge z{z0:.2f}-{z1:.2f} {edge if edge is None else round(edge, 3)}")
        print("  ".join(out))
