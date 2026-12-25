"""Research gates, run from this directory. No external solver."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path

import pyshacl
import pytest
import rdflib
from uofa_cli.integrity import generate_keypair, resolve_context, sign_file
from uqais import assess, bundle, compose as c
from fixtures import example, seal

ROOT = Path(__file__).resolve().parents[2]


def result(root, **kwargs):
    return c.compose(bundle.read(root/"request.json"), ROOT, folder=root/"upstream",
                     policy=root/"policy.json", key=root/"test.pub", **kwargs)


@pytest.fixture
def sample(tmp_path):
    root = tmp_path/"toy"
    key, pub = generate_keypair(tmp_path/"issuer.key")
    example(root, key, pub)
    return root, key


def edit(path, change):
    obj = bundle.read(path)
    change(obj)
    bundle.write(path, obj)


@pytest.mark.parametrize("case", ["fixed", "adverse"])
def test_core_and_cli(case, tmp_path):
    p = Path(case)
    raw = p/"upstream/uofa.jsonld"
    doc = resolve_context(bundle.read(raw), raw)
    graph = rdflib.Graph().parse(data=json.dumps(doc), format="json-ld")
    shapes = c.SPEC/"schemas/uofa_shacl.ttl"
    assert bundle.digest(shapes.read_bytes()) == "ff416341cd1314a7e9faa0db52fae483f3d2fe97673113f4d569262028e5d7c4"
    ok, _, report = pyshacl.validate(graph, shacl_graph=str(shapes), advanced=True)
    assert ok, report
    cmd = [sys.executable, "-m", "uqais.compose", p/"request.json", "--upstream", p/"upstream",
           "--trusted-key", p/"test.pub", "--policy", p/"policy.json", "--verify"]
    saved = bundle.read(p/"receipt.json")
    assert json.loads(subprocess.check_output(cmd+[p/"receipt.json"])) == saved
    assert saved["physical"]["status"] == "assessed" and not saved["operational_authorization"]
    saved["physical"]["confidence"] = "bogus"
    bundle.write(tmp_path/"fake", saved)
    assert subprocess.run(cmd+[tmp_path/"fake"], capture_output=True).returncode != 0


def test_fixed(sample):
    root, _ = sample
    r = result(root)
    assert r["relative"]["status"] == "supported"
    p = r["physical"]
    assert p["confidence"] == "1"
    assert [(a["t"], a["lower"], a["upper"]) for a in p["cdf"]] == [
        (None,"0","0"), ("279/1000","0","1"), ("321/1000","1","1")]
    missing = c.compose(bundle.read(root/"request.json"), ROOT)
    assert missing["relative"] == r["relative"]
    assert missing["physical"]["status"] == "not_assessed"


def test_disjoint_events():
    p = result(Path("adverse"))["physical"]
    assert p["confidence"] == "17/20"
    assert p["budgets"]["base"]["content"] == "7/10"
    radii = [8,3,10]
    ys = [Q(300+i+sum(100 if i==j else d for j,d in enumerate(radii)),1000) for i in range(10)]
    assert sum(y-Q(300+i,1000)>Q(21,1000) for i,y in enumerate(ys)) == 3
    rows = p["cdf"]
    jumps = sorted({Q(v["t"]) for v in rows[1:]} | set(ys) | {Q(0), Q(1)})
    probes = sorted(jumps + [(x+y)/2 for x,y in zip(jumps,jumps[1:])])
    previous = (0,0)
    for t in probes:
        row = [r for r in rows if r["t"] is None or Q(r["t"])<=t][-1]
        lo,hi = Q(row["lower"]), Q(row["upper"])
        assert previous[0]<=lo<=Q(sum(y<=t for y in ys),10)<=hi<=1 and previous[1]<=hi
        previous = lo,hi


def test_epistemic(tmp_path):
    key, pub = generate_keypair(tmp_path/"issuer.key")
    root = tmp_path/"multi"
    example(root, key, pub, True, True)
    p = result(root)["physical"]
    assert p["confidence"] == "7/10"
    assert any(r["conditional"]["base"] != r["conditional"]["offset"] for r in p["cdf"])
    for row in p["cdf"]:
        bands = row["conditional"].values()
        assert Q(row["lower"]) == min(Q(b[0]) for b in bands)
        assert Q(row["upper"]) == max(Q(b[1]) for b in bands)


@pytest.mark.parametrize("field", ["reference","revision","predictor","population","domain",
                                    "units","normalization","solver","geometry","fidelity","states"])
def test_signed_scope_mismatch(sample, field):
    root,key = sample
    edit(root/"upstream/claim.json", lambda d: d["scope"].update({field:"different"}))
    seal(root,key)
    assert "scope mismatch" in result(root)["physical"]["reason"]


@pytest.mark.parametrize("file,change,reason", [
    ("model.json",lambda d:d.update(complete=False),"incomplete"),
    ("numerical.json",lambda d:d.update(includes=["model","numerical"]),"overlapping"),
    ("model.json",lambda d:d.update(measure="area"),"unsupported measure"),
    ("model.json",lambda d:d["by_state"]["base"].update(kind="unknown"),"unsupported assurance"),
    ("numerical.json",lambda d:d["by_state"]["base"].update(radius="-0.01"),"invalid budget"),
    ("model.json",lambda d:d.update(by_state={}),"missing"),
    ("claim.json",lambda d:d.update(decision="failed"),"not authorized"),
    ("claim.json",lambda d:d.update(version="other"),"unsupported claim"),
    ("claim.json",lambda d:d.update(expires="2026-01-02T00:00:00Z"),"expired"),
    ("propagation.json",lambda d:d.update(includes=["input","numerical"]),"propagation mismatch"),
])
def test_signed_negative(sample, file, change, reason):
    root,key = sample
    edit(root/"upstream"/file, change)
    seal(root,key)
    p = result(root,now=datetime(2027,1,1,tzinfo=timezone.utc))["physical"]
    assert p["status"]=="not_assessed" and reason in p["reason"]


@pytest.mark.parametrize("case", ["signature","wrong","reviewer","tamper","absent","blank","policy","malformed"])
def test_defects(sample, case):
    root,key = sample
    doc = root/"upstream/uofa.jsonld"
    source = root/"upstream/model.txt"
    before = result(root)["relative"]
    if case=="wrong":
        (root/"test.pub").write_bytes(generate_keypair(root/"other.key")[1].read_bytes())
    elif case=="signature":
        edit(doc,lambda d:d.pop("signature"))
    elif case=="reviewer":
        edit(doc,lambda d:d["hasDecisionRecord"].pop("hasDecisionSignature"))
        sign_file(doc,key)
    elif case=="tamper":
        source.write_text("changed")
    elif case=="absent":
        source.unlink()
    elif case=="blank":
        source.write_text(" ")
        seal(root,key)
    elif case=="policy":
        edit(root/"policy.json",lambda d:d.update(adequate=False))
    else:
        doc.write_text("{")
    r = result(root)
    assert r["relative"]==before and r["physical"]["status"]=="not_assessed"


@pytest.mark.parametrize("edit_request", [
    lambda r:r["propagation"]["outputs"]["base"].update(u0="NaN"),
    lambda r:r["propagation"].update(cdf=[1,0]),
    lambda r:r["scope"].update(law="estimated"),
    lambda r:r["scope"]["states"].update(base=["u0","u0"]),
    lambda r:r["propagation"].update(includes=["input","model"]),
])
def test_invalid_law(sample,edit_request):
    root,_ = sample
    edit(root/"request.json",edit_request)
    assert result(root)["physical"]["status"]=="not_assessed"


@pytest.mark.parametrize("case",list(assess.BINDINGS))
def test_legacy_cli(case,tmp_path):
    base = [sys.executable,"-m","uqais.cli","assess"]
    path = tmp_path/"request.json"
    path.write_bytes(subprocess.check_output(base+["--template",case]))
    old = json.loads(subprocess.check_output(base+["--request",path,"--root",ROOT]))
    new = json.loads(subprocess.check_output([sys.executable,"-m","uqais.compose",path,"--root",ROOT]))
    assert old == new["relative"] and new["physical"]["status"]=="not_assessed"


def test_double_counted_provenance(sample):
    root,key = sample
    d = root/"upstream"
    (d/"model.txt").write_bytes((d/"numerical.txt").read_bytes())
    seal(root,key)
    assert "duplicate source" in result(root)["physical"]["reason"]


@pytest.mark.parametrize("field,value", [("miss","0.6"),("alpha","0.6")])
def test_exhausted(sample, field, value):
    root,key = sample
    for link in ("numerical","model"):
        def update(d):
            d["by_state"]["base"].update(kind="probability", miss="0.5", alpha="0.01")
            d["by_state"]["base"][field] = value
        edit(root/"upstream"/(link+".json"), update)
    seal(root,key)
    assert "exhausted" in result(root)["physical"]["reason"]


def test_no_attach_to_t1(sample):
    root,_ = sample
    req = assess.template("pipe")
    r = c.compose(req,ROOT,folder=root/"upstream",key=root/"test.pub",policy=root/"policy.json")
    assert r["relative"] == assess.assess(assess.Request.parse(req),ROOT)
    assert r["physical"]["status"]=="not_assessed"


def test_separate_response(sample):
    root,_ = sample
    r = result(root)
    assert r["surrogate_response"]["cdf"][-1]["t"] == "3/10"
    assert r["physical"]["cdf"][-1]["t"] == "321/1000"
    assert r["physical"]["criterion"] == "not_declared"
    assert r["physical"]["components"]["numerical"]["base"]["radius"] == "3/1000"
