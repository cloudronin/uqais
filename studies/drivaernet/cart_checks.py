"""CART diagnostics at 880 cases and 20 counts, outside the registered verdict.

Exploratory, added after the results were read. Reuse the registered samples,
partitions, tree builder and step 6. No refitting of the drag surrogate.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import multiprocessing
from pathlib import Path

import numpy as np

from analysis import cart_routes, run
from inference import Samples
from prepare import DIMS, HERE, TRAITS, parts, write_csv
from recuts import load_study
from verify_results import require


def matrices(rows, samples):
    levels = [(k, v) for k in TRAITS for v in sorted({r[k] for r in rows})]
    types = np.array([[r[k] == v for k, v in levels] for r in rows], dtype=np.float32)
    size = np.array([[r[k] for k in DIMS] for r in rows], dtype=np.float32)
    points = np.stack([samples[r["id"]].ravel() for r in rows])
    return size, np.column_stack((size, types)), np.column_stack((points, types))


def setup(root, rows, contract, coords):
    global context
    context = (contract, coords, {r["id"]: r for r in rows},
               {r["id"]: r["role"] for r in rows}, [r for r in rows if r["role"] == "audit"],
               matrices(rows, Samples(root)))


def replay(record):
    contract, coords, by_id, roles, pool, features = context
    cut = int(record["cut"])
    split = {k: [by_id[c] for c in ids] for k, ids in parts(roles, 880, cut).items()}
    build, bound, kept = (split[k] for k in ("build", "bound", "kept_back"))
    router, _, accepted, _, _, sel = run.select_router(
        build, bound, kept, contract, "drivaernet", coords)
    require(sel["rule"] == "fill-in" and contract["tolerance"] == .020, "Wrong primary rule")
    require(sum(i not in accepted for i in router(pool)) == int(record["fill"]),
            f"Fill-in replay differs on cut {cut}")
    derived = sel["derived"]
    confidence = derived["per_route_confidence"]

    def referrals(route, level):
        _, ok = run.bound_and_check(route, bound, kept, contract, level)
        return sum(i not in ok for i in route(pool))

    size, size_type, points_type = (cart_routes(build, x)(contract["tolerance"]) for x in features)
    # Use exactly the same screened leaves in the two point-plus-type evaluations.
    require(referrals(points_type, .95) == int(record["cart_type_95"]),
            f"Registered CART replay differs on cut {cut}")
    return dict(cut=cut, routes_split_over=derived["routes_split_over"],
                per_route_confidence=confidence, cases_needed=derived["cases_needed"],
                table_confidence=sel["table"]["per_route_confidence"],
                cart_type_matched=referrals(points_type, confidence),
                cart_size_95=referrals(size, .95), cart_size_type_95=referrals(size_type, .95))


def generate(root, workers):
    output = HERE / "results"
    _, rows, contract, coords = load_study(output)
    with (output / "counts-880.csv").open() as f:
        records = [r for r in csv.DictReader(f) if r["counts"] == "20"]
    require([int(r["cut"]) for r in records] == list(range(1, 501)), "Missing primary cuts")
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                             initializer=setup, initargs=(root, rows, contract, coords)) as jobs:
        checks = []
        for item in jobs.map(replay, records):
            checks.append(item)
            if len(checks) % 50 == 0:
                print(f"{len(checks)} primary cuts checked", flush=True)
    write_csv(output / "cart-checks-880.csv", checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input directory containing the pinned sample shards")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    generate(args.input, args.workers)
