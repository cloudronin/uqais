"""Verify archived conditional evidence without access to XFOIL or CFD."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from uqais.interval import finite

here = Path(__file__).resolve().parent
report = json.loads((here/"results.json").read_text())
for path, expected in report["sha256"].items():
    assert hashlib.sha256((here.parents[2]/path).read_bytes()).hexdigest() == expected
seen = set()
values = defaultdict(list)
attempts = defaultdict(int)
with (here/"samples.csv").open() as f:
    for name, seed, i, row, pred, ref, error in list(csv.reader(f))[1:]:
        assert row not in seen
        seen.add(row)
        key = (name, int(seed), int(i))
        attempts[key] += 1
        if ref:
            assert float(error) == abs(float(pred)-float(ref))/(float(ref) if name == "sphere" else 1)
            values[key].append(float(error))
        else:
            assert not error
for name in ("sphere", "airfoil"):
    result = report[name]
    assert result["continuous"]["reason"]
    for seed, n, count in [(70801, 60, 2), (70802, 30, 3)]:
        for i in range(count):
            key = (name, seed, i)
            assert attempts[key] == n
            assert result["missing"][f"{seed}/{i}"] == n-len(values[key])
            if seed == 70802:
                assert result["audit"][str(i)]["within_tolerance"] == sum(e <= .1 for e in values[key])
    data = {i: values[name, 70801, i] for i in range(2)}
    d, evidence = finite([0, 1], data, .10, family_size=4)
    assert json.loads(json.dumps(evidence)) == result["calibration"]
    assert result["finite_calls"] == 2*bool(d.reason or any(len(x)<60 for x in data.values()))
for name in ("drivaerml/remit-v05", "drivaernet"):
    assert report[name]["decision"]["scope"] == "unassessed"
assert len(seen) == 420
print("Verified 420 transfer attempts and two industrial abstentions")
