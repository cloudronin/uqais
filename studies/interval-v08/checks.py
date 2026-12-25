"""Run from this study directory, with python -m pytest -q checks.py."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from flint import arb

from calculator import lookup
from decisions import cdf, empirical, status
from enclosure import enclose, positive, reference


def test_coverage_and_ties():
    assert cdf([0,.15,.15,.2],.15)==.75
    assert status(empirical([[0]*100,[]],.15),.9)=="not assessed"
    assert status(empirical([[0]*100,[.16]*100],.15),.9)=="fails content"
    assert status(empirical([[0]*100],.15),.9)=="insufficient evidence"
    assert status(empirical([[0]*100],.15),.8)=="accept"
    steps = json.loads(Path("finite.json").read_text())["steps"]
    assert all(list(col)==sorted(col) for col in zip(*steps))
    assert all(0 <= s[-2] <= s[-4] <= s[-3] <= s[-1] <= 1 for s in steps)


def test_joins_and_domain():
    for x,branch in [(2300,0),(4000,1)]:
        for p in [arb("0.7"),arb(7)]:
            assert reference(arb(x),p,branch).overlaps(reference(arb(x),p,branch+1))
    with pytest.raises(ArithmeticError):
        positive(arb(-1).union(arb(1)))
    for pair in [(199,300),(4000,3999),(49000,50001)]:
        with pytest.raises(ValueError):
            enclose(*pair)


def test_rebuild_adversarial():
    boxes = json.loads(Path("boxes.json").read_text())
    for pair in [(2299,2301),(3999,4001),(2300,2300)]:
        assert enclose(*pair)==boxes["%s-%s"%pair]
    assert lookup("continuous","1800-4800",.15,.9)["decision"]=="fails content"


@pytest.mark.parametrize("args,decision",[
    (["finite","1200-1800",".15",".90"],"insufficient evidence"),
    (["continuous","3999-4001",".15",".90"],"accept"),
    (["continuous","180-220",".15",".90"],"insufficient evidence"),
    (["continuous","300-400",".16",".90"],"insufficient evidence"),
    (["physical","300-400",".15",".90"],"insufficient evidence")])
def test_cli(args,decision):
    receipt = json.loads(subprocess.check_output([sys.executable,"-I","calculator.py",*args]))
    assert receipt["decision"]==decision and receipt["approved"] is False


def test_integrity():
    for path,digest in json.loads(Path("manifest.json").read_text())["sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest


def test_full_audit():
    samples = {}
    with open("audit.csv") as f:
        for row in csv.DictReader(f):
            key = row["query"],row["draw"]
            assert samples.setdefault(key,row["Pr"])==row["Pr"]
            ref = float(row["Nu"])
            assert abs(float(row["prediction"])-ref)/ref==float(row["error"])
    assert len(samples)==14*200
    with open("comparison.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==16*20
    for r in rows:
        assert float(r["lower"])<=float(r["worst_upper"])<=float(r["upper"])
        if r["decision"]=="accept":
            assert float(r["lower"])>=float(r["content"])
            assert r["sampled_failure"]=="False"
        if r["decision"]=="not assessed":
            assert r["checks"]=="0" and not r["violations"]
