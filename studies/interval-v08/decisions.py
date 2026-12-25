"""Lock all threshold decisions before audit. Reuse only v0.7 calibration."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from uqais.route_bound import bound
from certify import design as cfg, witnesses

OLD = Path("../interval-v07")
TARGETS = cfg["tolerances"]
COVERAGES = cfg["coverage"]


def dump(path, data):
    Path(path).write_text(json.dumps(data, indent=1, allow_nan=False)+"\n")


def cdf(xs, t):
    return sum(x <= t for x in xs)/len(xs)


def radius(n):
    return math.sqrt(math.log(2*cfg["family"]/cfg["alpha"])/(2*n))


def empirical(groups, t):
    if not groups or any(not xs for xs in groups):
        return dict(lower=0., upper=1., worst_upper=1., reason="insufficient evidence")
    f = [cdf(xs, t) for xs in groups]
    e = [radius(len(xs)) for xs in groups]
    return dict(emp_min=min(f), emp_max=max(f), lower=max(0., min(x-d for x,d in zip(f,e))),
                upper=min(1., max(x+d for x,d in zip(f,e))),
                worst_upper=min(1., min(x+d for x,d in zip(f,e))))


def status(band, coverage):
    if band.get("reason"):
        return "not assessed"
    if band["lower"] >= coverage:
        return "accept"
    if band["worst_upper"] < coverage:
        return "fails content"
    return "insufficient evidence"


def finite():
    groups = defaultdict(list)
    with (OLD/"samples.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["phase_seed"] == "70701":
                groups[int(row["Re"])].append(float(row["relative_error"]))
    states = sorted(set(sum(cfg["finite"], [])))
    assert sorted(groups) == states and len(states)+2 == cfg["family"]
    old = json.loads((OLD/"results.json").read_text())
    limits = {}
    for r in states:
        assert len(groups[r]) == 100
        limits[r] = bound(groups[r], .9, 1-.05/(2*len(states)))["bound"]
        assert limits[r] == old["conditions"][str(r)]["bound"]
    transfers = defaultdict(list)
    with (OLD/"transfer/samples.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["seed"] == "70801" and row["error"]:
                transfers[row["example"], int(row["state"])].append(float(row["error"]))
    other = {}
    for name in ("sphere", "airfoil"):
        xs = [transfers[name,i] for i in (0,1)]
        band = empirical(xs, .10) if all(len(x)==60 for x in xs) else empirical([], .10)
        other[name] = dict(n=list(map(len,xs)), status=status(band,.9), band=band,
                           hits=[sum(e<=.1 for e in x) for x in xs])
    for name in ("drivaerml/remit-v05", "drivaernet"):
        original = json.loads((OLD/"transfer/results.json").read_text())[name]
        assert original["conditional_samples"] == 0
        other[name] = dict(n=0, status="not assessed", feature=original["feature"])
    assert all(math.isfinite(e) and e>=0 for x in list(groups.values())+list(transfers.values()) for e in x)
    grid = sorted(set([0., *TARGETS]+[e for xs in groups.values() for e in xs]))
    dump("finite.json", dict(states=states, n=100, epsilon=radius(100), sphere_epsilon=radius(60),
                             wilks=limits, other=other, columns=["threshold",*states,"min","max","lower","upper"],
                             steps=[[t, *[cdf(groups[r],t) for r in states], *list(empirical(list(groups.values()),t).values())[:4]]
                                    for t in grid]))
    return groups, limits


def continuous(boxes, a, b, t):
    def get(x,y):
        return boxes.get(f"{x}-{y}", {})
    whole = get(a,b)
    points = [get(r,r) for r in witnesses(a,b)]
    if any("upper" not in box for box in [whole,*points]):
        return empirical([],t), None
    # Include the whole interval's upper probability as well as individual witnesses.
    upper = cdf(whole["lower"],t)
    worst = min([upper]+[cdf(p["lower"],t) for p in points])
    return dict(lower=cdf(whole["upper"],t),upper=upper,worst_upper=worst), min(
        cdf(p["upper"],t) for p in (points[0],points[-1]))


def main():
    boxes = json.loads(Path("boxes.json").read_text())
    groups, limits = finite()
    rows = []
    for mode in ["finite", "continuous"]:
        for a,b in cfg["finite"] + (cfg["additional"] if mode=="continuous" else []):
            for t in TARGETS:
                if mode == "finite":
                    band = empirical([groups[a],groups[b]],t)
                    diagnostic = None
                else:
                    band, diagnostic = continuous(boxes,a,b,t)
                for c in COVERAGES:
                    rows.append(dict(mode=mode, query=f"{a}-{b}", tolerance=t, content=c,
                                     decision=status(band,c), lower=band["lower"], upper=band["upper"],
                                     width=band["upper"]-band["lower"], exceedance_bound=1-band["lower"],
                                     worst_upper=band["worst_upper"], emp_min=band.get("emp_min"),
                                     emp_max=band.get("emp_max"),
                                     endpoints=None if diagnostic is None else diagnostic>=c,
                                     legacy="defer" if mode=="continuous" else
                                     ("accept" if max(limits[a],limits[b])<=t else "defer") if [t,c]==cfg["primary"] else None))
    with open("decisions.csv","w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
