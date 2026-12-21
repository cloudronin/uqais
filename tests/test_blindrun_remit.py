"""Protocol v0.5: the run's answer is the reviewer's part of a Surrogate REMIT, checked by uofa_cli.remit.

Runs against a scripted fake model on a copy of the committed v0.5 sphere round; nothing calls the API.
Needs a uofa with uofa_cli.remit (cloudronin/uofa#159); skipped, with that reason, on the pinned 0.20.0.
"""
import copy
import importlib.util
import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais.blindrun import audit, core, runner
from uqais.blindrun.clients import FakeClient, demo_remit

HAVE_REMIT = importlib.util.find_spec("uofa_cli.remit") is not None
ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "studies" / "rq1-throwaway" / "blind-runs"
FORMS = ROOT / "studies" / "rq1-throwaway" / "steps4to7" / "forms"
Q41 = "If an input is identified as having little or no uncertainty, then it is treated as deterministic."
Q42 = "Stated differently, characterizing the uncertainty requires a mathematical structure."
PAGES = ["Title page.",
         "4.1 Identify all sources of uncertainty\nAll sources must be found. If an input is identified as having "
         "little or no uncertainty, then it is treated as deterministic. More.",
         "4.2 Characterize uncertainties\nBy characterizing we mean things. Stated differently, characterizing the "
         "uncertainty requires a mathematical structure. End.", "Last page."]


def sphere_reviewer_part():
    """The reviewer's part of the worked sphere REMIT, with the fluid bound to the fluid column by its name."""
    form = json.loads((FORMS / "sphere.remit.json").read_text())
    missing = copy.deepcopy(form["missing"])
    missing["variables"][0] = {**missing["variables"][0], "name": "fluid", "column": "fluid",
                               "held": {"value": "air", "match": {"kind": "exact"}}}
    return {"range": {"inputs": form["range"]["inputs"],
                      "validity": [v for v in form["range"]["validity"] if v["coordinate"] in ("D", "U")]},
            "edges": {"groups": [], "regimeEdges": []}, "missing": missing}


def make_round(tmp, max_submissions=3):
    tmp = Path(tmp)
    rd = tmp / "round"
    shutil.copytree(RUNS / "v0.5-sphere-held", rd, ignore=shutil.ignore_patterns("results", "README.md"))
    paper = tmp / "paper.txt"
    paper.write_text("\f".join(PAGES) + "\f")
    prereg = json.loads((rd / "prereg.json").read_text())
    prereg["paper"].update(text_sha256=core.sha256_file(paper), pages=len(PAGES), pdf_sha256="0" * 64)
    prereg["quotes"][0]["text"], prereg["quotes"][1]["text"] = Q41, Q42
    prereg["answer"]["max_submissions"] = max_submissions
    (rd / "prereg.json").write_text(json.dumps(prereg, indent=2))
    core.prepare(rd)
    return rd, paper


def submit(remit):
    return ("submit", {"remit": remit, "notes": "test", "quote_4_1": Q41, "quote_4_2": Q42,
                       "pages_read": "2, 3", "tools_used": "read_paper_page 2, submit_answer"})


def run(tmp, scripts, **kw):
    rd, paper = make_round(tmp, **kw)
    out = Path(tmp) / "out"
    it = iter(scripts)
    runner.run_round(rd, paper, out, lambda rid: FakeClient() if rid == "preflight" else FakeClient(next(it)),
                     allow_unclean=True, parallel=1)
    return rd, paper, out


@unittest.skipUnless(HAVE_REMIT, "needs a uofa with uofa_cli.remit (Surrogate REMIT); the pinned 0.20.0 has none")
class RemitRound(unittest.TestCase):
    def test_committed_v05_rounds_are_prepared_and_show_only_the_owners_public_fields(self):
        for name in ("sphere", "airfoil", "pipe"):
            rd = RUNS / f"v0.5-{name}-held"
            facts, problems = core.check_round(rd)
            self.assertEqual(problems, [], name)
            brief = (rd / "brief.md").read_text()
            owner = core.load_remit_owner(rd, json.loads((rd / "prereg.json").read_text()))
            self.assertIn("THE OWNER'S PART OF THE REMIT FORM", brief)
            for stratum in owner["intendedUse"]["useCasePopulation"]["strata"]:
                self.assertNotIn(stratum["name"], brief, f"{name}: the population is never shown")
            self.assertNotIn("solverNumericalError", brief)

    def test_v05_brief_and_tools_leak_no_word_the_v04_held_brief_did_not(self):
        for name in ("sphere", "airfoil", "pipe"):
            hits = {}
            for v in ("v0.4", "v0.5"):
                rd = RUNS / f"{v}-{name}-held"
                prereg = json.loads((rd / "prereg.json").read_text())
                text = (rd / "brief.md").read_text() + json.dumps(core.tool_definitions(prereg))
                hits[v] = set(core.leak_scan(text, prereg["leak_scan_words"]))
            self.assertLessEqual(hits["v0.5"], hits["v0.4"], name)

    def test_a_correct_remit_passes_first_time_and_is_written_out(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run(tmp, [[("page", 2), ("page", 3), submit(sphere_reviewer_part())]] * 5)
            runs = audit.audit_round(out, rd, paper)
            self.assertTrue(all(r["valid"] and r["remit_check"]["passed"] and r["remit_check"]["first_submission_passed"]
                                for r in runs))
            form = json.loads((out / "remit" / "S5H-1.remit.json").read_text())
            self.assertEqual(form["range"]["dataColumns"], ["D", "U", "nu", "fluid"])
            self.assertEqual(form["reviewedBy"]["run"], "S5H-1")

    def test_check_errors_go_back_to_the_run_and_a_fix_passes(self):
        owner = json.loads((RUNS / "v0.5-sphere-held" / "remit-owner.json").read_text())
        with TemporaryDirectory() as tmp:
            rd, paper, out = run(tmp, [[submit(demo_remit(owner, broken=True)), submit(demo_remit(owner))]] * 5)
            log = core.read_log(out / "runs" / "S5H-1.jsonl")
            first = next(r for r in log if r["kind"] == "tool_result" and r["name"] == "submit_answer")
            self.assertTrue(first["is_error"])
            self.assertIn("R-COL-01", first["result"])
            r = audit.audit_round(out, rd, paper)[0]
            self.assertTrue(r["valid"] and r["remit_check"]["passed"])
            self.assertFalse(r["remit_check"]["first_submission_passed"])
            self.assertEqual(r["remit_check"]["submissions"], 2)

    def test_a_remit_that_still_fails_is_scored_as_failed(self):
        owner = json.loads((RUNS / "v0.5-sphere-held" / "remit-owner.json").read_text())
        with TemporaryDirectory() as tmp:
            bad = demo_remit(owner, broken=True)
            rd, paper, out = run(tmp, [[submit(bad), submit(bad)]] * 5, max_submissions=2)
            audit.score_round(out, rd, FakeClient())   # the fake scorer says Y to everything
            md = audit.report(out, rd, paper)
            res = json.loads((out / "results.json").read_text())
            self.assertEqual(res["remit"]["passed"], 0)
            self.assertTrue(all(v == 0 for v in res["item_totals"].values()))
            self.assertIn("scored as failed", md)
            kept = json.loads((out / "remit" / "S5H-1.remit.json").read_text())   # kept as submitted, never fixed
            self.assertEqual(kept["range"]["inputs"][0]["column"], "D_not_a_column")

    def test_prose_where_a_number_goes_fails_the_shape_check(self):
        owner = json.loads((RUNS / "v0.5-sphere-held" / "remit-owner.json").read_text())
        reviewer = sphere_reviewer_part()
        reviewer["edges"]["regimeEdges"] = [{"coordinate": "D", "value": "about 0.05", "regimeAbove": "x"}]
        text, is_error, form, findings, final = core.remit_submission(owner, {"remit": reviewer}, 1, 3, "X", "m", "v0.5")
        self.assertTrue(is_error and not final and form is None)
        self.assertEqual({f["code"] for f in findings}, {"R-SCHEMA"})

    def test_a_tampered_check_result_voids_the_run(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run(tmp, [[submit(sphere_reviewer_part())]] * 5)
            path = out / "runs" / "S5H-1.jsonl"
            lines = path.read_text().splitlines()
            fixed = []
            for line in lines:
                rec = json.loads(line)
                if rec["kind"] == "tool_result" and rec["name"] == "submit_answer":
                    rec["result"] = "Received. The REMIT check passed. The run is over. (edited)"
                fixed.append(json.dumps(rec, sort_keys=True, ensure_ascii=False))
            path.write_text("\n".join(fixed) + "\n")
            r = audit.audit_round(out, rd, paper)[0]
            self.assertFalse(r["valid"])


if __name__ == "__main__":
    unittest.main()
