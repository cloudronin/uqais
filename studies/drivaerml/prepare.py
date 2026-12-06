"""Convert DrivAerML car folders into DoMINO surface-only training files (.npz), one per car.

    python studies/drivaerml/prepare.py <data-dir> <ids-file> <out-dir>

Why not PhysicsNeMo-Curator: Curator `main` builds a domain mesh from the 49 GB volume files, and
PhysicsNeMo v2.3.0's raw VTK reader is a stub (it cannot read a VTP; measured in the dry run).
This writes the eight arrays DoMINO v2.3.0 reads for a surface model, the same way Curator's
surface-only recipe does (tag PNM-25.11-Compatible, `external_aero_etl_drivaerml.yaml`):

- STL: stl_coordinates, stl_faces (flattened triangle indices), stl_centers, stl_areas
- boundary VTP cells: surface_mesh_centers, surface_normals (unit), surface_areas,
  surface_fields = [pMeanTrim, wallShearStressMeanTrim] / (AIR_DENSITY * STREAM_VELOCITY**2)

AIR_DENSITY and STREAM_VELOCITY are DoMINO's training scaling constants (1.205 and 30), not
DrivAerML's flow conditions (rho = 1 with kinematic pressure, U = 38.889 m/s). predict.py undoes the
same constants, and integrate.py uses the dataset's conventions, so the two never mix.

Writes <out-dir>/<run>.npz, and <out-dir>.manifest.tsv beside it with the SHA-256 of every output.
The manifest sits outside <out-dir> because DoMINO refuses a data folder holding anything but .npz.
"""
import argparse
import hashlib
import pathlib
import sys

import numpy as np

AIR_DENSITY = 1.205
STREAM_VELOCITY = 30.0


def convert(data, run, out):
    import pyvista as pv
    n = run.replace("run_", "")
    folder = data / f"run_{n}"
    stl = pv.read(folder / f"drivaer_{n}.stl")
    faces = np.asarray(stl.faces).reshape(-1, 4)
    if not np.all(faces[:, 0] == 3):
        raise ValueError(f"run_{n}: STL is not all triangles")
    stl_sizes = stl.compute_cell_sizes(length=False, area=True, volume=False)

    surf = pv.read(folder / f"boundary_{n}.vtp")
    normals = np.asarray(surf.cell_normals, dtype=np.float64)
    norm = np.linalg.norm(normals, axis=1)
    sizes = surf.compute_cell_sizes(length=False, area=True, volume=False)
    areas = np.asarray(sizes.cell_data["Area"], dtype=np.float64)
    keep = (areas > 1e-12) & (norm > 1e-12)
    fields = np.concatenate([np.asarray(surf.cell_data["pMeanTrim"])[:, None],
                             np.asarray(surf.cell_data["wallShearStressMeanTrim"])], axis=1)
    arrays = {
        "stl_coordinates": np.asarray(stl.points, dtype=np.float32),
        "stl_faces": faces[:, 1:].astype(np.int32).ravel(),
        "stl_centers": np.asarray(stl.cell_centers().points, dtype=np.float32),
        "stl_areas": np.asarray(stl_sizes.cell_data["Area"], dtype=np.float32),
        "surface_mesh_centers": np.asarray(surf.cell_centers().points, dtype=np.float32)[keep],
        "surface_normals": (normals[keep] / norm[keep, None]).astype(np.float32),
        "surface_areas": areas[keep].astype(np.float32),
        "surface_fields": (fields[keep] / (AIR_DENSITY * STREAM_VELOCITY ** 2)).astype(np.float32),
    }
    dest = out / f"run_{n}.npz"
    np.savez(dest, **arrays)
    return dest, int((~keep).sum()), int(len(keep))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=pathlib.Path)
    ap.add_argument("ids", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    lines = ["run\tfile\tbytes\tsha256\tcells_dropped\tcells_total"]
    for run in args.ids.read_text().split():
        dest, dropped, total = convert(args.data, run.strip(), args.out)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        lines.append(f"{run}\t{dest.name}\t{dest.stat().st_size}\t{digest}\t{dropped}\t{total}")
        print(f"{run}: {dest.stat().st_size / 1e6:.0f} MB, {dropped} of {total} cells dropped (zero area or normal)")
    args.out.with_name(args.out.name + ".manifest.tsv").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
