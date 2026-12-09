# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Quick orthographic views of the scripted car (for the gate report, not for the CFD)."""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

from .geometry import build_car  # noqa: E402


def _tris(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    return v[np.asarray(mesh.tri_verts)]


def render(path, params=None):
    parts = build_car(params, half=False)
    fig = plt.figure(figsize=(14, 7))
    views = [("side", 0, -90), ("top", 90, -90), ("front", 0, 180), ("3/4 front", 22, -135)]
    for i, (name, elev, azim) in enumerate(views):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        for k, m in parts.items():
            t = _tris(m)
            col = "#9aa7b8" if k == "body" else "#333333"
            ax.add_collection3d(Poly3DCollection(t, facecolors=col, shade=True, lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45)))
        ax.set_xlim(-1.5, 4.5); ax.set_ylim(-1.1, 1.1); ax.set_zlim(-0.05, 1.1)
        ax.set_box_aspect((5.8, 2.2, 1.15), zoom=1.05)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(name)
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=110)


if __name__ == "__main__":
    render(sys.argv[1])
