"""Run from studies/interaction-v09. Each phase consumes committed prior receipts."""
import argparse
import csv
import hashlib
import inspect
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from policy import contrast, estimable, feasibility, interval, judge, plan, same_law

sys.path.insert(0,str(Path("../interval-v08").resolve()))
from freeze import D

DESIGN = json.loads(Path("design.json").read_text())
PINS = json.loads(Path("pins.json").read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p,data):
    Path(p).write_text(json.dumps(data,indent=1,allow_nan=False)+"\n")


def committed(p):
    path = Path(p)
    locked = subprocess.check_output(["git","show",f"HEAD:studies/interaction-v09/{path}"])
    if path.read_bytes()!=locked:
        raise ValueError(f"uncommitted gate {path}")


def build(name):
    for p,digest in PINS.items():
        if p=="xfoil":
            if name!="airfoil":
                continue
            p = shutil.which("xfoil")
        if not p or sha(p)!=digest:
            raise ValueError(f"source mismatch: {p}")
    assert D.B.PIPE_RULE=="gnielinski-2013"
    assert D.B.PIPE_RULES[D.B.PIPE_RULE]==(4000,1000)
    assert (D.B.NU_LAM_Q,D.B.NU_LAM_T,D.B.RE_LAM_END)==(4.364,3.657,2300)
    assert (D.B.NU_AIR,D.B.NU_WATER)==(1.516e-5,1.004e-6)
    predict = getattr(D,name+"_surrogate")()
    inner = inspect.getclosurevars(predict).nonlocals["predict"]
    fit = inspect.getclosurevars(inner).nonlocals
    gp = fit["gp"]
    model = dict(mu=fit["mu"].tolist(),sd=fit["sd"].tolist(),centers=gp.X_train_.tolist(),
                 weights=gp.alpha_.tolist(),scale=float(gp.kernel_.k1.k1.constant_value),
                 lengths=gp.kernel_.k1.k2.length_scale.tolist(),mean=float(gp._y_train_mean.item()),
                 std=float(gp._y_train_std.item()))
    if name!="airfoil":
        assert model==json.loads(Path(DESIGN[name]["model"]).read_text())
    return predict,hashlib.sha256(json.dumps(model,sort_keys=True).encode()).hexdigest()


def generate(name, phase, n, predict):
    cfg = DESIGN[name]
    rng = np.random.default_rng([DESIGN["phases"][phase],cfg["index"]])
    draws = [D.logu(rng,*cfg["log_uniform"]) for _ in range(n)]
    if name=="airfoil":
        draws = [round(y,1) for y in draws]
        assert not set(draws).intersection(D.B.RE_LIST)
    assert len(set(draws))==n
    records = {}
    for i,x in enumerate(cfg["levels"]):
        for j,z in enumerate(cfg["alternatives"]):
            rows = []
            for y in draws:
                ok,re = feasibility(name,x,z,y,cfg)
                if ok!="feasible":
                    raise ValueError(ok)
                if name=="pipe":
                    row = dict(Re=x,Pr=y,wall=z)
                elif name=="sphere":
                    row = dict(D=x,U=y,nu=cfg["linked_nu_m2_s"][z])
                else:
                    row = dict(alpha=x,Re=y,transition=z)
                rows.append(row)
            records[i,j] = []
            for k,(row,y,pred) in enumerate(zip(rows,draws,predict(rows),strict=True)):
                result = getattr(D,name+"_truth")(row)
                truth = err = None
                if result is not None:
                    truth = result["truth"]
                    err = float(abs(pred-truth)/(abs(truth) if cfg["loss"]=="relative" else 1))
                    assert np.isfinite(err)
                records[i,j].append(dict(id=f"{name}/{phase}/{i}/{j}/{k}",level=x,alternative=z,
                                         nuisance=y,pred=float(pred),truth=truth,error=err))
    assert estimable([(cfg["levels"][i],cfg["alternatives"][j]) for i,j in records],
                     cfg["levels"],cfg["alternatives"])
    for i,x in enumerate(cfg["levels"]):
        if equivalent(name,x):
            for a,b in zip(records[i,0],records[i,1],strict=True):
                assert a["truth"] is not None
                assert all(a[k]==b[k] for k in ("nuisance","truth","pred","error")), "proof breach"
    return records


def equivalent(name,x):
    c = DESIGN[name]
    return same_law(name,x,*c["alternatives"],c["log_uniform"],c["log_uniform"],verified=True)


def write(path,rows):
    with path.open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def errors(rows):
    return [r["error"] for r in rows]


def screen(name,data):
    cfg = DESIGN[name]
    xs,tol = cfg["levels"],cfg["tolerance"]
    base = xs.index(cfg["base_level"])
    midpoint = np.sqrt(np.prod(cfg["log_uniform"]))
    margin,indicator = DESIGN["margin_fraction"],DESIGN["indicator_margin"]
    paired = [list(zip(errors(data[i,0]),errors(data[i,1]),strict=True)) for i in range(len(xs))]
    zeros = [(0.,0.)]*cfg["screen"]
    base_effect = contrast(paired[base],zeros,tol,margin,indicator)
    drop = base_effect["flag"] is False
    out,inventory = [],[]
    for i,x in enumerate(xs):
        pair = paired[i]
        effect = contrast(pair,zeros,tol,margin,indicator)
        interaction = contrast(pair,paired[base],tol,margin,indicator)
        split = {}
        for key,below in [("low",True),("high",False)]:
            idx = [k for k,r in enumerate(data[i,0]) if (r["nuisance"]<midpoint)==below]
            split[key] = contrast([pair[k] for k in idx],[paired[base][k] for k in idx],tol,margin,indicator)
        out.append(dict(level=x,effect=effect,interaction=interaction,nuisance_split=split))
        for j,z in enumerate(cfg["alternatives"]):
            e = [v for v in errors(data[i,j]) if v is not None]
            merge = j==1 and equivalent(name,x)
            inventory.append(dict(i=i,j=j,level=x,alternative=z,representative=0 if merge else j,
                                  rationale="turbulent wall invariance" if merge else "retain distinct state",
                                  feasible=True,screen_missing=cfg["screen"]-len(e),
                                  q90=float(np.quantile(e,.9)) if e else None,
                                  closest=min((abs(v-tol) for v in e),default=None),
                                  near=sum(abs(v-tol)<=margin*tol for v in e)))
    count = len(inventory)
    classes = len({(s["i"],s["representative"]) for s in inventory})
    a,c = plan(count),plan(classes)
    cap = cfg.get("calibration_cap",DESIGN["max_n"])
    na,nc = min(a["n"],cap),min(c["n"],cap)
    nd = min((count*cfg["screen"]+classes*nc)//count,cap)
    return dict(owner=DESIGN["owner"],states=inventory,exclusions=[],contrasts=out,proxy=drop,
                planning=dict(A=a,C=c),samples=dict(A=na,B=na,C=nc,D=nd,E=nc),
                material_omissions=[row["level"] for row in out if drop and row["interaction"]["flag"]])


def execute(name,phase):
    if not __debug__:
        raise RuntimeError("run without -O")
    for path in ("design.json","pins.json"):
        committed(path)
    folder = Path(name)
    folder.mkdir(exist_ok=True)
    cfg = DESIGN[name]
    prev = None
    if phase!="screen":
        prior = "screen" if phase=="calibration" else "calibration"
        for p in ("runner.py","policy.py",folder/(prior+".json"),folder/(prior+".csv")):
            committed(p)
        prev = json.loads((folder/(prior+".json")).read_text())
        assert prev["sha256"]==sha(folder/(prior+".csv"))
    start = time.monotonic()
    predict,digest = build(name)
    if prev:
        assert digest==prev["model"]
    n = max(prev["samples"].values()) if phase=="calibration" else cfg[phase]
    data = generate(name,phase,n,predict)
    if prev:
        old = set()
        for p in (["screen"] if phase=="calibration" else ["screen","calibration"]):
            with (folder/(p+".csv")).open() as stream:
                old.update(float(row["nuisance"]) for row in csv.DictReader(stream))
        assert old.isdisjoint(r["nuisance"] for r in data[0,0])
    if phase=="screen":
        receipt = screen(name,data)
    elif phase=="calibration":
        receipt = calibrate(name,data,prev)
    else:
        receipt = audit(name,data,prev)
    path = folder/(phase+".csv")
    records = [r for rows in data.values() for r in rows]
    write(path,records)
    receipt.update(model=digest,sha256=sha(path),draws_per_state=n,attempts=len(records),
                   missing=sum(r["truth"] is None for r in records),seconds=time.monotonic()-start)
    if prev:
        receipt["previous"]=sha(folder/(prior+".json"))
    dump(folder/(phase+".json"),receipt)
    print(name,phase,len(records),receipt["missing"],round(receipt["seconds"],2))


def calibrate(name,data,prev):
    cfg = DESIGN[name]
    arms = {}
    for arm,n in prev["samples"].items():
        family = "C" if arm in "CE" else "A"
        tail = prev["planning"][family]["tail"]
        rows = []
        for state in prev["states"]:
            i,j = state["i"],state["j"]
            rep = state["representative"] if family=="C" else j
            if arm=="B" and prev["proxy"]:
                rep = 0
            valid = rep==j or equivalent(name,state["level"])
            assert valid or arm=="B"
            e = errors(data[i,rep][:n])
            clear = arm!="C" or not state["screen_missing"]
            result = judge(e,cfg["tolerance"],tail,screen_ok=clear)
            rows.append(dict(i=i,j=j,rep=rep,justified=valid,missing=e.count(None),
                             screen_clear=clear,**result))
        classes = len({(r["i"],r["rep"]) for r in rows})
        count = len(rows)
        dev = {"B":count//2+1,"C":count}.get(arm,0)*cfg["screen"]
        accepted = [k for k,r in enumerate(rows) if r["status"]=="accept"]
        arms[arm] = dict(rows=rows,classes=classes,screen=dev,calibration=classes*n,
                         audit=count*cfg["audit"],total=dev+classes*n+count*cfg["audit"],
                         accepted=accepted,both=[x for i,x in enumerate(cfg["levels"])
                                                if {2*i,2*i+1}<=set(accepted)],
                         counts={s:sum(r["status"]==s for r in rows)
                                 for s in ("accept","fail","insufficient","unassessed")},
                         widths=[f(r["width"] for r in rows) for f in (min,max)],
                         unjustified=[k for k in accepted if not rows[k]["justified"]])
    for arm,report in arms.items():
        report["missed_failures"] = [k for k in report["accepted"]
                                     if arms["A"]["rows"][k]["status"]=="fail"]
        report["lost_vs_A"] = sorted(set(arms["A"]["accepted"])-set(report["accepted"]))
        report["added_vs_A"] = sorted(set(report["accepted"])-set(arms["A"]["accepted"]))
        if arm!="B":
            assert not report["unjustified"] and not report["missed_failures"]
    return dict(arms=arms,samples=prev["samples"])


def audit(name,data,prev):
    cfg = DESIGN[name]
    rows = []
    for (i,j),records in data.items():
        e = [x for x in errors(records) if x is not None]
        misses = sum(x>cfg["tolerance"] for x in e)
        rows.append(dict(i=i,j=j,exceedances=misses,answered=len(e),missing=len(records)-len(e),
                         interval=interval(misses,len(e),.025) if e else None))
    arms = {}
    for arm,report in prev["arms"].items():
        selected = [rows[k] for k in report["accepted"]]
        arms[arm] = dict(exceedances=sum(r["exceedances"] for r in selected),
                         answered=sum(r["answered"] for r in selected),
                         incomplete=[k for k in report["accepted"] if rows[k]["missing"]],
                         below_target=[k for k in report["accepted"]
                                       if rows[k]["exceedances"]*10>rows[k]["answered"]])
    return dict(rows=rows,arms=arms)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name",choices=["pipe","sphere","airfoil"])
    parser.add_argument("phase",choices=DESIGN["phases"])
    args = parser.parse_args()
    if args.name!="pipe":
        committed("pipe/audit.json")
    execute(args.name,args.phase)
