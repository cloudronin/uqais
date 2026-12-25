"""Build and lock scoped decisions before the new audit."""
import csv
import json
from collections import defaultdict
from pathlib import Path

from uqais.route_bound import bound
from admission import evaluate, enclosure, absent
from sample import cfg, write, sha, sizes, states
from cars import extract


def main():
    old = Path("../interval-v08")
    boxes = json.loads((old/"boxes.json").read_text())
    sphere = json.loads(Path("sphere-boxes.json").read_text())
    pairs = json.loads((old/"design.json").read_text())["finite"]
    groups,inventory = extract()
    for name in states:
        groups[name] = defaultdict(list)
    with open("calibration.csv") as stream:
        for row in csv.DictReader(stream):
            groups[row["case"]][row["state"]].append(float(row["error"]) if row["error"] else None)
    n = sizes(cfg["family"])["n"]
    for name,values in states.items():
        assert set(groups[name])==set(map(str,values))
        assert all(len(xs)==(60 if name=="airfoil" else n) for xs in groups[name].values())
    rows,counts = [],[]
    for name,t0 in cfg["tolerances"].items():
        data = groups[name]
        ids = list(data)
        for factor in cfg["multipliers"]:
            t = round(t0*factor,8)
            for state,xs in data.items():
                counts.append(dict(case=name,state=state,tolerance=t,n=len(xs),missing=xs.count(None),
                                   hits=sum(x is not None and x<=t for x in xs)))
            for c in cfg["contents"]:
                def add(mode,query,scope,result,legacy=None):
                    rows.append(dict(case=name,mode=mode,query=query,scope=scope,tolerance=t,content=c,
                                     **result,wilks07=legacy))
                sets = [[s] for s in ids]+[ids]
                if name=="pipe":
                    sets += [list(map(str,pair)) for pair in pairs]
                for keys in sets:
                    xs = [data[k] for k in keys]
                    mode = "point" if len(keys)==1 else "finite"
                    query = "all" if keys==ids else "-".join(keys)
                    for scope in (["roster","future"] if name in ("ml","net") else ["iid"]):
                        result = evaluate(xs,t,c,scope=scope,family=cfg["family"])
                        legacy = None
                        if scope=="iid" and c==.9 and factor==1 and mode=="finite":
                            if any(None in x for x in xs):
                                legacy = "defer"
                            else:
                                limits = [bound(x,.9,1-.05/(2*(12 if name=="pipe" else 2)))["bound"] for x in xs]
                                legacy = "accept" if None not in limits and max(limits)<=t else "defer"
                        add(mode,query,scope,result,legacy)
                if name in ("pipe","sphere"):
                    for key,box in (boxes if name=="pipe" else sphere).items():
                        a,b = map(int,key.split("-"))
                        if a==b:
                            continue
                        witness = []
                        if name=="pipe" and "reason" not in box:
                            witness = [boxes[f"{r}-{r}"] for r in {a,b,2250,2300,4000} if a<=r<=b]
                        add("continuous",key,"real",enclosure(box,t,c,witness),"defer")
                    if name=="sphere":
                        for key in ["mixed-speed-law","unknown-medium","unresolved-guard"]:
                            add("continuous",key,"real",absent(key),"defer")
                else:
                    reason = {"airfoil":"no XFOIL alpha or Re enclosure","ml":"missing ground/wheel discrepancy",
                              "net":"missing matched wheel alternatives"}[name]
                    add("continuous","unknown","real",absent(reason),"defer")
                    if name!="airfoil":
                        add("finite","unobserved","future",absent(reason),"defer")
    write("decisions.csv",rows)
    write("counts.csv",counts)
    Path("inventory.json").write_text(json.dumps(dict(archives=inventory,sizing={k:sizes(k) for k in (14,22)}),indent=2)+"\n")
    Path("lock.txt").write_text(sha("decisions.csv")+"\n")


if __name__=="__main__":
    main()
