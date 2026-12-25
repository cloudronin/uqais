"""Aggregate registered calibration rosters only. No new scoring."""
import csv
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from runner import DESIGN, PINS, committed, dump, plan, sha

sys.path.insert(0,str(Path("../transfer-v08").resolve()))
from cars import NET, extract, prep, cfg


def collect():
    committed("pipe/audit.json")
    for p,h in PINS.items():
        if p!="xfoil" and sha(p)!=h:
            raise ValueError(p)
    assert cfg["net_rep"]==0
    errors,receipt = extract()
    with (NET/"cases.csv").open() as f:
        roles = {r["id"]:r["role"] for r in csv.DictReader(f) if r["role"]=="method"}
    ids = set(prep.parts(roles,880,0)["bound"])
    with (NET/"cases.csv").open() as f:
        support = Counter((r["body"],r["underbody"],r["wheel"])
                          for r in csv.DictReader(f) if r["id"] in ids)
    assert sum(support.values())==352
    for name,out in receipt.items():
        spec = DESIGN[name]
        assert set(spec["states"])==set(errors[name])
        out["hits"] = {k:sum(e<=spec["tolerance"] for e in v) for k,v in errors[name].items()}
        cells = list(itertools.product(spec["states"],["fixed","moving+rotating"]) if name=="ml"
                     else itertools.product("FEN","DS",["WW","WWS"]))
        out["proposed"] = [dict(cell=x,status="unassessed",reason=spec["missing"],
                                observed=support[x] if name=="net" else None) for x in cells]
        out["eligible_matched_blocks"] = 0
        out["extra_observed"] = {"_".join(x):n for x,n in support.items() if x not in cells} if name=="net" else {}
        k = len(cells)
        out["planning"] = plan(k)
        out["prospective"] = dict(screen=k*32,calibration=k*plan(k)["n"],audit=k*200)
        out["actual_new_calls"] = 0
    return receipt


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    dump("industrial.json",collect())
