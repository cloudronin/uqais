"""Write the frozen split for work package E (split.json), from pinned public files only.

    python studies/drivaerml/freeze_split.py            # writes studies/drivaerml/split.json
    python studies/drivaerml/freeze_split.py --check    # re-derives it and compares with the file

The split is the dataset authors' `geometry` family at the pinned dataset revision. This script
adds only what the spec asks the freeze to fix, each by a rule that involves no drag value:

- monitoring cars: 10 training cars whose loss is logged during training (DoMINO's validation
  folder). They are also trained on. They never pick the checkpoint: the last epoch is scored.
- pilot cars: 20 training cars for the GPU cost pilot. The pilot reports cost and timing only.
- subgroup: the out-of-range (test) cars that also leave the training cars' 16-parameter box.

Monitoring and pilot cars are the training cars in order of SHA-256("uqais-drivaerml-e:" + run ID):
the first 10 are the monitoring cars, the first 20 are the pilot cars. Nobody picks them by hand.

The epoch count was fixed by a rule (see "epochs" in the output) after the cost pilot and before
the full run: 500. The pilot reports no accuracy, so it could not steer it. The budget-stop rule
says which checkpoint is scored if the money runs out first: the last one saved, labeled
"stopped by budget". Repeat control: 5 held-out cars, picked by the same SHA-256 order.
"""
import argparse
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from e0_checks import DATASET, DATASET_REV, FILES, get, table  # noqa: E402

OUT = HERE / "split.json"
SALT = "uqais-drivaerml-e:"


def derive():
    raw = {k: get(FILES[k]) for k in ("manifest", "chamfer", "geo")}
    m = json.loads(raw["manifest"])
    num = lambda s: int(str(s).replace("run_", ""))  # noqa: E731
    train, val, test = (sorted(num(x) for x in m[f"geometry_{s}"]) for s in ("train", "val", "test"))
    assert not (set(train) & set(val) or set(train) & set(test) or set(val) & set(test))

    geo_rows = table(raw["geo"])
    pkeys = [k for k in geo_rows[0] if k.strip().lower() != "run"]
    geo = {int(r["Run"]): [float(r[k]) for k in pkeys] for r in geo_rows}
    box = [(min(geo[i][j] for i in train), max(geo[i][j] for i in train)) for j in range(len(pkeys))]
    outside = {i: [pkeys[j].strip() for j, (lo, hi) in enumerate(box) if not lo <= geo[i][j] <= hi] for i in test}
    subgroup = sorted(i for i, ps in outside.items() if ps)

    score = {int(r["run"]): float(r["ood_score"]) for r in table(raw["chamfer"])}
    in_max = max(score[i] for i in train + val)
    out_min = min(score[i] for i in test)

    key = lambda i: hashlib.sha256(f"{SALT}run_{i}".encode()).hexdigest()  # noqa: E731
    order = sorted(train, key=key)
    held_order = sorted(val + test, key=key)
    run = lambda i: f"run_{i}"  # noqa: E731
    return {
        "dataset": DATASET,
        "dataset_revision": DATASET_REV,
        "family": "geometry",
        "source_sha256": {k: hashlib.sha256(raw[k]).hexdigest() for k in raw},
        "train": [run(i) for i in train],
        "in_range": [run(i) for i in val],
        "out_of_range": [run(i) for i in test],
        "counts": {"train": len(train), "in_range": len(val), "out_of_range": len(test)},
        "envelope": {
            "measure": "ood_score in splits/chamfer_metrics.csv: mean Chamfer distance from the car's sampled STL "
                       "surface to its 10 nearest public cars",
            "in_range_max": round(in_max, 6), "out_of_range_min": round(out_min, 6),
        },
        "subgroup_outside_parameter_box": {
            "rule": "out-of-range cars with at least one of the 16 geometry parameters outside the training cars' "
                    "min-max range (geo_parameters_all.csv)",
            "runs": [run(i) for i in subgroup],
            "parameters_outside": {run(i): outside[i] for i in subgroup},
        },
        "selection_rule": f"training cars sorted by SHA-256('{SALT}' + run ID); monitoring = first 10, pilot = first 20."
                          f" Held-out cars (in range and out of range) sorted the same way; repeat control = first 5",
        "monitoring": [run(i) for i in order[:10]],
        "pilot": [run(i) for i in order[:20]],
        "repeat_control": [run(i) for i in held_order[:5]],
        "checkpoint_rule": "train a fixed number of epochs and score the last epoch's checkpoint; in-range and "
                           "out-of-range cars are never used in training or to pick a checkpoint",
        "budget_stop_rule": "if the run is stopped by the budget before the last epoch, score the last saved "
                            "checkpoint, report the epoch reached, and label the result 'stopped by budget'. No "
                            "other checkpoint is chosen, and no accuracy number is looked at before that checkpoint "
                            "is fixed (its name and SHA-256 are written down before any inference runs)",
        "epochs": {
            "value": 500,
            "rule": "fixed after the cost pilot and before the full run, in its own commit: the largest count whose "
                    "projected cost, from the pilot's measured times, stays within 90% of the approved cap after "
                    "inference and controls, and never more than 500 (NVIDIA's model card)",
            "fixed": "2026-12-06, from the GPU cost pilot: 592 epochs fit under $108 (price_full_run.py, pilot "
                     "spend $1.37), so the cap of 500 applies. Approved by Vishnu on 2026-12-06",
        },
        "training": {"checkpoint_interval_epochs": 1, "seed": 42,
                     "note": "a save every epoch (about 3 minutes at the full run's measured 167 s per epoch). "
                             "Was 10 when the full run started; changed to 5 on 2026-12-06, approved by Vishnu, after "
                             "six bumps in three hours all came before the next save; changed to 1 on 2026-12-09, "
                             "approved by Vishnu, after five tries in a row from epoch 425 were bumped 9 to 12 "
                             "minutes in, before the next save. The host picks it up at its next restart. Saving "
                             "more often changes no training setting. The seed is recorded; training on 2 GPUs "
                             "does not repeat exactly even with it (GPU cost pilot)"},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="re-derive and compare with split.json")
    args = ap.parse_args()
    split = derive()
    text = json.dumps(split, indent=1) + "\n"
    if args.check:
        same = OUT.read_text() == text
        print("split.json matches the pinned sources" if same else "split.json DIFFERS from the pinned sources")
        return 0 if same else 1
    OUT.write_text(text)
    c = split["counts"]
    print(f"wrote {OUT.name}: train {c['train']}, in range {c['in_range']}, out of range {c['out_of_range']},"
          f" subgroup {len(split['subgroup_outside_parameter_box']['runs'])},"
          f" monitoring {len(split['monitoring'])}, pilot {len(split['pilot'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
