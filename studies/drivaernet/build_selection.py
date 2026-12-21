"""Reproduce selection.json from the five pinned inputs in sources.json."""
import csv
import hashlib
import json
from pathlib import Path
import sys

from sample import HERE, SALT, SOURCES, key, sha


def build(folder):
    sets = {}
    for name, info in {**SOURCES["splits"], **SOURCES["truth"]}.items():
        path = folder / (name + (".txt" if name in SOURCES["splits"] else ".csv"))
        if sha(path) != info["sha256"]:
            raise ValueError(f"Input changed: {path}")
        if name in SOURCES["splits"]:
            values = [x.removeprefix("DrivAer_") for x in path.read_text().split()]
        else:
            with path.open(encoding="utf-8-sig") as f:
                values = [row[0] for row in list(csv.reader(f))[1:]]
        sets[name] = {key(x): x for x in values}
        if len(values) != len(sets[name]):
            raise ValueError(f"Duplicate ID in {name}")
    train, val, test = [sets[k] for k in ("train", "val", "test")]
    if len(train | val | test) != len(train) + len(val) + len(test):
        raise ValueError("Split overlap")
    eligible = sets["drag"].keys() & sets["areas"].keys()

    def rank(pool, kind, n):
        ids = [v for k, v in pool.items() if k in eligible and v.startswith(kind + "_")]
        if len(ids) < n:
            raise ValueError(f"Short pool for {kind}")
        return sorted(ids, key=lambda c: hashlib.sha256((SALT+c).encode()).digest())[:n]

    roles = dict.fromkeys(rank(train, "F_D", 300), "train_box")
    roles.update(dict.fromkeys(rank(val, "F_D", 150), "validation"))
    for kind in ("F_D", "F_S", "E_S", "N_S"):
        cars = rank(test if kind == "F_D" else train | val, kind, 370)
        roles.update(dict.fromkeys(cars[:220], "method"))
        roles.update(dict.fromkeys(cars[220:], "audit"))
    return roles


if __name__ == "__main__":
    if build(Path(sys.argv[1])) != json.loads((HERE / "selection.json").read_text()):
        raise SystemExit("Selection differs")
    print("Verified 1,930 IDs and roles")
