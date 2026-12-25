"""Check the committed experiment against the evidence, without regenerating truth."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from scipy.stats import binom

here = Path(__file__).resolve().parent
report = json.loads((here / "results.json").read_text())
for name, digest in report["sha256"].items():
    assert hashlib.sha256((here.parents[1] / name).read_bytes()).hexdigest() == digest
seen = set()
draws = defaultdict(list)
with (here / "samples.csv").open() as stream:
    for phase, re, pr, truth, pred, error in list(csv.reader(stream))[1:]:
        key = (re, pr)
        assert key not in seen
        seen.add(key)
        assert abs(float(pred)-float(truth))/float(truth) == float(error)
        draws[int(phase), int(re)].append(float(error))
assert len(seen) == report["calibration"] + report["audit"]
states = report["conditions"]
rank = int(binom.ppf(1-.05/(2*len(states)), 100, .9)) + 1
for state, item in states.items():
    calibration, audit = (draws[seed, int(state)] for seed in (70701, 70702))
    assert len(calibration) == 100 and len(audit) == 200
    assert rank == item["rank"] and sorted(calibration)[rank-1] == item["bound"]
    assert item["within_limit"] == sum(e <= item["bound"] for e in audit)
    assert item["within_tolerance"] == sum(e <= .15 for e in audit)
for q in report["queries"]:
    worst = max(states[str(r)]["bound"] for r in q["Re"])
    assert worst == q["finite"]["limit"]
    assert bool(q["finite"]["reason"]) == (worst > .15)
    assert q["continuous"]["reason"] and q["continuous"]["limit"] is None
    for r, count in zip(q["grid"], q["within_15pct_of_200"], strict=True):
        assert len(draws[70702, r]) == 200
        assert count == sum(e <= .15 for e in draws[70702, r])
assert report["table"]["limit"] == max(row["bound"] for row in states.values())
print(f"Verified {len(seen)} distinct cases, {len(states)} conditional limits and {len(report['queries'])} pairs")
