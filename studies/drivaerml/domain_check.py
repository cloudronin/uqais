"""Domain check for work package E: how far is a car's surface from the 339 training cars?

    python studies/drivaerml/domain_check.py car.stl [--reference REF.npz] [--analysis analysis.json]

The score is the dataset authors' isolation score (splits/compute_chamfer_splits.py at the pinned
dataset revision), measured against the 339 training cars only:

- sample 10,000 points on the STL surface, area-weighted, numpy seed 42 + run number (42 for a new car),
- no recentering; divide by one fixed scale, the median bounding-box diagonal of the 484 public cars,
- symmetric Chamfer RMS distance to each training car: sqrt((mean d(a->b)^2 + mean d(b->a)^2) / 2),
- score = mean of the 10 smallest distances. A training car leaves itself out.

The output gives the score, where it falls against the training, in-range and out-of-range cars,
and a zone (step 4 of the framework, fixed in domain-check-prereg.md before any held-out result):
"inside the measured range" up to the highest in-range car's score; "beyond the measured range,
inside the tested range" up to the most isolated held-out car; "not assessed" past that. The zone
edges come from the scores alone. A drag-error bound is attached only with --analysis (the output of
domain_check_analysis.py on the 145 held-out cars); without it the bound is "not assessed".

The reference file (REF.npz) holds the 339 training clouds and the scores of all 484 public cars
against them. It is built by build_domain_reference.py and is derived from DrivAerML (CC BY-SA 4.0).
With no --reference (and no UQAIS_DRIVAERML_REF), it is downloaded on first use from the uqais data
release drivaerml-domaincheck-ref-v1 into the cache (UQAIS_CACHE_DIR, default ~/.cache/uqais), and
refused unless its SHA-256 matches REF_SHA256. A local path you give is used as given; the output
says whether it matches the release.
Needs numpy and scipy only. Reads binary and ASCII STL.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import sys
import urllib.request

import numpy as np
from scipy.spatial import cKDTree

SAMPLES = 10_000
SEED = 42
K = 10
REF_TAG = "drivaerml-domaincheck-ref-v1"
REF_FILE = "domain_reference.npz"
REF_URL = f"https://github.com/cloudronin/uqais/releases/download/{REF_TAG}/{REF_FILE}"
REF_SHA256 = "745dde02deecd6be898c7cac42b56ff12c0570652789a03777aeb8ada5601ec2"
REF_ENV = "UQAIS_DRIVAERML_REF"
LABEL_IN = "inside the measured range"
LABEL_BEYOND = "beyond the measured range, inside the tested range"
LABEL_NA = "not assessed"


def read_stl(path):
    """Triangles of an STL file as an (n, 3, 3) float64 array, in file order."""
    with open(path, "rb") as f:
        head = f.read(84)
        if len(head) == 84:
            n = int(np.frombuffer(head[80:84], "<u4")[0])
            f.seek(0, 2)
            if f.tell() == 84 + 50 * n:
                f.seek(84)
                rec = np.frombuffer(f.read(50 * n), np.dtype([("nv", "<f4", (12,)), ("attr", "<u2")]))
                return rec["nv"][:, 3:].reshape(n, 3, 3).astype(np.float64)
    with open(path, "r", errors="replace") as f:
        v = [line.split()[1:4] for line in f if line.lstrip().startswith("vertex")]
    if not v or len(v) % 3:
        raise ValueError(f"{path}: not a readable STL")
    return np.asarray(v, np.float64).reshape(-1, 3, 3)


def sample_surface(tri, count=SAMPLES, seed=SEED):
    """Area-weighted surface points, the same draws as the authors' sample_mesh_surface()."""
    rng = np.random.default_rng(seed)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    areas = np.sqrt((cross * cross).sum(axis=1)) / 2.0
    total = float(areas.sum())
    if not math.isfinite(total) or total <= 0.0:
        raise ValueError("mesh surface area is zero or invalid")
    t = tri[rng.choice(len(tri), size=count, replace=True, p=areas / total)]
    u, v = rng.random(count), rng.random(count)
    out = (u + v) > 1.0
    u[out], v[out] = 1.0 - u[out], 1.0 - v[out]
    pts = t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + v[:, None] * (t[:, 2] - t[:, 0])
    return pts.astype(np.float32)


def bbox_diag(tri):
    flat = tri.reshape(-1, 3)
    return float(np.linalg.norm(flat.max(axis=0).astype(np.float32) - flat.min(axis=0).astype(np.float32)))


def chamfer_rms(a, b, tree_a=None, tree_b=None):
    """Symmetric Chamfer RMS distance between two point clouds."""
    ab, _ = (tree_b or cKDTree(b)).query(a, k=1)
    ba, _ = (tree_a or cKDTree(a)).query(b, k=1)
    return float(np.sqrt(0.5 * (np.mean(ab * ab) + np.mean(ba * ba))))


def knn_score(dists, k=K):
    d = np.sort(np.asarray(dists, np.float64))
    return float(np.mean(d[:k]))


def score_cloud(cloud, ref_clouds, ref_trees=None, k=K, skip=None):
    """Mean Chamfer RMS to the k nearest reference clouds. skip: index of the car itself, if it is one."""
    tree = cKDTree(cloud)
    d = [chamfer_rms(cloud, r, tree, ref_trees[i] if ref_trees else None)
         for i, r in enumerate(ref_clouds) if i != skip]
    return knn_score(d, k)


def place(score, ref_scores):
    """Share of each set's cars at or below this score (an empirical percentile)."""
    return {name: {"cars": len(s), "share_at_or_below": round(float(np.mean(np.asarray(s) <= score)), 4)}
            for name, s in ref_scores.items()}


def zone(score, in_max, tested_max):
    """Zone from the scores alone: in_max = highest in-range score, tested_max = most isolated held-out car."""
    return LABEL_IN if score <= in_max else LABEL_BEYOND if score <= tested_max else LABEL_NA


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cache_dir():
    return pathlib.Path(os.environ.get("UQAIS_CACHE_DIR") or pathlib.Path.home() / ".cache" / "uqais")


def fetch_reference(url=REF_URL, sha256=REF_SHA256, cache=None):
    """The release file, from the cache or downloaded once. Refused (and deleted) on a hash mismatch."""
    dest = pathlib.Path(cache or cache_dir()) / REF_TAG / REF_FILE
    if dest.exists():
        if sha256_file(dest) == sha256:
            return dest
        dest.unlink()  # a bad cached copy is never used; fetch it again
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "uqais-domain-check"}),
                                    timeout=120) as r, open(part, "wb") as f:
            for b in iter(lambda: r.read(1 << 20), b""):
                f.write(b)
        got = sha256_file(part)
        if got != sha256:
            raise ValueError(f"refused {url}: SHA-256 {got} is not the expected {sha256}")
        part.replace(dest)
    finally:
        if part.exists():
            part.unlink()
    return dest


def resolve_reference(path=None):
    """(path, how it was found). A path given here or in UQAIS_DRIVAERML_REF is used as given."""
    given = path or os.environ.get(REF_ENV)
    if given:
        return pathlib.Path(given), "local file"
    return fetch_reference(), f"release {REF_TAG}, SHA-256 checked"


def load_reference(path):
    z = np.load(path, allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    clouds = z["train_clouds"]
    sets = {name: z[f"scores_{name}"] for name in ("train", "in_range", "out_of_range")}
    return meta, clouds, sets


def check(stl_path, reference=None, seed=SEED, analysis=None):
    reference, source = resolve_reference(reference)
    ref_sha = sha256_file(reference)
    meta, clouds, sets = load_reference(reference)
    cloud = sample_surface(read_stl(stl_path), meta["samples"], seed) / np.float32(meta["scale"])
    trees = [cKDTree(c) for c in clouds]
    s = score_cloud(cloud, clouds, trees, meta["k"])
    in_max = float(np.max(sets["in_range"]))
    tested_max = float(max(np.max(sets["in_range"]), np.max(sets["out_of_range"])))
    if analysis:
        sys.path.insert(0, __file__.rsplit("/", 1)[0])
        import domain_check_analysis as dca
        with open(analysis) as f:
            bound = dca.bound_for(s, json.load(f))
    else:
        bound = {"bound_counts": None, "status": "not assessed",
                 "why": "no analysis of the 145 held-out cars given (--analysis)"}
    return {
        "score": {"value": round(s, 6), "status": "measured",
                  "measure": "mean symmetric Chamfer RMS distance to the 10 nearest of the 339 training cars"},
        "placement": {"value": place(s, sets), "status": "measured",
                      "note": "share of each set's cars whose own score (training cars leave themselves out) "
                              "is at or below this one"},
        "zone": {"value": zone(s, in_max, tested_max), "inside_up_to": round(in_max, 6),
                 "tested_up_to": round(tested_max, 6), "status": "measured"},
        "drag_error_bound": bound,
        "reference": {"dataset": meta["dataset"], "revision": meta["revision"], "license": meta["license"],
                      "file": str(reference), "source": source, "sha256": ref_sha,
                      "matches_release": ref_sha == REF_SHA256},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stl")
    ap.add_argument("--reference", help=f"local reference .npz (or set {REF_ENV}); default: download the "
                                        f"release {REF_TAG} once and check its SHA-256")
    ap.add_argument("--seed", type=int, default=SEED, help="sampling seed; the authors used 42 + run number")
    ap.add_argument("--analysis", help="analysis.json from domain_check_analysis.py, for a drag-error bound")
    args = ap.parse_args()
    print(json.dumps(check(args.stl, args.reference, args.seed, args.analysis), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
