"""Offline checks. No model fitting, CFD or XFOIL."""
import csv
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import binom

from industrial import collect
from runner import (DESIGN, audit, calibrate, contrast, equivalent, estimable,
                    feasibility, judge, plan, same_law, screen, sha)


def test_linked():
    c = DESIGN["sphere"]
    def state(cfg=c, **kw):
        return feasibility("sphere",.05,"air",2,cfg,**kw)[0]
    assert state()=="feasible"
    assert state(nu=1.004e-6)==state(re=12)=="inconsistent"
    assert state(dict(c,linked_nu_m2_s={}))==state(dict(c,temperature_C=22))=="unresolved"
    assert feasibility("sphere",.05,"mixed",None,c)[0]=="unresolved"


def test_no_pooling():
    p = DESIGN["pipe"]
    assert not equivalent("pipe",3999) and equivalent("pipe",4000)
    assert not equivalent("sphere",.05)
    for law,verified in [([.7,6],True),([.7,7],False)]:
        assert not same_law("pipe",8000,*p["alternatives"],[.7,7],law,verified=verified)
    assert judge([0]*400+[None],.15,.001)["status"]=="unassessed"
    assert judge([0]*400,.15,.001,screen_ok=False)["status"]=="unassessed"
    assert judge([.15]*16,.15,.001)["status"]=="insufficient"


def test_synthetic():
    # XOR has zero marginal main effects. Corner-only failure evades OFAT.
    for a,b in [((0,.2),(.2,0)),((0,0),(0,.2))]:
        assert contrast([b]*5,[a]*5,.15,.1,.05)["flag"]
    assert contrast([(0,None)],[(0,0)],.15,.1,.05)["flag"] is None
    assert not estimable([(0,0),(1,0),(0,1)],[0,1],[0,1])


@pytest.mark.parametrize("k",[4,6,12,25,32])
def test_power(k):
    r = plan(k)
    assert r["tail"]*2*k*9==pytest.approx(.05)
    # Independent inversion via allowed failure counts.
    for n in range(1,r["n"]+1):
        failures = np.arange(n+1)
        passed = binom.cdf(failures,n,.1)<=r["tail"]
        powered = binom.cdf(failures,n,.02)>=1-.05/(9*k)
        assert bool(np.any(passed & powered))==(n==r["n"])


@pytest.mark.parametrize("name",["pipe","sphere","airfoil"])
def test_replay(name):
    cfg = DESIGN[name]
    prior = None
    seen = set()
    for phase,seed in DESIGN["phases"].items():
        f = Path(name)/phase
        r = json.loads(f.with_suffix(".json").read_text())
        assert sha(f.with_suffix(".csv"))==r["sha256"]
        if prior:
            assert r["previous"]==sha(previous) and r["model"]==prior["model"]
        n = max(prior["samples"].values()) if phase=="calibration" else cfg[phase]
        rng = np.random.default_rng([seed,cfg["index"]])
        from runner import D
        draws = [D.logu(rng,*cfg["log_uniform"]) for _ in range(n)]
        if name=="airfoil":
            draws = [round(y,1) for y in draws]
        assert seen.isdisjoint(draws)
        seen.update(draws)
        data = {}
        with f.with_suffix(".csv").open() as stream:
            rows = csv.DictReader(stream)
            for i,x in enumerate(cfg["levels"]):
                for j,z in enumerate(cfg["alternatives"]):
                    data[i,j] = []
                    for k,y in enumerate(draws):
                        row = next(rows)
                        assert row["id"]==f"{name}/{phase}/{i}/{j}/{k}"
                        assert (float(row["level"]),row["alternative"],float(row["nuisance"]))==(x,z,y)
                        if equivalent(name,x) and j:
                            assert all(row[key]==data[i,0][k][key] for key in ("truth","pred","error"))
                        e = None
                        if row["truth"]:
                            truth = float(row["truth"])
                            e = abs(float(row["pred"])-truth)/(abs(truth) if cfg["loss"]=="relative" else 1)
                            assert e==float(row["error"])
                        else:
                            assert not row["error"]
                        data[i,j].append(row)
            assert next(rows,None) is None
        for records in data.values():
            for row in records:
                row.update(error=float(row["error"]) if row["error"] else None,nuisance=float(row["nuisance"]))
        assert r["attempts"]==n*len(data)
        assert r["missing"]==sum(row["error"] is None for rows in data.values() for row in rows)
        expected = screen(name,data) if phase=="screen" else (
            calibrate(name,data,prior) if phase=="calibration" else audit(name,data,prior))
        assert {key:r[key] for key in expected}==json.loads(json.dumps(expected))
        if phase=="calibration":
            assert r["arms"]["C"]["accepted"]==r["arms"]["A"]["accepted"]
            if name=="pipe":
                assert r["arms"]["B"]["missed_failures"]==[1,3]
        prior,previous = r,f.with_suffix(".json")


def test_archives():
    saved = json.loads(Path("industrial.json").read_text())
    assert json.loads(json.dumps(collect()))==saved
    assert all(x["status"]=="unassessed" for v in saved.values() for x in v["proposed"])


def test_summary():
    from summary import summarize
    assert summarize()==json.loads(Path("summary.json").read_text())
