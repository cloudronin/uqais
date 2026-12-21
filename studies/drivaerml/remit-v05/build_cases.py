"""Build the DrivAerML case file steps 4 to 7 read, and fill what the round needs from it.

    python -I studies/drivaerml/remit-v05/build_cases.py                      # real data, needs huggingface.co
    python -I studies/drivaerml/remit-v05/build_cases.py --geo G.csv --chamfer C.csv   # the same tables, local
    python -I studies/drivaerml/remit-v05/build_cases.py --synthetic --root DIR        # offline dry run only

Real mode downloads two tables from the DrivAerML dataset at the pinned revision and checks each SHA-256:
geo_parameters_all.csv (the 16 shape parameters of every car) and splits/chamfer_metrics.csv (the authors'
isolation score, `ood_score`). It joins them with our DoMINO full run's predictions on the 145 held-out cars
(fullrun-results/data/predictions.jsonl, SHA-256 checked) and the shared split's parts (studies/splits/
drivaerml.json), then writes:

- cases/drivaerml.csv: one row per held-out car: run, stratum, part, outside_box, the 16 parameters,
  isolation, pred and truth (Cd), synthetic (0).
- training-ranges.json: each parameter's minimum and maximum over the 339 training cars, and theirs isolation span.
- round/owner.json: the training_ranges line, if it still holds the <<OWNER: ...>> placeholder.
- reference.remit.json: reference-reviewer.json merged with the owner's part, validity at the training ranges.

It checks the join two ways before writing: the out-of-range cars outside the training box must be exactly the
22 that studies/drivaerml/split.json lists (its rule covers out-of-range cars only), and every in-range car must score below, and every out-of-range car above,
0.008295, the midpoint of split.json's rounded edges 0.008292 and 0.008298. Either failing stops it.

--synthetic makes up the parameters and isolation scores (real errors, strata, parts and outside-box cars;
made-up values for everything the dataset tables carry) and writes every output under --root, never into
the repo. Its case file says synthetic = 1 on every row. It exists to test the pipeline offline. No paid
API is called. DrivAerML is CC BY-SA 4.0 (Ashton et al. 2024); files built from it carry that licence.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import random
import shutil
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REV = "5d448b209bf654503c64ce7261c34fa125f46392"
HF = f"https://huggingface.co/datasets/neashton/drivaerml/resolve/{REV}"
TABLES = {"geo": ("geo_parameters_all.csv", "2d4e8b3f166d1facab2a38821af2c3cc1dbba47cfbb7bf0814e3e0bf1fe3e829"),
          "chamfer": ("splits/chamfer_metrics.csv", "6e5b859d246f7e9a144fe1719fb35335de3a6af6eec5ad45047d6da7cf46a0d7")}
PREDICTIONS = REPO / "studies/drivaerml/fullrun-results/data/predictions.jsonl"
PREDICTIONS_SHA = "558fa7d4cdab66ff7e2dade4d140462827e2e508d4751653ea5e78e8f508973a"
SPLIT_V1 = REPO / "studies/splits/drivaerml.json"
AUTHORS_SPLIT = REPO / "studies/drivaerml/split.json"
IN_MAX, OUT_MIN = 0.008292, 0.008298   # split.json, rounded to 6 decimals
SEPARATOR = 0.008295                  # midpoint: full-precision scores sit either side of it
PARAMS = ["Vehicle_Length", "Vehicle_Width", "Vehicle_Height", "Front_Overhang", "Front_Planview", "Hood_Angle",
          "Approach_Angle", "Windscreen_Angle", "Greenhouse_Tapering", "Backlight_Angle", "Decklid_Height",
          "Rearend_tapering", "Rear_Overhang", "Rear_Diffusor_Angle", "Vehicle_Ride_Height", "Vehicle_Pitch"]
PLACEHOLDER = "<<OWNER:"


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch(name, local=None):
    fname, pin = TABLES[name]
    if local:
        raw = Path(local).read_bytes()
    else:
        req = urllib.request.Request(f"{HF}/{fname}", headers={"User-Agent": "uqais-build-cases"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
        except OSError as e:
            raise SystemExit(f"could not download {fname} ({e}). Download it yourself and pass it with --{name}:\n"
                             f"  curl -L -o {Path(fname).name} {HF}/{fname}") from e
    if sha256(raw) != pin:
        raise SystemExit(f"{fname} does not match its pinned SHA-256 {pin[:12]}...; stopping")
    return raw


def parse_geo(raw):
    lines = [x for x in raw.decode().splitlines() if x.strip()]
    rows = list(csv.DictReader(io.StringIO("\n".join(lines)), skipinitialspace=True))
    key = next(k for k in rows[0] if k.strip().lower() == "run")
    missing = [p for p in PARAMS if p not in rows[0]]
    if missing:
        raise SystemExit(f"geo table lacks columns {missing}")
    return {f"run_{int(float(r[key]))}": {p: float(r[p]) for p in PARAMS} for r in rows}


def parse_chamfer(raw):
    return {f"run_{int(float(r['run']))}": float(r["ood_score"]) for r in csv.DictReader(io.StringIO(raw.decode()))}


def synthetic_tables(authors, seed=20261221):
    """Made-up parameters and scores that keep the real structure: training cars fill [-1, 1] on every
    parameter; each held-out car named outside the box is outside on exactly its named parameters."""
    rng = random.Random(seed)
    outside = authors["subgroup_outside_parameter_box"]["parameters_outside"]
    geo, iso = {}, {}
    for r in authors["train"]:
        geo[r] = {p: rng.uniform(-1, 1) for p in PARAMS}
        iso[r] = rng.uniform(0.00725, 0.00860)
    for p in PARAMS:   # pin the box at exactly [-1, 1]
        geo[authors["train"][0]][p], geo[authors["train"][1]][p] = -1.0, 1.0
    for r in authors["in_range"] + authors["out_of_range"]:
        geo[r] = {p: rng.uniform(-0.95, 0.95) for p in PARAMS}
        for p in outside.get(r, []):
            geo[r][p] = rng.choice([-1.0, 1.0]) * rng.uniform(1.02, 1.15)
        iso[r] = rng.uniform(0.00750, IN_MAX) if r in authors["in_range"] else rng.uniform(OUT_MIN, 0.011422)
    iso["run_311"] = 0.0082979   # like the real table: just under split.json's rounded 0.008298
    for r in ("run_8", "run_32", "run_419", "run_423"):   # like the real table: in range, yet outside the box
        geo[r]["Vehicle_Pitch"] = 1.03
    return geo, iso


def build(geo, iso, synthetic):
    if sha256(PREDICTIONS.read_bytes()) != PREDICTIONS_SHA:
        raise SystemExit("predictions.jsonl does not match its recorded SHA-256; stopping")
    preds = {json.loads(x)["run"]: json.loads(x) for x in PREDICTIONS.read_text().splitlines() if x.strip()}
    authors = json.loads(AUTHORS_SPLIT.read_text())
    split = json.loads(SPLIT_V1.read_text())
    part_of = {r: part for part, ids in split["parts"].items() for r in ids}
    train = authors["train"]
    held = authors["in_range"] + authors["out_of_range"]
    if sorted(held) != sorted(preds) or sorted(held) != sorted(part_of):
        raise SystemExit("predictions, split parts and the authors' held-out lists name different cars")
    lost = [r for r in train + held if r not in geo or r not in iso]
    if lost:
        raise SystemExit(f"{len(lost)} cars missing from the dataset tables, e.g. {lost[:3]}")
    ranges = {p: [min(geo[r][p] for r in train), max(geo[r][p] for r in train)] for p in PARAMS}
    rows = []
    for r in sorted(held, key=lambda x: int(x.split("_")[1])):
        out = [p for p in PARAMS if not ranges[p][0] <= geo[r][p] <= ranges[p][1]]
        rows.append({"run": r, "stratum": "in_range" if r in authors["in_range"] else "out_of_range",
                     "part": part_of[r], "outside_box": int(bool(out)), **{p: geo[r][p] for p in PARAMS},
                     "isolation": iso[r], "pred": preds[r]["cd_predicted"], "truth": preds[r]["cd_reference"],
                     "synthetic": int(synthetic)})
    # the two join checks
    # split.json's subgroup rule covers out-of-range cars only, so compare those; in-range cars outside the
    # box are kept in the case file (outside_box = 1) and reported
    ours = sorted(x["run"] for x in rows if x["outside_box"] and x["stratum"] == "out_of_range")
    in_range_out = sorted(x["run"] for x in rows if x["outside_box"] and x["stratum"] == "in_range")
    theirs = sorted(authors["subgroup_outside_parameter_box"]["runs"])
    if ours != theirs:
        raise SystemExit(f"out-of-range cars outside the box do not match split.json: ours {len(ours)}, listed {len(theirs)}; "
                         f"only ours {sorted(set(ours) - set(theirs))[:5]}, only listed {sorted(set(theirs) - set(ours))[:5]}")
    # split.json gives the edges rounded to 6 decimals (run_311 scores just under 0.008298 at full precision),
    # so test each car against the midpoint
    bad = [x["run"] for x in rows if (x["stratum"] == "in_range") != (x["isolation"] < SEPARATOR)]
    if bad:
        raise SystemExit(f"{len(bad)} cars' isolation scores disagree with their stratum, e.g. {bad[:3]}")
    tr_iso = [iso[r] for r in train]
    return rows, {"parameters": ranges, "isolation_training": [min(tr_iso), max(tr_iso)],
                  "training_cars": len(train), "held_out_cars": len(rows), "outside_box": len(ours) + len(in_range_out),
                  "outside_box_out_of_range": len(ours), "outside_box_in_range": in_range_out,
                  "synthetic": synthetic,
                  "sources": {"geo": TABLES["geo"], "chamfer": TABLES["chamfer"], "revision": REV,
                              "predictions_sha256": PREDICTIONS_SHA}}


def ranges_line(tr):
    parts = [f"{p} {lo:.6g} to {hi:.6g}" for p, (lo, hi) in tr["parameters"].items()]
    lo, hi = tr["isolation_training"]
    return (f"{tr['training_cars']} cars. Each parameter's minimum to maximum over the training cars, in the units "
            f"of the dataset's parameter table: " + "; ".join(parts) + f". The training cars' isolation scores run "
            f"from {lo:.6g} to {hi:.6g}.")


def reference_form(root, tr):
    from uqais import remit
    owner = json.loads((root / "round" / "remit-owner.json").read_text())
    rev = json.loads((HERE / "reference-reviewer.json").read_text())
    rev.pop("_about", None)
    rev = copy.deepcopy(rev)
    rev["range"]["validity"] = [{"coordinate": p, "min": lo, "max": hi, "status": "claimed",
                                 "why": "The 339 training cars' minimum and maximum."}
                                for p, (lo, hi) in tr["parameters"].items()]
    form = remit.merge(owner, rev, {"kind": "agent", "name": "Claude, dry-run reference written Dec 21, 2026",
                                    "version": "v0.5", "run": "D-ref"})
    errs = remit.errors(remit.check(form))
    if errs:
        raise SystemExit("reference REMIT fails the check: " + "; ".join(f"{e.code} {e.path} {e.message}" for e in errs))
    return form


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--geo", help="local copy of geo_parameters_all.csv (SHA-256 still checked)")
    ap.add_argument("--chamfer", help="local copy of splits/chamfer_metrics.csv (SHA-256 still checked)")
    ap.add_argument("--synthetic", action="store_true", help="made-up tables, for an offline dry run")
    ap.add_argument("--root", type=Path, help="with --synthetic: write everything under this folder")
    args = ap.parse_args(argv)
    authors = json.loads(AUTHORS_SPLIT.read_text())
    if args.synthetic:
        if not args.root:
            raise SystemExit("--synthetic needs --root, so nothing synthetic lands in the repo")
        root = args.root.resolve()
        if root == HERE or HERE in root.parents:
            raise SystemExit("--root must be outside the repo folder")
        (root / "round").mkdir(parents=True, exist_ok=True)
        for f in (HERE / "round").iterdir():
            if f.is_file():
                shutil.copy2(f, root / "round" / f.name)
        geo, iso = synthetic_tables(authors)
    else:
        root = HERE
        geo, iso = parse_geo(fetch("geo", args.geo)), parse_chamfer(fetch("chamfer", args.chamfer))
    rows, tr = build(geo, iso, args.synthetic)
    (root / "cases").mkdir(exist_ok=True)
    with (root / "cases" / "drivaerml.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (root / "training-ranges.json").write_text(json.dumps(tr, indent=1) + "\n")
    owner_path = root / "round" / "owner.json"
    owner = json.loads(owner_path.read_text())
    if PLACEHOLDER in owner["training_ranges"]:
        owner["training_ranges"] = ranges_line(tr)
        owner_path.write_text(json.dumps(owner, indent=2, ensure_ascii=False) + "\n")
        filled = "filled"
    else:
        filled = "left as it was (already filled; the pre-registration may hold it)"
        if owner["training_ranges"] != ranges_line(tr):
            print("WARNING: owner.json's training ranges differ from what the tables give", file=sys.stderr)
    (root / "reference.remit.json").write_text(json.dumps(reference_form(root, tr), indent=1, ensure_ascii=False) + "\n")
    n = {(r["stratum"], r["part"]): 0 for r in rows}
    for r in rows:
        n[(r["stratum"], r["part"])] += 1
    print(f"{'SYNTHETIC ' if args.synthetic else ''}cases: {len(rows)} cars to {root / 'cases' / 'drivaerml.csv'}; "
          f"{tr['outside_box_out_of_range']} out-of-range cars outside the training box (matches split.json), "
          f"plus {len(tr['outside_box_in_range'])} in-range cars outside it; strata and isolation agree")
    print("parts: " + ", ".join(f"{s} {p} {k}" for (s, p), k in sorted(n.items())))
    print(f"owner.json training ranges: {filled}; reference.remit.json written and passes the REMIT check")


if __name__ == "__main__":
    main()
