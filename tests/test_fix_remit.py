"""The hand-fix stage between a v0.5 round and steps 4 to 7 (studies/rq1-throwaway/steps4to7/fix_remit.py)."""
import copy
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

pytest.importorskip("uofa_cli.remit")

ROOT = Path(__file__).resolve().parents[1]
S47 = ROOT / "studies" / "rq1-throwaway" / "steps4to7"
ROUND = ROOT / "studies" / "rq1-throwaway" / "blind-runs" / "v0.5-sphere-held"
_spec = importlib.util.spec_from_file_location("fix_remit", S47 / "fix_remit.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

from uqais import remit  # noqa: E402

REF = json.loads((S47 / "forms" / "sphere.remit.json").read_text())


def reviewer_part(form):
    return {"range": {k: v for k, v in form["range"].items() if k != "dataColumns"},
            "edges": form["edges"], "missing": form["missing"]}


def agent_form():
    """A sphere REMIT as a careless run might write it: wrong bounds, no group, one missing variable dropped."""
    owner = json.loads((ROUND / "remit-owner.json").read_text())
    rev = copy.deepcopy(reviewer_part(REF))
    rev["range"]["validity"] = [v for v in rev["range"]["validity"] if v["coordinate"] != "Re"]
    rev["range"]["validity"][0]["max"] = 1.0
    rev["edges"] = {"groups": [], "regimeEdges": []}
    rev["missing"]["variables"] = [v for v in rev["missing"]["variables"] if v["name"] != "roughness"]
    return owner, rev, remit.merge(owner, rev, {"kind": "agent", "name": "test", "version": "v0.5", "run": "S5H-9"})


def as_fixes(cands):
    return [{"path": c["path"], "op": c["op"], "agent": c["agent"], "fixed": c["reference"], "source": "test"}
            for c in cands]


def test_every_candidate_taken_gives_the_reference_back():
    _, _, raw = agent_form()
    cands = F.candidates(raw, REF)
    assert cands and not [c for c in cands if c["op"] == "note"]
    fixed = F.apply_fixes(raw, as_fixes(cands))
    assert F.candidates(fixed, REF) == []
    assert not remit.errors(remit.check(fixed))


def test_raw_is_never_changed():
    _, _, raw = agent_form()
    before = json.dumps(raw, sort_keys=True)
    F.apply_fixes(raw, as_fixes(F.candidates(raw, REF)))
    assert json.dumps(raw, sort_keys=True) == before


def test_a_fix_must_log_what_the_agent_wrote():
    _, _, raw = agent_form()
    with pytest.raises(F.FixError, match="raw REMIT holds"):
        F.apply_fixes(raw, [{"path": "range/validity[coordinate=D]/max", "agent": 0.5, "fixed": 0.1,
                             "source": "test"}])


def test_a_fix_needs_a_source():
    _, _, raw = agent_form()
    with pytest.raises(F.FixError, match="no source"):
        F.apply_fixes(raw, [{"path": "range/validity[coordinate=D]/max", "agent": 1.0, "fixed": 0.1}])


@pytest.mark.parametrize("path", ["tolerance/value", "intendedUse/atUseStatements[id=S1]/holds",
                                  "range/dataColumns"])
def test_the_owner_part_cannot_be_fixed(path):
    _, _, raw = agent_form()
    with pytest.raises(F.FixError, match="outside the reviewer"):
        F.apply_fixes(raw, [{"path": path, "agent": F.get(raw, path), "fixed": 0, "source": "test"}])


def test_selectors_pick_one_element_and_refuse_ambiguity():
    form = {"edges": {"regimeEdges": [{"coordinate": "Re", "value": 1000}, {"coordinate": "Re", "value": 2e5}]}}
    assert F.get(form, "edges/regimeEdges[coordinate=Re,value=1000]") == {"coordinate": "Re", "value": 1000}
    with pytest.raises(F.FixError, match="matches 2"):
        F.get(form, "edges/regimeEdges[coordinate=Re]")


def round_copy(tmp_path):
    rd = tmp_path / "round"
    rd.mkdir()
    for n in ("prereg.json", "remit-owner.json"):
        shutil.copy(ROUND / n, rd / n)
    res = rd / "results"
    (res / "runs").mkdir(parents=True)
    return rd, res


def test_draft_falls_back_to_the_last_submission_when_the_harness_wrote_no_remit(tmp_path):
    _, res = round_copy(tmp_path)
    _, rev, _ = agent_form()
    bad = {"range": {"inputs": "not a list"}}
    lines = [{"kind": "tool_call", "name": "submit_answer", "input": {"remit": bad}},
             {"kind": "tool_call", "name": "submit_answer", "input": {"remit": rev}}]
    (res / "runs" / "S5H-9.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))
    F.draft(res)
    c = json.loads((res / "fixes" / "S5H-9.candidates.json").read_text())
    assert "last submit_answer" in c["raw"] and c["differences"]
    json.dump({"run": "S5H-9", "fixes": as_fixes(c["differences"])}, (res / "fixes" / "S5H-9.fixes.json").open("w"))
    per = F.apply(res)
    assert per[0]["fixed_check"] == "pass" and per[0]["fixes"] == len(c["differences"])
    assert "| S5H-9 | sphere |" in (res / "fixes" / "log.md").read_text()


def test_a_run_with_no_usable_remit_is_rebuilt_from_the_owner_part_and_every_field_counts(tmp_path):
    _, res = round_copy(tmp_path)
    (res / "runs" / "S5H-8.jsonl").write_text(json.dumps({"kind": "run_end", "status": "error"}) + "\n")
    F.draft(res)
    assert "no REMIT" in (res / "fixes" / "S5H-8.candidates.json").read_text()
    empty = remit.merge(json.loads((ROUND / "remit-owner.json").read_text()),
                        {"range": {"inputs": [], "validity": []}, "edges": {"groups": [], "regimeEdges": []},
                         "missing": {"variables": []}})
    fixes = as_fixes(F.candidates(empty, REF))
    json.dump({"run": "S5H-8", "base": "reference", "fixes": fixes}, (res / "fixes" / "S5H-8.fixes.json").open("w"))
    per = F.apply(res)
    assert per[0]["fixed_check"] == "pass" and per[0]["fixes"] == len(fixes) > 10
