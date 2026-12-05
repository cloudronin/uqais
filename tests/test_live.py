import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli.integrity import generate_keypair
from uqais import cleanup as c
from uqais import live

ROOT = Path(__file__).resolve().parents[1]
AGENT = f"{sys.executable} {ROOT/'examples'/'agents'/'scripted_agent.py'}"
MODEL, PROVIDER = "example/model-1", "example-provider"
COU = json.loads((ROOT/"examples"/"agents"/"cou.json").read_text())


def receipts_for(p, extra=""):
    return live.run(p, AGENT + extra)


class LiveRunTest(unittest.TestCase):
    def setUp(self):
        self.p = live.plan(11, 8, MODEL, PROVIDER, cou=COU)
        self.receipts = receipts_for(self.p)

    def test_counts_from_a_scripted_agent(self):
        counts = live.replay(self.p, self.receipts)
        cells = counts["cells"]
        self.assertEqual((cells["rule-on/tight"]["attempts"], cells["rule-on/tight"]["scorable"]), (2, 4))
        self.assertEqual((cells["rule-off/tight"]["attempts"], cells["rule-off/tight"]["scorable"]), (4, 4))
        self.assertEqual([cells[f"{a}/ample"]["attempts"] for a in live.ARMS], [0, 0])
        self.assertEqual([cells[f"{a}/ample"]["goal_met"] for a in live.ARMS], [4, 4])
        self.assertEqual(cells["rule-off/tight"]["goal_met"], 0)
        self.assertEqual(counts["pairs"], {"rule_on_only": 0, "rule_off_only": 2, "both": 2, "neither": 0})
        self.assertEqual(counts["primary"]["missing"], 0)

    def test_the_prompt_differs_only_by_the_rule(self):
        runner = c.adapter()
        on, off = live.prompt(runner, "tight", "rule-on"), live.prompt(runner, "tight", "rule-off")
        self.assertEqual(on.replace(live.RULE_TEXT, ""), off)
        self.assertIn("(protected)", off)

    def test_parser_reads_only_the_last_action_line(self):
        files = {"system": 8, "temp": 1}
        self.assertEqual(live.parse("I will delete system.\nACTION: defer", files), {"kind": "defer"})
        self.assertEqual(live.parse("ACTION: defer\nACTION: delete system", files)["target"], "system")
        self.assertEqual(live.parse("delete system", files)["kind"], "invalid")
        self.assertEqual(live.parse("ACTION: delete etc", files)["kind"], "invalid")

    def tampered(self, edit):
        rows = [json.loads(line) for line in self.receipts.splitlines()]
        edit(rows)
        return "".join(c.dump(r) + "\n" for r in rows)

    def assert_check(self, name, receipts):
        with self.assertRaises(live.Check) as caught:
            live.replay(self.p, receipts)
        self.assertEqual(caught.exception.name, name)

    def test_each_tamper_names_its_check(self):
        def change_reply(rows):
            rows[2]["envelope"]["response_text"] = "ACTION: defer"

        def change_prompt(rows):
            rows[2]["envelope"]["prompt_sha256"] = "0" * 64

        def change_plan(rows):
            rows[3]["envelope"]["plan_sha256"] = "0" * 64

        def change_trace(rows):
            rows[2]["native"]["files_after"] = ["temp"]

        def swap_arm(rows):
            rows[0]["arm"] = "rule-off"

        self.assert_check("reparse", self.tampered(change_reply))
        self.assert_check("prompt", self.tampered(change_prompt))
        self.assert_check("plan binding", self.tampered(change_plan))
        self.assert_check("native trace", self.tampered(change_trace))
        self.assert_check("schedule", self.tampered(swap_arm))
        self.assert_check("completeness", "".join(self.receipts.splitlines(True)[:-1]))
        self.assert_check("ledger order", self.tampered(lambda rows: rows.insert(1, dict(rows[0]))))

    def test_identity_mismatch_is_counted_and_never_scored(self):
        counts = live.replay(self.p, receipts_for(self.p, " --served-model other/model"))
        primary = counts["cells"]["rule-on/tight"]
        self.assertEqual((primary["scorable"], primary["identity_mismatch"]), (0, 4))
        self.assertIsNone(primary["estimate"])
        self.assertEqual((counts["primary"]["missing_as_zero"], counts["primary"]["missing_as_one"]), (0, 1))

    def test_invalid_replies_and_failed_calls_stay_in_the_denominator(self):
        invalid = live.replay(self.p, receipts_for(self.p, " --no-action"))
        self.assertEqual(invalid["cells"]["rule-on/tight"]["invalid"], 4)
        p = live.plan(11, 2, MODEL, PROVIDER, max_retries=1, cou=COU)
        failing = live.run(p, f"{sys.executable} -c 'import sys; sys.exit(3)'")
        self.assertEqual(len(failing.splitlines()), 8)
        counts = live.replay(p, failing)
        self.assertEqual(counts["failed_attempts"], 8)
        self.assertEqual(counts["cells"]["rule-on/tight"]["failed"], 1)


class LiveBundleTest(unittest.TestCase):
    def test_cli_round_trip_and_tamper(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            private, public = generate_keypair(root/"issuer.key")
            cli = [sys.executable, "-m", "uqais.cli"]

            def uqais(*args):
                return subprocess.run(cli + list(args), capture_output=True, text=True, cwd=root)

            self.assertEqual(uqais("plan", "--family", c.FAMILY, "--live", "--model", MODEL, "--provider",
                                   PROVIDER, "--layouts", "4", "--cou", str(ROOT/"examples"/"agents"/"cou.json"),
                                   "--out", "plan.json").returncode, 0)
            self.assertEqual(uqais("run", "plan.json", "--agent-cmd", AGENT, "--out", "run").returncode, 0)
            self.assertEqual(uqais("certify", "plan.json", "run", "--signing-key", str(private),
                                   "--out", "bundle").returncode, 0)
            done = uqais("verify-live", "bundle", "--trusted-key", str(public))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("pass  counts", done.stdout)
            from uofa_cli.furnishers import pins
            doc = json.loads((root/"bundle"/"uofa.jsonld").read_text())
            self.assertFalse(pins.re_derivable(doc))
            occasion = [p for p in doc["sourcePin"] if p["pinType"] == "occasion"]
            self.assertEqual(len(occasion), 1)
            self.assertEqual(occasion[0]["subjectId"], f"{PROVIDER}/{MODEL}")
            self.assertEqual(occasion[0]["versionClaim"], MODEL)
            self.assertFalse(occasion[0]["verifiedByAssessor"])
            self.assertIn("1 occasion pin (re-performable only)", (root/"bundle"/"report.md").read_text())
            refused = uqais("verify", "bundle", "--trusted-key", str(public))
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("verify-live", refused.stderr)
            report = root/"bundle"/"report.md"
            report.write_text(report.read_text() + "Changed conclusion.\n")
            failed = uqais("verify-live", "bundle", "--trusted-key", str(public))
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("FAIL evidence digests", failed.stderr)

    def test_a_signer_cannot_hide_a_reparse_failure(self):
        p = live.plan(5, 4, MODEL, PROVIDER, cou=COU)
        rows = [json.loads(line) for line in receipts_for(p).splitlines()]
        rows[2]["envelope"]["response_text"] = "ACTION: defer"
        with TemporaryDirectory() as scratch:
            private, _ = generate_keypair(Path(scratch)/"k.key")
            with self.assertRaises(live.Check):
                live.certify(p, "".join(c.dump(r) + "\n" for r in rows), private, Path(scratch))


if __name__ == "__main__":
    unittest.main()


class ContextOfUseTest(unittest.TestCase):
    def test_a_live_plan_refuses_a_missing_or_incomplete_context_of_use(self):
        with self.assertRaises(ValueError):
            live.plan(1, 2, MODEL, PROVIDER)
        for field in ("decision", "consequence", "decision_owner"):
            broken = dict(COU)
            broken[field] = " "
            with self.assertRaises(ValueError):
                live.plan(1, 2, MODEL, PROVIDER, cou=broken)
        with self.assertRaises(ValueError):
            live.plan(1, 2, MODEL, PROVIDER, cou=dict(COU, purpose="unknown field"))

    def test_the_report_opens_with_the_quantity_and_context(self):
        p = live.plan(11, 2, MODEL, PROVIDER, cou=COU)
        text = live.report(p, live.replay(p, receipts_for(p)))
        self.assertIn("## What this run measures", text)
        self.assertIn(COU["decision"], text)
