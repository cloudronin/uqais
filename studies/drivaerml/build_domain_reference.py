"""Build the domain check's reference data, and reproduce the authors' isolation scores.

    python studies/drivaerml/build_domain_reference.py fetch --cache DIR [--rate 5M] [--local DIR]
    python studies/drivaerml/build_domain_reference.py build --cache DIR

fetch: for each of the 484 public cars, download drivaer_N.stl at the pinned dataset revision
(one at a time, at --rate), check its SHA-256 against Hugging Face's LFS id, sample 10,000 surface
points the authors' way, keep the points (120 KB) and the bounding-box diagonal, and delete the STL.
It resumes where it stopped. --local DIR reuses run_N/drivaer_N.stl files already on disk.
About 68.9 GB goes over the network; at most one STL (about 140 MB) is on disk at a time.

build: scale every cloud by the median bounding-box diagonal of the 484 cars, compute all
484 x 484 Chamfer distances, and compare every column of the authors' splits/chamfer_metrics.csv.
Then score every car against the 339 training cars only (a training car leaves itself out), and
write DIR/domain_reference.npz for domain_check.py, plus DIR/reproduction.txt.

Data: DrivAerML, Ashton et al., CC BY-SA 4.0. The point clouds are derived from it and carry the
same license. Needs numpy and scipy; curl for fetch.
"""
import argparse
import csv
import hashlib
import http.client
import io
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

import numpy as np
from scipy.spatial import cKDTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import domain_check as dc  # noqa: E402

DATASET = "neashton/drivaerml"
REV = "5d448b209bf654503c64ce7261c34fa125f46392"
HF = f"https://huggingface.co/datasets/{DATASET}"
CHAMFER_SHA = "6e5b859d246f7e9a144fe1719fb35335de3a6af6eec5ad45047d6da7cf46a0d7"
LICENSE = "CC BY-SA 4.0 (DrivAerML, Ashton et al. 2024, arXiv 2408.11969); derived point clouds, same license"
UA = {"User-Agent": "uqais-domain-check"}


def split():
    return json.loads((HERE / "split.json").read_text())


def public_runs(s):
    return sorted(int(r[4:]) for r in s["train"] + s["in_range"] + s["out_of_range"])


def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except (OSError, http.client.HTTPException):
            if i == tries - 1:
                raise
            time.sleep(10 * 2 ** i)


def authors_scores():
    raw = get(f"{HF}/resolve/{REV}/splits/chamfer_metrics.csv")
    if hashlib.sha256(raw).hexdigest() != CHAMFER_SHA:
        raise SystemExit("chamfer_metrics.csv does not match the pinned SHA-256")
    return {int(r["run"]): r for r in csv.DictReader(io.StringIO(raw.decode()))}


def cloud_path(cache, rid):
    return pathlib.Path(cache) / "clouds" / f"run_{rid}.npz"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(args):
    (pathlib.Path(args.cache) / "clouds").mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(args.cache) / "tmp.stl"
    runs = public_runs(split())
    todo = [r for r in runs if not cloud_path(args.cache, r).exists()]
    print(f"{len(runs) - len(todo)} of {len(runs)} clouds already cached; {len(todo)} to go", flush=True)
    for n, rid in enumerate(todo, 1):
        t0 = time.time()
        info = json.loads(get(f"https://huggingface.co/api/datasets/{DATASET}/tree/{REV}/run_{rid}"))
        ent = next(e for e in info if e["path"] == f"run_{rid}/drivaer_{rid}.stl")
        oid, size = ent["lfs"]["oid"], ent["lfs"]["size"]
        local = pathlib.Path(args.local) / f"run_{rid}" / f"drivaer_{rid}.stl" if args.local else None
        if local and local.exists() and local.stat().st_size == size and sha256_file(local) == oid:
            src = local
        else:
            subprocess.run(["curl", "-sfL", "--retry", "5", "--limit-rate", args.rate, "-A", UA["User-Agent"],
                            "-o", str(tmp), f"{HF}/resolve/{REV}/run_{rid}/drivaer_{rid}.stl"], check=True)
            if sha256_file(tmp) != oid:
                tmp.unlink()
                raise SystemExit(f"run_{rid}: SHA-256 does not match the LFS id {oid}")
            src = tmp
        tri = dc.read_stl(src)
        pts = dc.sample_surface(tri, dc.SAMPLES, dc.SEED + rid)
        np.savez(cloud_path(args.cache, rid), points=pts, bbox_diag=np.float64(dc.bbox_diag(tri)),
                 stl_sha256=oid, triangles=len(tri))
        if src == tmp:
            tmp.unlink()
        print(f"[{n}/{len(todo)}] run_{rid} {size / 1e6:.0f} MB {time.time() - t0:.0f} s", flush=True)


def build(args):
    s = split()
    runs = public_runs(s)
    missing = [r for r in runs if not cloud_path(args.cache, r).exists()]
    if missing:
        raise SystemExit(f"{len(missing)} clouds missing, e.g. run_{missing[0]}: run fetch first")
    z = {r: np.load(cloud_path(args.cache, r)) for r in runs}
    scale = float(np.median([float(z[r]["bbox_diag"]) for r in runs]))
    clouds = [z[r]["points"].astype(np.float32) / np.float32(scale) for r in runs]
    idx = {r: i for i, r in enumerate(runs)}

    mpath = pathlib.Path(args.cache) / f"matrix_{len(runs)}.npy"
    if mpath.exists():
        mat = np.load(mpath)
    else:
        trees = [cKDTree(c) for c in clouds]
        n = len(runs)
        mat = np.zeros((n, n), np.float32)
        t0 = time.time()
        for i in range(n):
            for j in range(i + 1, n):
                mat[i, j] = mat[j, i] = np.float32(dc.chamfer_rms(clouds[i], clouds[j], trees[i], trees[j]))
            if i % 20 == 0:
                print(f"  row {i}/{n} {time.time() - t0:.0f} s", flush=True)
        np.save(mpath, mat)

    # 1. Reproduce every column of the authors' table over all 484 cars.
    a = authors_scores()
    n = len(runs)
    means = mat.sum(axis=1) / (n - 1)
    med = int(np.argmin(means))
    cols = {"nearest_neighbor_chamfer": [], "mean_10_nn_chamfer": [], "mean_all_chamfer": [], "medoid_chamfer": [],
            "ood_score": []}
    for r in runs:
        i = idx[r]
        d = np.sort(np.delete(mat[i], i))
        ours = {"nearest_neighbor_chamfer": float(d[0]), "mean_10_nn_chamfer": float(np.mean(d[:10])),
                "mean_all_chamfer": float(means[i]), "medoid_chamfer": float(mat[i, med])}
        ours["ood_score"] = ours["mean_10_nn_chamfer"]
        for k in cols:
            cols[k].append(abs(ours[k] / float(a[r][k]) - 1) if float(a[r][k]) else abs(ours[k]))
    lines = [f"Reproduction of splits/chamfer_metrics.csv (sha256 {CHAMFER_SHA[:12]}...) over {n} cars",
             f"scale (median bbox diagonal of {n} cars): {scale:.6f}",
             f"medoid: ours run_{runs[med]}, authors run_{a[runs[0]]['medoid_run']}"]
    for k, v in cols.items():
        v = np.asarray(v)
        lines.append(f"  {k:26s} relative error: max {v.max():.2e}, median {np.median(v):.2e}, "
                     f"cars over 1e-4: {(v > 1e-4).sum()}")

    # 2. Scores against the 339 training cars only.
    tr = [idx[int(x[4:])] for x in s["train"]]
    train_only = {}
    for r in runs:
        i = idx[r]
        d = [mat[i, j] for j in tr if j != i]
        train_only[r] = dc.knn_score(d, dc.K)
    sets = {name: np.array([train_only[int(x[4:])] for x in s[name]]) for name in ("train", "in_range", "out_of_range")}
    for name, v in sets.items():
        lines.append(f"train-only score, {name:12s} ({len(v):3d} cars): min {v.min():.6f}  median {np.median(v):.6f}  "
                     f"max {v.max():.6f}")
    meta = {"dataset": DATASET, "revision": REV, "license": LICENSE, "samples": dc.SAMPLES, "seed": "42 + run number",
            "k": dc.K, "scale": scale, "metric": "symmetric Chamfer RMS", "reference_cars": "the 339 training cars",
            "train_runs": s["train"], "matrix_sha256": hashlib.sha256(mat.tobytes()).hexdigest()}
    out = pathlib.Path(args.cache) / "domain_reference.npz"
    np.savez_compressed(out, meta=json.dumps(meta), train_clouds=np.stack([clouds[i] for i in tr]),
                        scores_train=sets["train"], scores_in_range=sets["in_range"],
                        scores_out_of_range=sets["out_of_range"],
                        all_runs=np.array(runs), train_only_scores=np.array([train_only[r] for r in runs]))
    lines.append(f"wrote {out.name}: {out.stat().st_size / 1e6:.1f} MB")
    text = "\n".join(lines) + "\n"
    (pathlib.Path(args.cache) / "reproduction.txt").write_text(text)
    print(text, end="")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--cache", required=True)
    f.add_argument("--rate", default="5M", help="curl --limit-rate, e.g. 5M")
    f.add_argument("--local", help="directory with run_N/drivaer_N.stl files to reuse")
    b = sub.add_parser("build")
    b.add_argument("--cache", required=True)
    args = ap.parse_args()
    os.nice(10)
    {"fetch": fetch, "build": build}[args.cmd](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
