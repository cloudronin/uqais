"""Re-run the measured parts of the work package E gate (E0.1 to E0.3) from pinned public files.

Costs $0. Downloads about 300 KB of small tables at pinned revisions, plus one file listing per
car if you pass --sizes (484 small API calls, no data files). Nothing is rented and nothing large
is downloaded. Standard library only.

    python studies/drivaerml/e0_checks.py            # splits, envelope, NVIDIA list, drag reference
    python studies/drivaerml/e0_checks.py --sizes    # also sums the surface download size

The output of the last run is in e0_checks.out.txt next to this file.
"""
import argparse
import csv
import hashlib
import io
import json
import statistics as st
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# Pinned revisions. Change these only on purpose, and re-run.
DATASET = "neashton/drivaerml"
DATASET_REV = "5d448b209bf654503c64ce7261c34fa125f46392"  # Hugging Face, last modified 2026-09-13
CFD_REPO = "NVIDIA/physicsnemo-cfd"
CFD_REV = "06846c9fbc08b8e82551841897b5294f7e5ef82d"  # main on 2026-12-06
CHECKPOINT = "nvidia/domino_drivaerml"
CHECKPOINT_REV = "35b1bf1edafdaa2600d16182825890cd51c07427"  # created 2026-04-29

HF = f"https://huggingface.co/datasets/{DATASET}/resolve/{DATASET_REV}"
GH = f"https://raw.githubusercontent.com/{CFD_REPO}/{CFD_REV}"
FILES = {
    "manifest": f"{HF}/splits/manifest.json",
    "chamfer": f"{HF}/splits/chamfer_metrics.csv",
    "geo": f"{HF}/geo_parameters_all.csv",
    "force": f"{HF}/force_mom_all.csv",
    "force_constref": f"{HF}/force_mom_constref_all.csv",
    "nv_train": f"{GH}/workflows/benchmarking/drivaer_ml_files/train.csv",
    "nv_val": f"{GH}/workflows/benchmarking/drivaer_ml_files/validation.csv",
}
# Reference values from the DrivAerML paper, Table 3 (arXiv 2408.11969).
U_INF, RHO, A_CONST = 38.889, 1.0, 2.17


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "uqais-e0-check"}), timeout=60) as r:
        return r.read()


def table(raw):
    lines = [line for line in raw.decode().splitlines() if line.strip()]
    return list(csv.DictReader(io.StringIO("\n".join(lines)), skipinitialspace=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", action="store_true", help="also list every car's files to sum download size")
    args = ap.parse_args()

    raw = {k: get(u) for k, u in FILES.items()}
    print("== Pinned inputs (SHA-256)")
    print(f"dataset {DATASET}@{DATASET_REV}")
    print(f"benchmark lists {CFD_REPO}@{CFD_REV}")
    for k, u in FILES.items():
        print(f"  {hashlib.sha256(raw[k]).hexdigest()}  {u.split('/', 7)[-1]}")

    m = json.loads(raw["manifest"])
    run = lambda s: int(str(s).replace("run_", ""))  # noqa: E731
    ids = lambda key: [run(x) for x in m[key]]  # noqa: E731

    print("\n== E0.1 Split families in splits/manifest.json")
    fams = sorted({k.rsplit("_", 1)[0] for k in m})
    for f in fams:
        tr, va, te = (set(ids(f"{f}_{s}")) for s in ("train", "val", "test"))
        overlap = len(tr & va) + len(tr & te) + len(va & te)
        print(f"  {f:16s} train {len(tr):3d}  val {len(va):3d}  test {len(te):3d}  overlap {overlap}  union {len(tr | va | te)}")

    geo_rows = table(raw["geo"])
    pkeys = [k for k in geo_rows[0] if k.strip().lower() != "run"]
    geo = {int(r["Run"]): [float(r[k]) for k in pkeys] for r in geo_rows}

    def box(train):
        return [(min(geo[i][j] for i in train), max(geo[i][j] for i in train)) for j in range(len(pkeys))]

    def n_out(i, b):
        return sum(1 for j, (lo, hi) in enumerate(b) if not lo <= geo[i][j] <= hi)

    print(f"\n== E0.1 Held-out cars outside the training box of the {len(pkeys)} geometry parameters")
    for f in ("geometry", "high_drag", "low_drag", "rear_separation", "full"):
        b = box(ids(f"{f}_train"))
        ov = [n_out(i, b) for i in ids(f"{f}_val")]
        ot = [n_out(i, b) for i in ids(f"{f}_test")]
        print(f"  {f:16s} val {sum(o > 0 for o in ov):2d}/{len(ov)}   test {sum(o > 0 for o in ot):2d}/{len(ot)}"
              f"   (most parameters outside for one test car: {max(ot)})")

    score = {int(r["run"]): float(r["ood_score"]) for r in table(raw["chamfer"])}
    print("\n== E0.1 Geometry split: STL-surface isolation score (mean Chamfer distance to 10 nearest public cars)")
    for s in ("train", "val", "test"):
        xs = [score[i] for i in ids(f"geometry_{s}")]
        print(f"  geometry_{s:5s} n={len(xs):3d}  min {min(xs):.6f}  median {st.median(xs):.6f}  max {max(xs):.6f}")
    print(f"  in range: score <= {max(score[i] for i in ids('geometry_train') + ids('geometry_val')):.6f};"
          f"  out of range: score >= {min(score[i] for i in ids('geometry_test')):.6f}")

    nv = {}
    for k, name in (("nv_train", "train"), ("nv_val", "validation")):
        for r in table(raw[k]):
            nv[int(r["run_idx"])] = (float(r["drag"]), name)
    nv_train = {i for i, v in nv.items() if v[1] == "train"}
    nv_val = {i for i, v in nv.items() if v[1] == "validation"}
    force = {int(r["run"]): float(r["cd"]) for r in table(raw["force"])}
    force_c = {int(r["run"]): float(r["cd"]) for r in table(raw["force_constref"])}

    print("\n== E0.2 NVIDIA's named list in PhysicsNeMo-CFD (workflows/benchmarking/drivaer_ml_files)")
    print(f"  train {len(nv_train)}  validation {len(nv_val)}  overlap {len(nv_train & nv_val)}"
          f"  same 484 cars as the force table: {set(nv) == set(force)}")
    order = sorted(force, key=force.get)
    rank = {i: k for k, i in enumerate(order)}
    n = len(order)
    lo = sum(rank[i] < 0.1 * n for i in nv_val)
    hi = sum(rank[i] >= 0.9 * n for i in nv_val)
    print(f"  validation cars in the lowest 10% of Cd: {lo}; in the highest 10%: {hi}")
    for f in ("geometry", "high_drag", "low_drag", "full"):
        te = set(ids(f"{f}_test"))
        print(f"  NVIDIA train holds {len(nv_train & te):2d} of the {len(te)} cars in {f}_test")

    print("\n== E0.3 What NVIDIA's 'drag' column is")
    for name, cd in (("force_mom_constref (A = 2.17 m^2)", force_c), ("force_mom (per-car A)", force)):
        qa = [nv[i][0] / cd[i] for i in nv]
        print(f"  drag / Cd from {name}: median {st.median(qa):.3f} N,"
              f" spread {(max(qa) - min(qa)) / st.median(qa):.4%}")
    print(f"  paper Table 3: 0.5 * rho * U^2 * A = 0.5 * {RHO} * {U_INF}^2 * {A_CONST} = {0.5 * RHO * U_INF ** 2 * A_CONST:.3f} N")

    if args.sizes:
        print("\n== Surface download size (file listings only, no data downloaded)")
        cars = sorted(force)

        def listing(i):
            url = f"https://huggingface.co/api/datasets/{DATASET}/tree/{DATASET_REV}/run_{i}"
            files = {x["path"].rsplit("/", 1)[-1]: x.get("size", 0) for x in json.loads(get(url)) if x["type"] == "file"}
            vol = sum(v for k, v in files.items() if k.startswith(f"volume_{i}.vtu"))
            return i, files[f"drivaer_{i}.stl"], files[f"boundary_{i}.vtp"], vol

        with ThreadPoolExecutor(12) as pool:
            sizes = {i: (s, b, v) for i, s, b, v in pool.map(listing, cars)}
        tot = lambda keys, which: sum(sizes[i][j] for i in keys for j in which)  # noqa: E731
        print(f"  all {len(cars)} cars: stl {tot(cars, [0]) / 1e9:.1f} GB, boundary vtp {tot(cars, [1]) / 1e9:.1f} GB,"
              f" stl+vtp {tot(cars, [0, 1]) / 1e9:.1f} GB, volume {tot(cars, [2]) / 1e12:.1f} TB")
        print(f"  NVIDIA's 48 validation cars, stl+vtp: {tot(sorted(nv_val), [0, 1]) / 1e9:.1f} GB")
        for s in ("train", "val", "test"):
            print(f"  geometry_{s}, stl+vtp: {tot(ids(f'geometry_{s}'), [0, 1]) / 1e9:.1f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
