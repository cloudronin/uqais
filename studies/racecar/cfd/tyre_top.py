# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Cp over the top of the front tyre at its mid-plane (Y 0.82 m, D-04/D-07), by theta (0 front, 90 contact, 180 rear,
270 top; wheel_benchmark convention), from the averaged surface (pMean). Run from studies/racecar:
    python -m cfd.tyre_top <case> [<case> ...]
Reports Cp at fixed angles, the suction minimum over the top, and the first angle past it (going
with the flow, theta falling) where Cp has recovered to -0.45 or above. Tyre centre: x 0, z 0.352 m
(720 mm tyre, 8 mm squash, D-03, D-06)."""
import sys, glob, numpy as np
sys.path.insert(0, '.')
from cfd.run_case import read_polydata
from cfd.speed import case_speed
R, ZC, YC = 0.360, 0.352, 0.820
ANG = [0, 330, 315, 300, 290, 280, 270, 260, 250, 240, 230, 220, 200]
print('case'.ljust(22), ' '.join(f'{a:>6d}' for a in ANG), ' minCp@θ   θ(Cp>=-0.45 after min)')
import json, os
for arg in sys.argv[1:]:
    # the tyre's mid-plane follows the case's track (D-104: front outer face Y 977.5, mid-plane 0.7975 m)
    sj = [os.path.join(arg, 'summary.json'), os.path.join(arg.replace('/runs/', '/dataset/'), 'summary.json')]
    flags = next((json.load(open(f)).get('geometry_flags', {}) for f in sj if os.path.exists(f)), {})
    YC = 0.7975 if flags.get('d104_track') else 0.820
    fs = sorted(glob.glob(arg + '/postProcessing/surfacesOut/*/car.vtk'), key=lambda s: float(s.split('/')[-2]))
    m = read_polydata(fs[-1]); P = m['points'].astype(float)
    cen = np.array([P[f].mean(0) for f in m['faces']])
    r = np.hypot(cen[:, 0], cen[:, 2] - ZC)
    k = (np.abs(cen[:, 1] - YC) < 0.02) & (np.abs(r - R) < 0.012) & (cen[:, 2] > 0.02)
    th = np.degrees(np.arctan2(-(cen[k, 2] - ZC), -cen[k, 0])) % 360
    cp = m['cell_data']['pMean'][k] / (0.5 * case_speed(arg) ** 2)
    def at(a):
        d = np.abs((th - a + 180) % 360 - 180); s = d < 3
        return cp[s].mean() if s.any() else np.nan
    top = (th > 180) & (th < 360)
    i = np.argmin(np.where(top, cp, 9)); tmin = th[i]
    # going with the flow over the top = decreasing theta from 360 toward 180
    after = top & (th < tmin) & (cp >= -0.45)
    tsep = th[after].max() if after.any() else np.nan
    print(arg.split('/')[-1].ljust(22), ' '.join(f'{at(a):6.2f}' for a in ANG), f' {cp[i]:.2f}@{tmin:.0f}   {tsep:.0f}', 'n', k.sum())
