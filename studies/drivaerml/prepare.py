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

Writes <out-dir>/<run>.npz, and <out-dir>.manifest.tsv beside it with the SHA-256 and the seconds
for every car. --jobs N converts N cars at a time.
The manifest sits outside <out-dir> because DoMINO refuses a data folder holding anything but .npz.
"""
import argparse
import hashlib
import multiprocessing
import os
import pathlib
import sys
import time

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
    part = out / f"run_{n}.npz.part"
    with open(part, "wb") as f:  # write whole, then rename: a bump never leaves a half-written .npz
        np.savez(f, **arrays)
    os.replace(part, dest)
    return dest, int((~keep).sum()), int(len(keep))


def _one(job):
    data, run, out, skip_existing = job
    t0 = time.perf_counter()
    dest = out / f"run_{run.replace('run_', '')}.npz"
    if skip_existing and dest.exists():  # finished before a restart
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        return run, dest, -1, -1, 0.0, digest
    dest, dropped, total = convert(data, run, out)
    seconds = time.perf_counter() - t0
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    return run, dest, dropped, total, seconds, digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=pathlib.Path)
    ap.add_argument("ids", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--jobs", type=int, default=1, help="cars converted at the same time (default 1)")
    ap.add_argument("--skip-existing", action="store_true",
                    help="keep .npz files already written (after a restart); their cell counts show as -1")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    runs = ["run_" + r.strip().replace("run_", "") for r in args.ids.read_text().split()]
    jobs = [(args.data, run, args.out, args.skip_existing) for run in runs]
    t0 = time.perf_counter()
    if args.jobs > 1:
        with multiprocessing.get_context("spawn").Pool(args.jobs) as pool:
            results = pool.map(_one, jobs, chunksize=1)
    else:
        results = [_one(j) for j in jobs]
    lines = ["run\tfile\tbytes\tsha256\tcells_dropped\tcells_total\tseconds"]
    for run, dest, dropped, total, seconds, digest in results:
        lines.append(f"{run}\t{dest.name}\t{dest.stat().st_size}\t{digest}\t{dropped}\t{total}\t{seconds:.2f}")
        print(f"{run}: {dest.stat().st_size / 1e6:.0f} MB in {seconds:.1f} s,"
              f" {dropped} of {total} cells dropped (zero area or normal)")
    wall = time.perf_counter() - t0
    print(f"{len(results)} cars in {wall:.1f} s wall with {args.jobs} job(s)")
    args.out.with_name(args.out.name + ".manifest.tsv").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
