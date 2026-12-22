"""Conditional steps 4–7, entered only with a passing, frozen validation record."""
import csv
from functools import cache
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from sklearn.tree import DecisionTreeRegressor

from uqais import remit
from inference import Samples, check_gate
from prepare import HERE, TYPES, TRAITS, parts, read_cases, sha

spec = importlib.util.spec_from_file_location("run", HERE.parent/"rq1-throwaway/steps4to7/run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
run.route_bound.rank = cache(run.route_bound.rank)
run.route_bound.cases_needed = cache(run.route_bound.cases_needed)
SWEEP = (5,10,15,20,30)


def audit(route, result, accepted, rows, tol):
    out = run.evaluate(route, accepted, result, rows, tol)
    hits = [(r["err"],result[k]["bound"]) for r,k in zip(rows,route(rows)) if k in accepted]
    return dict(cfd=len(rows)-len(hits), n=len(rows),
                coverage=sum(e<=b for e,b in hits)/len(hits) if hits else None,
                bounds=sorted(result[k]["bound"] for k in accepted),
                share=out["to_full_calculation"])


def cart_routes(train, X):
    # Same sklearn settings and higher-q90 screen as run.cart_router.
    # Matrix layout avoids dictionaries with 15,000 keys per car.
    tree = DecisionTreeRegressor(max_leaf_nodes=8, min_samples_leaf=max(3,len(train)//20),
                                 random_state=0)
    tree.fit(X[[r["pos"] for r in train]], [r["err"] for r in train])
    leaf = tree.apply(X)
    errors = {}
    for r in train:
        errors.setdefault(int(leaf[r["pos"]]),[]).append(r["err"])
    q = {k:run.q90(v) for k,v in errors.items()}

    def screened(tol):
        ids = [int(i) if q[i]<=tol else None for i in leaf]
        return lambda batch: [ids[r["pos"]] for r in batch]
    return screened


def measure(contract, coords, subsets, pool, carts):
    b, bound, kept = (subsets[k] for k in ("build","bound","kept_back"))
    rout, res, acc, _, _, sel = run.select_router(b,bound,kept,contract,"drivaernet",coords)
    if sel["rule"]!="fill-in":
        raise ValueError("Unexpected method")
    routes = {"fill":(rout,res,acc)}
    box = run.one_entry_router(contract,"drivaernet")
    all_cars = lambda rows: [0]*len(rows)
    baselines = [(name,router,confidence) for name,router in (("box",box),("all",all_cars))
                 for confidence in (.95,.975)]
    baselines.extend((name,tree(contract["tolerance"]),.95) for name,tree in carts.items())
    for name,route,conf in baselines:
        tag = name + ("_975" if conf==.975 else "_95")
        routes[tag] = (route,*run.bound_and_check(route,bound,kept,contract,conf))
    return {name:dict(total=audit(*router,pool,contract["tolerance"]),
                      by_type={t:audit(*router,[r for r in pool if r["car_type"]==t],contract["tolerance"]) for t in TYPES})
            for name,router in routes.items()}


def med(values):
    numbers=[x for x in values if x is not None]
    return median(numbers) if numbers else None


def summarize(runs):
    summary={}
    for name in runs[0]:
        stats={}
        for t in ("total",*TYPES):
            rows=[x[name]["total"] if t=="total" else x[name]["by_type"][t] for x in runs]
            stats[t]=dict(cfd=med(r["cfd"] for r in rows),share=med(r["share"] for r in rows),
                          coverage=med(r["coverage"] for r in rows),
                          cuts_with_accepted=sum(r["coverage"] is not None for r in rows))
        if name.startswith(("box","all")):
            stats["worse_than_table"]=sum(x["fill"]["total"]["cfd"]>x[name]["total"]["cfd"] for x in runs)
        summary[name]=stats
    return summary


def main(root, output):
    record=json.loads((output/"validation.json").read_text())
    check_gate(record)
    study=json.loads((output/"study.json").read_text())
    if (study["prereg"]!=record["prereg"] or study["predictions_sha256"]!=sha(output/"study.csv")
            or study["freeze_sha256"]!=record["freeze_sha256"] or record["freeze_sha256"]!=sha(output/"freeze.json")):
        raise ValueError("Provenance mismatch")
    with (output/"study.csv").open() as f:
        rows=list(csv.DictReader(f))
    expected={r["id"]:r for r in read_cases() if r["role"] in ("method","audit")}
    if len(rows)!=1480 or set(r["id"] for r in rows)!=expected.keys():
        raise ValueError("Wrong study cohort")
    contract=remit.to_contract(json.loads((HERE/"reference.remit.json").read_text()),
                               example="drivaernet",contract="reference")
    coords,_=run.readable(contract)
    samples=Samples(root)
    X=np.stack([samples[r["id"]].ravel() for r in rows])
    levels=[(k,v) for k in TRAITS for v in sorted({r[k] for r in rows})]
    XT=np.column_stack((X,np.asarray([[r[k]==v for k,v in levels] for r in rows],dtype=np.float32)))
    for i,r in enumerate(rows):
        r.update(expected[r["id"]],pos=i,pred=float(r["pred"]),truth=float(r["truth"]))
        r.update(err=run.error(r,contract["error"]),cell=run.cell_of(r,coords,contract))
    audit_pool=[r for r in rows if r["role"]=="audit"]
    by_id={r["id"]:r for r in rows}
    roles={r["id"]:r["role"] for r in rows}
    result=dict(prereg=record["prereg"],scale=record["frozen"],recuts=500,scales={},audit_by_type={})
    for t in TYPES:
        err=[r["err"] for r in audit_pool if r["car_type"]==t]
        result["audit_by_type"][t]=dict(n=len(err),mae=float(np.mean(err)),q90=run.q90(err))
    for n in (220,440,880):
        cuts={k:[] for k in SWEEP}
        bounds={t:[] for t in TYPES}
        for rep in range(1,501):
            subset={k:[by_id[c] for c in cs] for k,cs in parts(roles,n,rep).items()}
            for t in TYPES:
                errors=[r["err"] for r in subset["bound"] if r["car_type"]==t]
                bounds[t].append(run.route_bound.bound(errors)["bound"])
            carts={k:cart_routes(subset["build"],x) for k,x in (("cart",X),("cart_type",XT))}
            for k in SWEEP:
                cuts[k].append(measure(dict(contract,tolerance=k/1000),coords,subset,audit_pool,carts))
        result["scales"][n]=dict(type_bound_95={t:med(b) for t,b in bounds.items()},
                                 median={k:summarize(v) for k,v in cuts.items()})
        (output/f"recuts-{n}.json").write_text(json.dumps(cuts,allow_nan=False))
    primary=result["scales"][880]["median"][20]
    table=primary["box_95"]["total"]["cfd"]
    fill=primary["fill"]["total"]["cfd"]
    result.update(relative_saving=(table-fill)/table if table else None,
                  payoff=bool(table and fill<=.9*table))
    (output/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
