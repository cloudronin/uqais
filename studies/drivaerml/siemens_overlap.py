"""Which 48 cars could the Siemens paper (arXiv 2611.24843) have scored, and how many are our 48?

The paper's models were pretrained on 436 cars and scored on "the official 48-geometry DrivAerML
validation split" (its Appendix A). It names no list. Two public 48-car lists exist:
  - NVIDIA's validation list in PhysicsNeMo-CFD (436 train / 48 validation), and
  - the dataset authors' geometry_val (339 train / 48 val / 97 test), our in-range set.
This script compares them, from the same pinned files as e0_checks.py, and gives our full-run error
on any overlap. Standard library only, $0. Run from the repository root:
    python studies/drivaerml/siemens_overlap.py
"""
import csv, json, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e0_checks import FILES, get, table  # noqa: E402

raw = {k: get(FILES[k]) for k in ("manifest", "nv_train", "nv_val")}
m = json.loads(raw["manifest"])
ids = lambda key: {int(str(x).replace("run_", "")) for x in m[key]}  # noqa: E731
nv_tr = {int(r["run_idx"]) for r in table(raw["nv_train"])}
nv_va = {int(r["run_idx"]) for r in table(raw["nv_val"])}
g = {s: ids(f"geometry_{s}") for s in ("train", "val", "test")}

print(f"NVIDIA lists: train {len(nv_tr)}, validation {len(nv_va)}")
print(f"dataset authors' geometry split: train {len(g['train'])}, val {len(g['val'])}, test {len(g['test'])}")
print(f"NVIDIA validation 48 vs our in-range 48 (geometry_val): {len(nv_va & g['val'])} shared")
print(f"NVIDIA validation 48 in geometry_test: {len(nv_va & g['test'])}; in geometry_train: {len(nv_va & g['train'])}")
print(f"our in-range 48 that are in NVIDIA's 436 training cars: {len(nv_tr & g['val'])}")

per_car = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fullrun-results", "per_car.csv")
rows = {int(r["run"].replace("run_", "")): r for r in csv.DictReader(open(per_car))}
shared = sorted(nv_va & set(rows))
print(f"NVIDIA validation cars that our full run scored: {len(shared)}")
if shared:
    e = [abs(float(rows[i]["error_pct"])) for i in shared]
    print(f"  our mean abs drag error on them: {st.mean(e):.3f}%  median {st.median(e):.3f}%")
    print("  runs:", " ".join(f"run_{i}" for i in shared))
