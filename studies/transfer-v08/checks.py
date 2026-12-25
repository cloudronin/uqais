"""Run with python -m pytest -q checks.py from the T1 directory."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from admission import evaluate
from calculator import lookup
from cars import extract
from sample import cfg, sha, sizes
from sphere import enclose, export


def test_model_neutral():
    for scope in ["iid","roster","future"]:
        a = [0,.1,.2]*200
        b = [.05]*500
        def apply(groups):
            return evaluate(groups,.1,.9,scope=scope,family=22)
        assert apply([a,b])==apply([b,list(reversed(a))])
        assert apply([a,[]])["decision"]=="not assessed"
        assert apply([a,[None]])["decision"]=="not assessed"
        assert apply([a,[float("nan")]])["decision"]=="not assessed"
    assert evaluate([[.1]*10],.1,.9,scope="roster",family=22)["exceedance"]==0
    assert evaluate([[0]*802],.1,.9,scope="future",family=22)["decision"]=="not assessed"


def test_pins():
    assert sha("decisions.csv")==Path("lock.txt").read_text().strip()
    assert export()==json.loads(Path("sphere-model.json").read_text())
    assert sizes(22)["n"]==802 and sizes(14)["n"]==746
    assert extract()[1]==json.loads(Path("inventory.json").read_text())["archives"]
    assert enclose(0,1004,[])["reason"]


def test_matched_pipe():
    with open("../interval-v08/decisions.csv") as f:
        for r in csv.DictReader(f):
            if r["mode"]=="continuous" and float(r["tolerance"]) in (.15,.30):
                x = lookup("pipe","continuous",r["query"],"real",float(r["tolerance"]),float(r["content"]))
                assert x["decision"]==r["decision"]
                assert x["lower"]==float(r["lower"]) and x["upper"]==float(r["upper"])


def test_numerical_audit():
    with open("scores.csv") as f:
        scores = list(csv.DictReader(f))
    assert sum(int(r["attempts"]) for r in scores if float(r["tolerance"])==cfg["tolerances"][r["case"]])==9460
    for phase in ["calibration","audit"]:
        with open(phase+".csv") as f:
            for r in csv.DictReader(f):
                if not r["truth"]:
                    assert not r["error"] and r["case"]=="airfoil"
                    continue
                truth = float(r["truth"])
                assert float(r["error"])==abs(truth-float(r["pred"]))/(1 if r["case"]=="airfoil" else truth)


@pytest.mark.parametrize("args,outcome",[
    ("pipe finite all iid .15 .90","accept"),
    ("sphere continuous 15000-15300 real .1 .9","accept"),
    ("sphere continuous 0-1004 real .1 .9","not assessed"),
    ("sphere finite all iid .1 .9","fails content"),
    ("airfoil finite all iid .1 .9","not assessed"),
    ("ml point in_range roster .01 .9","accept"),
    ("ml point in_range future .01 .9","not assessed"),
    ("net point F_D roster .02 .9","accept"),
    ("net finite all future .02 .9","not assessed"),
    ("pipe finite all iid .151 .9","not assessed")])
def test_cli(args,outcome):
    record = json.loads(subprocess.check_output([sys.executable,"-I","calculator.py",*args.split()]))
    assert not record["approved"] and record["decision"]==outcome
