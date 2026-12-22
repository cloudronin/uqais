# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Cover pictures of a finished car case: the book figure (real data) and the cover art layers.

Two products, from one prepared data set:

  figure  Real data only, as computed. The scripted surface (the STL the mesher was given)
          with the surface pressure coefficient mapped onto it, and flow lines that OpenFOAM
          integrated through the solved velocity field. A colour bar, a caption and a
          sidecar JSON with everything needed to reproduce it. No retouching.
  art     Cover art, artistic liberties allowed (Vishnu, 2026-12-06): a beauty render of the
          same scripted car, the pressure map, and the flow lines as separate layers that
          share one camera, plus a merged version. Livery free of any real team's marks; no
          aero parts the model does not have.

Steps (from studies/racecar, with the project venv):
  python render_cover.py streamlines <case>             # OpenFOAM: integrate flow lines (needs memory)
  python render_cover.py prepare <case> <out_dir>       # meshes, pressure mapping, line data, sidecar
  python render_cover.py figure <out_dir> [--scale s]   # Blender: the book figure, 4 frames
  python render_cover.py art <out_dir> [--scale s]      # Blender: the art layers and merges, 4 frames

--scale shrinks the frame for a quick test (1.0 = full size, 6000 px on the long side).
Nothing here reads any other party's CAD, mesh or images.
"""

import argparse
import datetime
import glob
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from cfd.case import RHO  # D-41: the case turns kinematic pressure into newtons with this
from cfd.speed import case_speed

HERE = Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
CP_LIM = (-2.0, 1.0)                  # colour scale of the surface pressure coefficient
SPEED_LIM = (0.0, 1.3)                # colour scale of |U|/U_inf on the flow lines
MAX_EDGE = 0.025                      # m: STL subdivided to this edge length before mapping (no shape change)

# Flow-line seeds (CFD frame, metres; half model y >= 0). Mirrored for the picture.
SEEDS = {
    # a rake 0.25 m ahead of the front wing's leading edge (XF=-1350): 9 spans x 5 heights
    "ahead_of_front_wing": [(-1.60, y, z) for y in np.round(np.linspace(0.06, 0.94, 9), 3)
                            for z in (0.06, 0.12, 0.20, 0.30, 0.42)],
    # at the tunnel mouths (XF 650-1000), between the ground and the tunnel roof
    "tunnel_mouths": [(x, y, z) for x, y in ((0.80, 0.20), (0.85, 0.32), (0.90, 0.45), (0.96, 0.58))
                      for z in (0.07, 0.11, 0.15)],
    # over the car's top line, so the lines also show the flow past the rear wing and wake
    "above_the_car": [(-1.60, y, z) for y in (0.05, 0.25, 0.45, 0.65) for z in (0.60, 0.85)],
}


def _seed_list():
    return [tuple(map(float, p)) for v in SEEDS.values() for p in v]


# ------------------------------------------------------------------------ streamlines ---
def streamlines(case):
    """Integrate flow lines with OpenFOAM's streamLine function object on the latest time."""
    case = Path(case)
    pts = "\n".join(f"                ({x} {y} {z})" for x, y, z in _seed_list())
    (case / "system/coverStreamlines").write_text(f"""FoamFile {{ version 2.0; format ascii; class dictionary; object coverStreamlines; }}
functions {{ coverStreamlines {{
    type streamLine; libs (fieldFunctionObjects);
    U U; fields (U p); setFormat vtk;
    formatOptions {{ vtk {{ legacy true; format ascii; }} }}
    direction bidirectional;
    lifeTime 20000; nSubCycle 5; cloud coverTracks;
    seedSampleSet {{ type cloud; axis xyz; points
            (
{pts}
            );
    }}
}} }}
""")
    t0 = time.time()
    n = len([d for d in case.glob("processor*") if d.is_dir()])
    cmd = (f"mpirun -np {n} postProcess -parallel -latestTime -fields '(U p)' -dict system/coverStreamlines "
           f"> log.coverStreamlines 2>&1") if n else "postProcess -latestTime -fields '(U p)' -dict system/coverStreamlines > log.coverStreamlines 2>&1"
    r = subprocess.run(["openfoam", "-c", cmd], cwd=case)
    print(f"streamlines rc={r.returncode} in {time.time() - t0:.0f} s")
    return r.returncode


def _read_lines(case):
    fs = sorted(glob.glob(str(Path(case) / "postProcessing/sets/coverStreamlines/*/*.vtk")))
    if not fs:
        return None
    from cfd.vtkio import read_polydata_lines
    return read_polydata_lines(fs[-1])


# --------------------------------------------------------------------------- prepare ---
def _git_commit():
    try:
        c = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=HERE, capture_output=True, text=True).stdout.strip()
        return c + (" (with uncommitted changes in studies/racecar)" if dirty else "")
    except Exception:
        return "unknown"


def _forces(case):
    rows = [[float(v) for v in ln.split()[:4]] for ln in (Path(case) / "postProcessing/forcesAll/0/force.dat").read_text().splitlines()
            if ln and not ln.startswith("#")]
    f = np.array(rows)
    w = f[f[:, 0] > f[-1, 0] - 500]
    return {"iterations": int(f[-1, 0]), "downforce_N_full_car": float(-2 * w[:, 3].mean()),
            "drag_N_full_car": float(2 * w[:, 1].mean()), "averaged_over": "last 500 iterations, half model x 2",
            "rho_kg_m3": RHO}


def _map_pressure(verts, vnorm, cen, fnorm, cp_face):
    """Each STL vertex takes the Cp of the nearest CFD face whose normal agrees with its own.
    No averaging: the value is a face value as computed."""
    from scipy.spatial import cKDTree
    tree = cKDTree(cen)
    d, idx = tree.query(verts, k=12)
    ok = np.einsum("ijk,ik->ij", fnorm[idx], vnorm) > 0.3
    pick = np.where(ok.any(1), ok.argmax(1), 0)
    j = idx[np.arange(len(verts)), pick]
    dist = d[np.arange(len(verts)), pick]
    return cp_face[j], dist, ok.any(1)


def _norm(lim, cmap):
    """Diverging maps are centred on zero (white = ambient pressure, Cp = 0); others are linear."""
    from matplotlib.colors import Normalize, TwoSlopeNorm
    return TwoSlopeNorm(vcenter=0.0, vmin=lim[0], vmax=lim[1]) if cmap == "RdBu_r" else Normalize(*lim)


def _colours(values, lim, cmap):
    """Colour-map values exactly as the colour bar does, returned in linear RGB (Blender's
    colour attributes are linear; the Standard view transform turns them back to sRGB)."""
    import matplotlib
    srgb = matplotlib.colormaps[cmap](_norm(lim, cmap)(np.clip(values, *lim)))[:, :3]
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4).astype(np.float32)


def prepare(case, out):
    import trimesh
    from cfd.vtkio import read_polydata
    from cfd.breakdown import face_geometry
    case, out = Path(case), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    u_inf = case_speed(case)
    m = read_polydata(sorted(glob.glob(str(case / "postProcessing/surfacesOut/*/car.vtk")))[-1])
    sizes = np.array([len(c) for c in m["faces"]])
    av, cen = face_geometry(m["points"].astype(float), sizes, np.concatenate(m["faces"]))
    fnorm = av / np.linalg.norm(av, axis=1)[:, None]
    # OpenFOAM patch faces point out of the fluid domain, i.e. into the car: flip to outward
    fnorm = -fnorm
    cp_face = m["cell_data"]["p"] / (0.5 * u_inf ** 2)   # kinematic: p in the case is p/rho
    parts, stats = {}, {}
    for name in ("body", "wheel_front", "wheel_rear"):
        t = trimesh.load(case / f"constant/triSurface/{name}.stl", process=True)
        # keep y >= 0 (the half model reaches 50 mm past the centre plane) and drop the cut face
        from manifold3d import Manifold, Mesh
        hm = Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
        hm = hm.trim_by_plane([0, 1, 0], 0.0).to_mesh()
        v, f = np.asarray(hm.vert_properties)[:, :3].astype(float), np.asarray(hm.tri_verts)
        f = f[~(np.abs(v[f][:, :, 1]) < 1e-6).all(1)]
        v, f = trimesh.remesh.subdivide_to_size(v, f, MAX_EDGE)
        t = trimesh.Trimesh(v, f, process=True)
        vn = t.vertex_normals
        cp, dist, matched = _map_pressure(t.vertices, vn, cen, fnorm, cp_face)
        # mirror to the full car
        v2 = t.vertices * [1, -1, 1]
        f2 = t.faces[:, ::-1] + len(t.vertices)
        V = np.vstack([t.vertices, v2])
        F = np.vstack([t.faces, f2])
        CP = np.concatenate([cp, cp])
        parts[name] = (V, F, CP)
        stats[name] = {"triangles_full_car": int(len(F)), "map_distance_mm_median": float(np.median(dist) * 1e3),
                       "map_distance_mm_p99": float(np.percentile(dist, 99) * 1e3),
                       "vertices_without_normal_match": int((~matched).sum())}
    np.savez_compressed(out / "car.npz", **{f"{k}_{a}": arr for k, (V, F, CP) in parts.items()
                                            for a, arr in (("v", V.astype(np.float32)), ("f", F.astype(np.int32)),
                                                           ("cp", CP.astype(np.float32)), ("rgb", _colours(CP, CP_LIM, "RdBu_r")))})
    lines = _read_lines(case)
    nlines = 0
    if lines is not None:
        P, off, U = lines["points"], lines["offsets"], lines["U"]
        spd = np.linalg.norm(U, axis=1) / u_inf
        keep_P, keep_S, keep_off = [], [], [0]
        for a, b in zip(off[:-1], off[1:]):
            if b - a < 3:
                continue
            for sgn in (1, -1):                                      # mirror
                keep_P.append(P[a:b] * [1, sgn, 1])
                keep_S.append(spd[a:b])
                keep_off.append(keep_off[-1] + (b - a))
        nlines = len(keep_P)
        S = np.concatenate(keep_S)
        np.savez_compressed(out / "lines.npz", points=np.vstack(keep_P).astype(np.float32),
                            speed=S.astype(np.float32), rgb=_colours(S, SPEED_LIM, "inferno"),
                            offsets=np.array(keep_off, np.int64))
    info = json.loads((case / "case.json").read_text()) if (case / "case.json").exists() else {}
    side = {
        "case": case.name, "case_dir": str(case), "commit_of_render_script": _git_commit(),
        "prepared_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "data": {"surface": "postProcessing/surfacesOut/<last>/car.vtk, field p (kinematic), Cp = p / (0.5 U_inf^2)",
                 "shape": "constant/triSurface/{body,wheel_front,wheel_rear}.stl: the scripted surface the mesher was given",
                 "lines": "postProcessing/sets/coverStreamlines/<last>/track0.vtk: OpenFOAM streamLine through the solved U, both directions from each seed",
                 "U_inf_m_s": u_inf},
        "mapping": {"method": "STL subdivided to edges <= %.0f mm (flat subdivision: no change of shape); each vertex takes the Cp of the "
                              "nearest CFD wall face whose outward normal agrees with the vertex normal (dot > 0.3). No averaging or smoothing." % (MAX_EDGE * 1e3),
                    **stats},
        "mirroring": "half model (y >= 0) mirrored about y = 0 for the full car; flow lines mirrored likewise",
        "colour_scales": {"Cp": list(CP_LIM), "Cp_colormap": "matplotlib RdBu_r, two-slope: white at Cp = 0, full blue at the lower limit, full red at the upper", "speed_over_U_inf": list(SPEED_LIM),
                          "speed_colormap": "matplotlib inferno"},
        "seeds": {k: [list(map(float, p)) for p in v] for k, v in SEEDS.items()},
        "flow_lines_drawn": nlines,
        "forces": _forces(case),
        "case_meta": info,
    }
    (out / "sidecar.json").write_text(json.dumps(side, indent=1))
    print(json.dumps({k: side[k] for k in ("case", "flow_lines_drawn", "forces")}, indent=1))
    print(json.dumps(stats, indent=1))


# ------------------------------------------------------------------- annotate, merge ---
DRAFT_LABEL = "DRAFT: revision C, a car that fails its plausibility band"


def _font(px):
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont("DejaVu Sans"), max(int(px), 8))


def _burn_label(img, text):
    """Draft label, bottom left, small. Annotation only; no pixel of the render is altered elsewhere."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    h = img.size[1]
    f = _font(h * 0.016)
    d.text((int(h * 0.02), int(h * 0.975)), text, fill=(235, 235, 235, 255), font=f, anchor="ls")
    return img


def figure_annotate(out, label=None, captioned="threequarter_landscape"):
    """Main figures get only the draft label (if any). One copy gets colour bars and a caption."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.cm import ScalarMappable
    from PIL import Image
    out = Path(out)
    side = json.loads((out / "sidecar.json").read_text())
    cams = json.loads((out / "cameras_figure.json").read_text())
    side["cameras_figure"] = cams
    made = []
    for name in cams:
        src = out / f"figure_{name}.png"
        img = Image.open(src).convert("RGB")
        if label:
            img = _burn_label(img, label)
        dst = out / f"figure_{name}{'_DRAFT' if label else ''}.png"
        img.save(dst)
        made.append(dst.name)
    if captioned in cams:
        img = Image.open(out / f"figure_{captioned}.png").convert("RGB")
        w, h = img.size
        dpi = 300
        fig = plt.figure(figsize=(w / dpi, (h * 1.30) / dpi), dpi=dpi, facecolor="white")
        fs = max(14.0 * w / 6000, 3.0)
        plt.rcParams.update({"font.size": fs, "xtick.labelsize": fs, "axes.labelsize": fs})
        ax = fig.add_axes([0, 1 - 1 / 1.30, 1, 1 / 1.30])
        ax.imshow(np.asarray(img))
        ax.axis("off")
        f = side["forces"]
        cb1 = fig.add_axes([0.06, 0.19, 0.40, 0.015])
        cb2 = fig.add_axes([0.54, 0.19, 0.40, 0.015])
        fig.colorbar(ScalarMappable(_norm(CP_LIM, "RdBu_r"), "RdBu_r"), cax=cb1, orientation="horizontal",
                     label="surface pressure coefficient Cp (white = ambient)")
        fig.colorbar(ScalarMappable(_norm(SPEED_LIM, "inferno"), "inferno"), cax=cb2, orientation="horizontal",
                     label="flow-line speed |U| / U\u221e")
        cap = (f"The scripted car (case {side['case']}), steady RANS k-omega SST, {side['data']['U_inf_m_s']:.0f} m/s, moving ground; half model mirrored. "
               f"Surface coloured by the computed pressure coefficient; flow lines integrated by OpenFOAM through the computed velocity "
               f"from seeds ahead of the front wing, at the tunnel mouths and above the car. Forces for this case: downforce "
               f"{f['downforce_N_full_car']:.0f} N, drag {f['drag_N_full_car']:.0f} N (computed). Not a result about any real car.")
        if label:
            cap = label + ". " + cap
        fig.text(0.06, 0.095, cap, fontsize=fs * 0.85, va="top", wrap=True)
        dst = out / f"figure_{captioned}_captioned{'_DRAFT' if label else ''}.png"
        fig.savefig(dst, dpi=dpi, facecolor="white")
        plt.close(fig)
        made.append(dst.name)
    side["figure_files"] = made
    side["draft_label"] = label
    (out / "sidecar.json").write_text(json.dumps(side, indent=1))
    print("figure files:", made)


def art_merge(out, label=None):
    """Cover art: stack the three layers (same camera) and grade. Artistic choices, recorded."""
    from PIL import Image, ImageFilter, ImageChops
    out = Path(out)
    cams = json.loads((out / "cameras_art.json").read_text())
    recipe = {"background": "radial gradient, centre #1a2233 to edge #050608",
              "pressure": "faded in on the front of the frame and out towards the rear: alpha 0.85 x smoothstep(0.62 -> 0.30 of width)",
              "flow": "lines over the car layer, plus a glow: Gaussian blur radius 0.6 % of height, added at 1.4x",
              "grade": "vignette 25 %"}
    made = []
    for name in cams:
        beauty = Image.open(out / f"art_{name}_1_beauty.png").convert("RGBA")
        w, h = beauty.size
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.hypot((xx - w * 0.5) / w, (yy - h * 0.62) / h)
        t = np.clip(r / 0.75, 0, 1)[..., None]
        bg = (np.array([0x1a, 0x22, 0x33]) * (1 - t) + np.array([0x05, 0x06, 0x08]) * t).astype(np.uint8)
        canvas = Image.fromarray(np.dstack([bg, np.full((h, w), 255, np.uint8)]), "RGBA")
        canvas = Image.alpha_composite(canvas, beauty)
        pr = Image.open(out / f"art_{name}_2_pressure.png").convert("RGBA")
        a = np.asarray(pr)[..., 3].astype(float) / 255
        s = np.clip((0.62 - xx / w) / (0.62 - 0.30), 0, 1)
        s = s * s * (3 - 2 * s)
        pa = np.asarray(pr).copy()
        pa[..., 3] = (a * s * 0.85 * 255).astype(np.uint8)
        canvas = Image.alpha_composite(canvas, Image.fromarray(pa, "RGBA"))
        fp = out / f"art_{name}_3_flow.png"
        if fp.exists():
            fl = Image.open(fp).convert("RGBA")
            glow = fl.filter(ImageFilter.GaussianBlur(radius=h * 0.006))
            g = np.asarray(glow).astype(float)
            g_rgb = g[..., :3] * (g[..., 3:4] / 255) * 1.4
            base = np.asarray(canvas).astype(float)
            base[..., :3] = 255 - (255 - base[..., :3]) * (1 - np.clip(g_rgb, 0, 255) / 255)   # screen
            canvas = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGBA")
            canvas = Image.alpha_composite(canvas, fl)
        v = 1 - 0.25 * np.clip((np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) - 0.6) / 0.8, 0, 1)
        arr = np.asarray(canvas).astype(float)
        arr[..., :3] *= v[..., None]
        img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA").convert("RGB")
        if label:
            img = _burn_label(img, label)
        dst = out / f"art_{name}_4_merged{'_DRAFT' if label else ''}.png"
        img.save(dst)
        made.append(dst.name)
    (out / "art_recipe.json").write_text(json.dumps({"cameras": cams, "merge": recipe, "files": made, "draft_label": label}, indent=1))
    print("art files:", made)


# ---------------------------------------------------------------------------- render ---
def blender(mode, out, scale=1.0, label=None, views=None):
    t0 = time.time()
    args = [BLENDER, "-b", "--factory-startup", "-P", str(HERE / "cover_blender.py"), "--", mode, str(out), str(scale)]
    if views:
        args += ["--views", views]
    r = subprocess.run(args)
    t1 = time.time()
    if r.returncode == 0:
        (figure_annotate if mode == "figure" else art_merge)(out, label)
    print(f"{mode}: render {t1 - t0:.0f} s, annotate/merge {time.time() - t1:.0f} s, rc={r.returncode}")
    return r.returncode


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["streamlines", "prepare", "figure", "art"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--label", default=None, help="draft label burned into every image")
    ap.add_argument("--views", default=None, help="comma list, e.g. threequarter_portrait")
    a = ap.parse_args(argv)
    if a.cmd == "streamlines":
        return streamlines(a.paths[0])
    if a.cmd == "prepare":
        return prepare(a.paths[0], a.paths[1])
    return blender(a.cmd, a.paths[0], a.scale, a.label, a.views)


if __name__ == "__main__":
    sys.exit(main())
