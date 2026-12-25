"""Independent descriptive check after locking decisions. No parameter selection."""
import csv
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from freeze import D, export
from certify import design as cfg, witnesses


def write(file, rows):
    with open(file,"w",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    start = time.monotonic()
    boxes = json.loads(Path("boxes.json").read_text())
    model = json.loads(Path("model.json").read_text())
    assert export() == model
    predict = D.pipe_surrogate()
    samples, scores, counts = [], [], {}
    peak, violations = 0., 0
    n = cfg["audit_n"]
    for index, (a,b) in enumerate(cfg["finite"]+cfg["additional"]):
        name = f"{a}-{b}"
        box = boxes[name]
        if "reason" in box:
            continue
        rng = np.random.default_rng([cfg["audit_seed"],index])
        ps = [D.logu(rng,.7,7.) for _ in range(n)]
        grid = sorted(set(np.linspace(a,b,cfg["audit_grid"]).tolist()+witnesses(a,b)))
        for r in grid:
            rows = [dict(Re=r,Pr=p,wall="uniform_heat_flux") for p in ps]
            errors = []
            for j, (row,y) in enumerate(zip(rows,predict(rows),strict=True)):
                p = row["Pr"]
                truth = D.pipe_truth(row)["truth"]
                err = float(abs(y-truth)/truth)
                assert math.isfinite(err)
                errors.append(err)
                k = int(math.log10(p/.7)*cfg["pr_bins"])
                for limits in [box, boxes.get(f"{r:g}-{r:g}",box)]:
                    gap = max(0., limits["lower"][k]-err, err-limits["upper"][k])
                    peak = max(peak,gap)
                    violations += int(gap>1e-8)
                samples.append(dict(query=name,draw=j,Re=r,Pr=p,Nu=truth,prediction=y,error=err))
            for t in cfg["tolerances"]:
                hits = sum(e <= t for e in errors)
                interval = binomtest(hits,n).proportion_ci()
                scores.append(dict(query=name,Re=r,tolerance=t,hits=hits,n=n,
                                   marginal95low=interval.low,marginal95high=interval.high,
                                   max_error=max(errors)))
                counts.setdefault((name,t),[]).append(hits)
    write("audit.csv", samples)
    write("scores.csv", scores)
    assert not violations, (violations,peak)
    sweep = []
    with open("decisions.csv") as f:
        for row in csv.DictReader(f):
            if row["mode"]!="continuous":
                continue
            hits = counts.get((row["query"],float(row["tolerance"])),[])
            sweep.append(dict(**row, checks=len(hits)*n, violations=len(hits)*n-sum(hits) if hits else None,
                              min_hits=min(hits,default=None),
                              sampled_failure=min(hits)/n<float(row["content"]) if hits else None))
    write("comparison.csv",sweep)
    print("audit seconds including two GP rebuilds", time.monotonic()-start)
    print("audit point references",len(samples),"max outside",peak,"violations",violations)


if __name__ == "__main__":
    main()
