"""Audit held draws at each condition without pooling epistemic alternatives."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from scipy.stats import binomtest
from sample import cfg,write,sha


def main():
    assert sha("decisions.csv")==Path("lock.txt").read_text().strip()
    boxes = json.loads(Path("sphere-boxes.json").read_text())
    values = defaultdict(list)
    seen = set()
    for phase in ("calibration","audit"):
        with open(phase+".csv") as f:
            for r in csv.DictReader(f):
                identity = (r["case"],r["inputs"])
                assert identity not in seen
                seen.add(identity)
                if phase=="calibration":
                    continue
                case = r["case"]
                key = int(r["index"])
                err = float(r["error"]) if r["error"] else None
                state = r["state"]
                query = state
                if case=="sphere" and key>=10:
                    lo,hi = cfg["viscosity_nano"][key-10]
                    query = f"{lo}-{hi}"
                    box = boxes[query]
                    u = json.loads(r["inputs"])["U"]
                    j = int(math.log(u,5)*cfg["sphere_bins"])
                    assert box["lower"][j]<=err<=box["upper"][j]
                values[case,query,state].append(err)
    scores = []
    for (case,query,state),xs in values.items():
        for factor in cfg["multipliers"]:
            t = round(cfg["tolerances"][case]*factor,8)
            n = len(xs)-xs.count(None)
            misses = sum(e is not None and e>t for e in xs)
            ci = binomtest(misses,n).proportion_ci() if n else None
            scores.append(dict(case=case,query=query,state=state,tolerance=t,attempts=len(xs),missing=len(xs)-n,
                               valid=n,exceeded=misses,low95=ci.low if ci else None,high95=ci.high if ci else None))
    write("scores.csv",scores)


if __name__=="__main__":
    main()
