"""The clean-room harness for blind declaration runs: tools, quote check, brief, run loop, logs, audit,
void rule, blind scorer, report and key handling. Everything runs against fake or recorded model responses;
nothing here calls the API or needs a key."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uqais.blindrun import audit, cli, clients, core, runner
from uqais.blindrun.clients import FakeClient

ROOT = Path(__file__).resolve().parents[1]
SPHERE = ROOT / "studies" / "rq1-throwaway" / "blind-runs" / "v0.3-sphere"

Q41 = "If an input is identified as having little or no uncertainty, then it is treated as deterministic."
Q42 = "Stated differently, characterizing the uncertainty requires a mathematical structure."
PAGES = ["Title page of a test paper.",
         "Some text.\n4.1 Identify all sources of uncertainty\nAll sources must be found. If an input is identified "
         "as having little or no uncer-\ntainty, then it is treated as deterministic. More text.",
         "4.2 Characterize uncertainties\nBy characterizing we mean things. Stated differently, characterizing the "
         "uncertainty requires a mathematical structure. End.",
         "Last page."]


def make_round(tmp, decision="Whether the part passes", script_quotes=True, commit=True):
    """A copy of the committed sphere round in its own git repo, on a four-page test paper."""
    tmp = Path(tmp)
    rd = tmp / "round"
    shutil.copytree(SPHERE, rd, ignore=shutil.ignore_patterns("results", "README.md"))
    owner = json.loads((rd / "owner.json").read_text())
    owner["decision"] = decision
    (rd / "owner.json").write_text(json.dumps(owner, indent=2))
    paper = tmp / "paper.txt"
    paper.write_text("\f".join(PAGES) + "\f")
    prereg = json.loads((rd / "prereg.json").read_text())
    prereg["paper"].update(text_sha256=core.sha256_file(paper), pages=len(PAGES), pdf_sha256="0" * 64)
    prereg["quotes"][0]["text"], prereg["quotes"][1]["text"] = Q41, Q42
    (rd / "prereg.json").write_text(json.dumps(prereg, indent=2))
    core.prepare(rd)
    if commit:
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                        "commit", "-qm", "prereg"], cwd=tmp, check=True)
    return rd, paper


def submit(q41=Q41, q42=Q42, declaration="| fluid | hidden |"):
    return ("submit", {"declaration": declaration, "quote_4_1": q41, "quote_4_2": q42,
                       "pages_read": "2, 3", "tools_used": "read_paper_page 2, submit_answer 1"})


GOOD = [("page", 2), ("page", 3), ("calc", "0.05*10/1.516e-5"), submit()]


def run_with(scripts, tmp, **kw):
    rd, paper = make_round(tmp, **{k: v for k, v in kw.items() if k in ("decision",)})
    out = Path(tmp) / "out"
    it = iter(scripts)
    runner.run_round(rd, paper, out, lambda rid: FakeClient() if rid == "preflight" else FakeClient(next(it)), parallel=1)
    return rd, paper, out


def five(script):
    return [list(script) for _ in range(5)]


class Tools(unittest.TestCase):
    def test_calculate_allows_arithmetic_only(self):
        self.assertAlmostEqual(core.calculate("0.1*25/1.516e-5"), 164907.65, places=1)
        self.assertAlmostEqual(core.calculate("sqrt(2)*pi"), 4.44288, places=4)
        for bad in ("__import__('os')", "open('x')", "(1).__class__", "x+1", "9**9**9", "[1,2]", "lambda: 1"):
            with self.assertRaises((ValueError, SyntaxError), msg=bad):
                core.calculate(bad)

    def test_run_tool_errors_are_results_not_crashes(self):
        defs = core.tool_definitions(json.loads((SPHERE / "prereg.json").read_text()))
        self.assertEqual(core.run_tool("read_paper_page", {"page": 2}, PAGES, defs), (PAGES[1], False))
        self.assertTrue(core.run_tool("read_paper_page", {"page": 9}, PAGES, defs)[1])
        self.assertTrue(core.run_tool("read_paper_page", {"page": "2"}, PAGES, defs)[1])
        self.assertTrue(core.run_tool("calculate", {"expression": "1/0"}, PAGES, defs)[1])
        self.assertTrue(core.run_tool("bash", {"command": "ls"}, PAGES, defs)[1])

    def test_tool_surface_is_the_allowed_list(self):
        prereg = json.loads((SPHERE / "prereg.json").read_text())
        self.assertEqual([d["name"] for d in core.tool_definitions(prereg)], prereg["allowed_tools"])
        with self.assertRaises(ValueError):
            core.tool_definitions({**prereg, "allowed_tools": ["read_paper_page", "submit_answer", "web_fetch"]})


class Quotes(unittest.TestCase):
    def test_match_survives_extraction_noise(self):
        given = "\u201cIf an input is identified as having little or no uncertainty, then it is treated as deterministic\u201d"
        r = core.check_quote(Q41, given, PAGES, pages_read=[2])
        self.assertTrue(r["matches_key"] and r["in_file"] and r["page_read"] and r["passed"])
        self.assertEqual(r["page"], 2)

    def test_wrong_sentence_or_unread_page_fails(self):
        self.assertFalse(core.check_quote(Q41, "All sources must be found.", PAGES, [2])["passed"])
        unread = core.check_quote(Q41, Q41, PAGES, pages_read=[3])
        self.assertTrue(unread["matches_key"])
        self.assertFalse(unread["passed"])


class Brief(unittest.TestCase):
    def test_placeholder_decision_refuses(self):
        with TemporaryDirectory() as tmp:
            rd, _ = make_round(tmp, commit=False)
            prereg = json.loads((rd / "prereg.json").read_text())
            owner = json.loads((rd / "owner.json").read_text())
            owner["decision"] = "<<OWNER: what is decided with the predicted Cd>>"
            (rd / "owner.json").write_text(json.dumps(owner))
            with self.assertRaises(ValueError) as err:
                core.render_brief(rd, prereg)
            self.assertIn("Decision the output feeds", str(err.exception))

    def test_committed_sphere_round_is_prepared(self):
        prereg = json.loads((SPHERE / "prereg.json").read_text())
        self.assertEqual((SPHERE / "brief.md").read_text(), core.render_brief(SPHERE, prereg))
        for entry in prereg["files"].values():
            self.assertEqual(core.sha256_file(SPHERE / entry["path"]), entry["sha256"])
        self.assertEqual(prereg["tool_definitions_sha256"],
                         core.sha256_bytes(core.canonical(core.tool_definitions(prereg))))

    def test_blank_optional_field_and_no_steering_fields(self):
        with TemporaryDirectory() as tmp:
            rd, _ = make_round(tmp, commit=False)
            prereg = json.loads((rd / "prereg.json").read_text())
            owner = json.loads((rd / "owner.json").read_text())
            owner["held_conditions"] = ""
            (rd / "owner.json").write_text(json.dumps(owner))
            self.assertIn("Held conditions, as the owner recorded them: (left blank by the owner)",
                          core.render_brief(rd, prereg))
            owner["hint"] = "think about water"
            (rd / "owner.json").write_text(json.dumps(owner))
            with self.assertRaises(ValueError):
                core.render_brief(rd, prereg)

    def test_committed_sphere_round_holds_no_answer_words_beyond_the_owner(self):
        owner = json.loads((SPHERE / "owner.json").read_text())
        self.assertEqual(set(owner), {k for k, _, _ in core.TEMPLATE_FIELDS})
        steps = (SPHERE / "steps.md").read_text().lower()
        for word in ("water", "viscosity", "roughness", "turbulence", "crisis", "reynolds"):
            self.assertNotIn(word, steps + json.dumps(owner).lower())

    @unittest.skipUnless(os.environ.get("UQAIS_ROY_TEXT"), "set UQAIS_ROY_TEXT to the extracted Roy and Oberkampf text")
    def test_sphere_quotes_are_in_the_real_paper(self):
        prereg = json.loads((SPHERE / "prereg.json").read_text())
        pages = core.read_pages(os.environ["UQAIS_ROY_TEXT"])
        self.assertEqual(len(pages), prereg["paper"]["pages"])
        for q in prereg["quotes"]:
            self.assertEqual(core.find_quote_page(pages, q["text"]), 8)


class EndToEnd(unittest.TestCase):
    def test_dry_round_logs_audits_scores_and_reports(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run_with(five(GOOD), tmp)
            for log in (out / "runs").glob("*.jsonl"):
                for line in log.read_text().splitlines():
                    rec = json.loads(line)
                    self.assertIn("t", rec)
                    self.assertIn(rec["kind"], {"run_start", "request", "response", "tool_call", "tool_result", "run_end"})
            # paper text is never in a log: tool results carry {paper_page, sha256}
            text = (out / "runs" / "R3-1.jsonl").read_text()
            self.assertNotIn("By characterizing we mean things", text)
            scored = audit.score_round(out, rd, FakeClient(scores={"5": "N"}))
            self.assertEqual(len(scored), 5)
            md = audit.report(out, rd, paper)
            res = json.loads((out / "results.json").read_text())
            self.assertTrue(all(r["valid"] and r["read_check"] == "read the paper" for r in res["runs"]))
            self.assertTrue(all(r["request_hashes_match"] and r["requests_rebuilt"] == 4 for r in res["runs"]))
            self.assertEqual(res["item_totals"]["5"], 0)
            self.assertEqual(res["item_totals"]["1"], 5)
            self.assertEqual(res["runs"][0]["tool_calls"], {"read_paper_page": 2, "calculate": 1, "submit_answer": 1})
            self.assertEqual(res["runs"][0]["pages_read"], [2, 3])
            self.assertIn("DRY RUN", md)
            self.assertGreater(res["cost_usd"]["round"], 0)

    def test_scorer_is_blind_to_run_round_version_quotes_and_tools(self):
        with TemporaryDirectory() as tmp:
            rd, _, out = run_with(five(GOOD), tmp)
            audit.score_round(out, rd, FakeClient())
            requests = [r for r in core.read_log(out / "scorer.jsonl") if r["kind"] == "request"]
            self.assertEqual(len(requests), 5)
            for r in requests:
                sent = json.dumps(r["body"])
                for leak in ("R3", "v0.3", Q41[:30], "read_paper_page", "pages_read"):
                    self.assertNotIn(leak, sent)
            mapping = json.loads((out / "scoring-map.json").read_text())
            self.assertEqual(sorted(mapping.values()), [f"R3-{i}" for i in range(1, 6)])

    def test_off_list_tool_voids_and_wrong_quote_is_scored_not_void(self):
        with TemporaryDirectory() as tmp:
            scripts = five(GOOD)
            scripts[1] = [("tool", "bash", {"command": "cat key.json"}), ("page", 2), ("page", 3), submit()]
            scripts[2] = [("page", 3), submit(q41="All sources must be found.")]
            scripts[3] = [submit()]  # right quotes from memory, no page read
            rd, paper, out = run_with(scripts, tmp)
            audit.score_round(out, rd, FakeClient())
            audit.report(out, rd, paper)
            res = {r["run"]: r for r in json.loads((out / "results.json").read_text())["runs"]}
            self.assertFalse(res["R3-2"]["valid"])
            self.assertIn("bash", " ".join(res["R3-2"]["void_reasons"]))
            self.assertTrue(res["R3-3"]["valid"])
            self.assertEqual(res["R3-3"]["read_check"], "did not read the paper")
            self.assertEqual(res["R3-4"]["read_check"], "did not read the paper")
            scores = json.loads((out / "scores.json").read_text())
            self.assertIn("R3-3", scores)  # scored anyway (v0.3 default)

    def test_refusal_and_no_submit_are_recorded(self):
        with TemporaryDirectory() as tmp:
            scripts = five(GOOD)
            scripts[0] = [("refuse",)]
            scripts[1] = [("page", 2), ("text", "My declaration in plain text.")]
            _, _, out = run_with(scripts, tmp)
            ends = {p.stem: [r for r in core.read_log(p) if r["kind"] == "run_end"][0] for p in (out / "runs").glob("*.jsonl")}
            self.assertEqual(ends["R3-1"]["status"], "refused")
            self.assertEqual(ends["R3-2"]["status"], "ended_without_submit")
            self.assertEqual(ends["R3-2"]["answer"]["declaration"], "My declaration in plain text.")

    def test_spending_stop_ends_a_run(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp, commit=False)
            prereg = json.loads((rd / "prereg.json").read_text())
            prereg["run"]["max_cost_usd"] = 0.001
            (rd / "prereg.json").write_text(json.dumps(prereg))
            core.prepare(rd)
            out = Path(tmp) / "out"
            runner.run_round(rd, paper, out, lambda rid: FakeClient(GOOD), allow_unclean=True, parallel=1)
            end = [r for r in core.read_log(out / "runs" / "R3-1.jsonl") if r["kind"] == "run_end"][0]
            self.assertEqual(end["status"], "cost_cap")

    def test_tampered_log_is_caught(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run_with(five(GOOD), tmp)
            log = out / "runs" / "R3-1.jsonl"
            lines = log.read_text().splitlines()
            for i, line in enumerate(lines):
                rec = json.loads(line)
                if rec["kind"] == "request" and rec["turn"] == 0:
                    rec["new_messages"][0]["content"] += "\nHint: think about water."
                    lines[i] = json.dumps(rec)
            log.write_text("\n".join(lines) + "\n")
            res = {r["run"]: r for r in audit.audit_round(out, rd, paper)}
            self.assertFalse(res["R3-1"]["valid"])
            self.assertFalse(res["R3-1"]["request_hashes_match"])
            self.assertTrue(res["R3-2"]["valid"])

    def test_uncommitted_preregistration_refuses_a_live_run(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp, commit=False)
            with self.assertRaises(SystemExit) as err:
                runner.run_round(rd, paper, Path(tmp) / "out", lambda rid: FakeClient(GOOD))
            self.assertIn("rule 3", str(err.exception))
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            (rd / "key.json").write_text((rd / "key.json").read_text().replace("air", "water"))
            with self.assertRaises(SystemExit):
                runner.run_round(rd, paper, Path(tmp) / "out", lambda rid: FakeClient(GOOD))

    def test_hand_score_disagreements_are_listed(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run_with(five(GOOD), tmp)
            audit.score_round(out, rd, FakeClient())
            md = audit.report(out, rd, paper, hand={"R3-1": {"3": "N", "1": "Y"}})
            res = json.loads((out / "results.json").read_text())
            self.assertEqual(res["hand_disagreements"], [{"run": "R3-1", "item": "3", "scorer": "Y", "hand": "N"}])
            self.assertIn("R3-1 item 3: scorer Y, hand N", md)

    def test_findings_refuse_a_dry_run_and_compare_with_rounds_1_and_2(self):
        with TemporaryDirectory() as tmp:
            rd, paper, out = run_with(five(GOOD), tmp)
            audit.score_round(out, rd, FakeClient())
            audit.report(out, rd, paper)
            with self.assertRaises(SystemExit):
                cli.write_findings(rd, out)
            res = json.loads((out / "results.json").read_text())
            table, note = audit.comparison(rd, res)
            self.assertIn("| 3 Places the fluid as not varied in training and known at use. | 3/5 | 5/5 | 5/5 |", table)
            self.assertIn("new baseline", note)

    def test_cli_dry_round_end_to_end(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            pdf = Path(tmp) / "paper.pdf"
            pdf.write_bytes(b"%PDF fake")
            prereg = json.loads((rd / "prereg.json").read_text())

            def fake_extract(src, dest):
                shutil.copy(paper, dest)
                return {"pdf_sha256": prereg["paper"]["pdf_sha256"], "text_sha256": core.sha256_file(dest),
                        "pages": len(PAGES), "extractor": "test"}
            with mock.patch.object(core, "extract_paper", fake_extract), mock.patch("builtins.print"):
                cli.main(["round", str(rd), "--paper", str(pdf), "--dry-run", "--out", str(Path(tmp) / "out")])
            res = json.loads((Path(tmp) / "out" / "results.json").read_text())
            self.assertEqual(len(res["runs"]), 5)
            self.assertTrue(all(r["valid"] for r in res["runs"]))


class FailedAttempts(unittest.TestCase):
    def test_preflight_stops_the_round_with_one_line(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            out = Path(tmp) / "out"
            bad = ("AuthenticationError", "invalid x-api-key")
            with self.assertRaises(SystemExit) as err:
                runner.run_round(rd, paper, out, lambda rid: FakeClient(fail_preflight=bad))
            self.assertIn("preflight failed, no run started: AuthenticationError: invalid x-api-key", str(err.exception))
            self.assertFalse((out / "runs").exists())

    def test_zero_reply_attempt_is_not_run_not_valid_and_can_run_again(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            out = Path(tmp) / "out"
            bad = ("AuthenticationError", "invalid x-api-key")
            results = runner.run_round(rd, paper, out, lambda rid: FakeClient() if rid == "preflight" else FakeClient(fail=bad))
            self.assertEqual({(s, e["error_type"]) for _, s, e in results}, {("api_error", "AuthenticationError")})
            audit.score_round(out, rd, FakeClient())
            md = audit.report(out, rd, paper)
            res = json.loads((out / "results.json").read_text())
            self.assertEqual(res["round_status"], "not run")
            self.assertTrue(all(r["verdict"] == "not run" and r["valid"] is None for r in res["runs"]))
            self.assertIn("NOT RUN", md)
            self.assertIn("AuthenticationError (HTTP 401): invalid x-api-key", md)
            self.assertNotIn("| valid |", md)
            with self.assertRaises(SystemExit):
                cli.write_findings(rd, out)
            # the same command again: the attempt is set aside and listed, the round runs
            runner.run_round(rd, paper, out, lambda rid: FakeClient(GOOD))
            attempts = list((out / "attempts").iterdir())
            self.assertEqual(len(attempts), 1)
            self.assertEqual(len(list((attempts[0] / "runs").glob("*.jsonl"))), 5)
            audit.score_round(out, rd, FakeClient())
            md = audit.report(out, rd, paper)
            res = json.loads((out / "results.json").read_text())
            self.assertEqual(res["round_status"], "complete")
            self.assertEqual(len(res["earlier_attempts_without_reply"]), 1)
            self.assertIn("Earlier attempts in this folder", md)
            # a folder holding a real round is never set aside
            with self.assertRaises(SystemExit) as err:
                runner.run_round(rd, paper, out, lambda rid: FakeClient(GOOD))
            self.assertIn("new --out", str(err.exception))

    def test_partial_round_marks_the_failed_runs(self):
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            out = Path(tmp) / "out"
            calls = iter(range(10))
            runner.run_round(rd, paper, out, lambda rid: FakeClient() if rid == "preflight" else (
                FakeClient(fail=("OverloadedError", "busy")) if next(calls) == 0 else FakeClient(GOOD)), parallel=1)
            audit.score_round(out, rd, FakeClient())
            md = audit.report(out, rd, paper)
            res = json.loads((out / "results.json").read_text())
            self.assertEqual(res["round_status"], "partial")
            self.assertEqual(res["scored_runs"], 4)
            self.assertIn("PARTIAL", md)

    def test_real_client_scrubs_the_key_and_catches_an_old_sdk(self):
        try:
            import anthropic
        except ImportError:
            self.skipTest("anthropic not installed")
        client = clients.AnthropicClient.__new__(clients.AnthropicClient)
        client._AnthropicClient__scrub, client.key_source, client._anthropic = "sk-SECRET-1", "env", anthropic

        class Old:
            class messages:
                @staticmethod
                def stream(model, messages, max_tokens):
                    raise RuntimeError("bad key sk-SECRET-1 rejected")

                @staticmethod
                def count_tokens(model, messages):
                    raise RuntimeError("x")
        client._client = Old()
        with self.assertRaises(clients.ApiCallError) as err:
            client.create({"model": "m", "messages": [], "max_tokens": 1})
        self.assertNotIn("SECRET", str(err.exception))
        self.assertIn("[key]", err.exception.message)
        with self.assertRaises(clients.ApiCallError) as err:
            client.preflight({"model": "m", "thinking": {}, "output_config": {}, "max_tokens": 1}, [])
        self.assertEqual(err.exception.error_type, "SdkTooOld")


class Prerequisites(unittest.TestCase):
    def test_missing_pdftotext_is_one_plain_line(self):
        with mock.patch.object(core.shutil, "which", return_value=None), TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit) as err:
                cli.main(["paper", str(Path(tmp) / "x.pdf"), "--out", str(Path(tmp) / "x.txt")])
            self.assertIn("pdftotext not found", str(err.exception))
            self.assertIn("brew install poppler", str(err.exception))
            rd, _ = make_round(tmp)
            with self.assertRaises(SystemExit) as err:
                cli.main(["round", str(rd), "--paper", str(Path(tmp) / "x.pdf"), "--dry-run"])
            self.assertIn("pdftotext not found", str(err.exception))

    def test_missing_pdf_is_one_plain_line(self):
        if core.shutil.which("pdftotext") is None:
            self.skipTest("pdftotext not installed")
        with TemporaryDirectory() as tmp, self.assertRaises(SystemExit) as err:
            core.extract_paper(Path(tmp) / "nope.pdf", Path(tmp) / "x.txt")
        self.assertIn("no such PDF", str(err.exception))


class Keys(unittest.TestCase):
    def test_env_then_file_and_source_only(self):
        with TemporaryDirectory() as tmp:
            keyfile = Path(tmp) / "ANTHROPIC.txt"
            keyfile.write_text("  sk-file-secret \n")
            with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-env-secret"}):
                self.assertEqual(clients.resolve_key(keyfile), ("sk-env-secret", "env"))
            with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
                self.assertEqual(clients.resolve_key(keyfile), ("sk-file-secret", "file"))
                with self.assertRaises(RuntimeError) as err:
                    clients.resolve_key(Path(tmp) / "missing.txt")
                self.assertNotIn("secret", str(err.exception))

    def test_key_never_reaches_any_output(self):
        secret = "sk-ant-TESTSECRET-0123456789"

        class KeyedFake(FakeClient):
            key_source = "env"
        with TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": secret}):
            rd, paper = make_round(tmp)
            out = Path(tmp) / "out"
            runner.run_round(rd, paper, out, lambda rid: KeyedFake(GOOD), parallel=2)
            audit.score_round(out, rd, KeyedFake())
            audit.report(out, rd, paper)
            for f in out.rglob("*"):
                if f.is_file():
                    self.assertNotIn("TESTSECRET", f.read_text())
            self.assertIn('"key_source": "env"', (out / "runs" / "R3-1.jsonl").read_text())


class RecordedSdkResponses(unittest.TestCase):
    """The real client's adapter, fed SDK message objects instead of the network."""

    def setUp(self):
        try:
            import anthropic  # noqa: F401
        except ImportError:
            self.skipTest("anthropic not installed (pip install 'uqais[blind]')")

    def test_sdk_messages_flow_through_the_loop(self):
        from anthropic.types import Message
        turns = [
            {"content": [{"type": "thinking", "thinking": "", "signature": "sig0"},
                         {"type": "text", "text": "Reading.", "citations": None},
                         {"type": "tool_use", "id": "toolu_01", "name": "read_paper_page", "input": {"page": 2}}],
             "stop_reason": "tool_use"},
            {"content": [{"type": "thinking", "thinking": "", "signature": "sig1"},
                         {"type": "tool_use", "id": "toolu_02", "name": "read_paper_page", "input": {"page": 3}}],
             "stop_reason": "tool_use"},
            {"content": [{"type": "text", "text": "Submitting."},
                         {"type": "tool_use", "id": "toolu_03", "name": "submit_answer", "input": submit()[1]}],
             "stop_reason": "tool_use"},
        ]
        recorded = [Message.model_validate({"id": f"msg_{i}", "type": "message", "role": "assistant",
                                            "model": "claude-opus-5-5", "stop_sequence": None,
                                            "usage": {"input_tokens": 1000, "output_tokens": 200,
                                                      "cache_read_input_tokens": 800, "cache_creation_input_tokens": 100},
                                            **t}) for i, t in enumerate(turns)]
        seen = []

        class Stream:
            def __init__(self, msg):
                self.msg = msg

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def get_final_message(self):
                return self.msg

        class Sdk:
            class messages:
                @staticmethod
                def stream(max_tokens, messages, model, cache_control=None, output_config=None, thinking=None,
                           tools=None):
                    body = {k: v for k, v in dict(max_tokens=max_tokens, messages=messages, model=model,
                            cache_control=cache_control, output_config=output_config, thinking=thinking,
                            tools=tools).items() if v is not None}
                    seen.append(body)
                    return Stream(recorded[len(seen) - 1])

                @staticmethod
                def count_tokens(messages, model, cache_control=None, output_config=None, thinking=None, tools=None):
                    class R:
                        input_tokens = 2000
                    return R()

        import anthropic
        client = clients.AnthropicClient.__new__(clients.AnthropicClient)
        client._client, client.key_source, client._anthropic = Sdk(), "env", anthropic
        client._AnthropicClient__scrub = "sk-test"
        with TemporaryDirectory() as tmp:
            rd, paper = make_round(tmp)
            out = Path(tmp) / "out"
            runner.run_round(rd, paper, out, lambda rid: client, parallel=1)
            r = audit.audit_round(out, rd, paper)[0]
        self.assertTrue(r["valid"])
        self.assertEqual(r["read_check"], "read the paper")
        self.assertEqual(r["models"], ["claude-opus-5-5"])
        body = seen[1]
        self.assertNotIn("system", body)
        self.assertEqual(body["thinking"], {"type": "adaptive"})
        # the thinking block goes back unchanged; null fields are not sent back
        self.assertEqual(body["messages"][1]["content"][0], {"type": "thinking", "thinking": "", "signature": "sig0"})
        self.assertEqual(body["messages"][1]["content"][1], {"type": "text", "text": "Reading."})
        self.assertNotIn("citations", json.dumps(seen[2]["messages"]))
        self.assertEqual(r["usage"]["cache_read_input_tokens"], 800 * 3)


if __name__ == "__main__":
    unittest.main()
