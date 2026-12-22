"""Replay all 500 primary decisions with the stock v0.6 runner and saved predictions."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

from analysis import run
from prepare import HERE, parts
from recuts import load_study
from verify_results import require


def verify_primary(folder):
    _, rows, contract, coords = load_study(folder)
    with (folder / "counts-880.csv").open() as f:
        records = [r for r in csv.DictReader(f) if r["counts"]=="20"]
    require(len(records)==500, "Missing primary cut")
    by_id = {r["id"]:r for r in rows}
    roles = {r["id"]:r["role"] for r in rows}
    pool = [r for r in rows if r["role"]=="audit"]
    box = run.one_entry_router(contract, "drivaernet")
    wins = losses = below = 0
    coverage = []
    for rep, saved in enumerate(records, 1):
        require(int(saved["cut"])==rep, "Wrong cut order")
        subsets = {k:[by_id[x] for x in ids] for k,ids in parts(roles,880,rep).items()}
        result = run.run_method("derived", contract, "drivaernet", subsets, pool, coords)
        fill = round(len(pool)*result["audit"]["to_full_calculation"])
        sel = result["selection"]
        candidate = round(len(pool)*sel["table"]["audit_to_full_calculation"])
        _, accepted = run.bound_and_check(box,subsets["bound"],subsets["kept_back"],contract,.95)
        standalone = sum(i not in accepted for i in box(pool))
        require((fill, standalone, candidate)==tuple(int(saved[k]) for k in ("fill","box_95","box_975")),
                f"Different decision at cut {rep}")
        wins += fill < standalone
        losses += fill > standalone
        for key, method in (("judged_fill","kept"),("judged_box_975","table")):
            require(round(sel["judged_cost"][method]*len(subsets["bound"]))==int(saved[key]),
                    f"Judged cost at cut {rep}")
        if fill < len(pool):
            routes = result["audit"]["coverage_by_route"].values()
            require(sum(r["n"] for r in routes)==len(pool)-fill,"Accepted count")
            cov = sum(r["coverage"]*r["n"] for r in routes)/(len(pool)-fill)
            coverage.append(cov)
            below += cov < run.COVERAGE
    summary = json.loads((folder / "results.json").read_text())["scales"]["880"]["median"]["20"]
    require(np.isclose(median(coverage),summary["fill"]["total"]["coverage"]), "Median coverage")
    require(len(coverage)==summary["fill"]["total"]["cuts_with_accepted"], "Nonempty cuts")
    require(losses==summary["box_95"]["worse_than_table"], "Worse cuts")
    print(f"500 cuts verified. Fewer {wins}, equal {500-wins-losses}, more {losses}.")
    print(f"Coverage below 90% in {below} of {len(coverage)} cuts with accepted audit cars.")


if __name__ == "__main__":
    verify_primary(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"results")
