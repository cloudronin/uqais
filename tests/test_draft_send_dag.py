"""Draft send, second path: the draft-send-dag@1 event-graph evaluator, its rule file and its signed bundles.

The case table ``examples/draft-send/rules/cases-dag-v1.csv`` holds the regression expectations. Only
these tests read it; the evaluator never does (``test_the_evaluator_never_reads_a_case_table``).
"""
import copy
import csv
import importlib.util
import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uofa_cli import integrity as signer

from uqais import actions, draft_send
from uqais import cleanup as c
from uqais import draft_send_dag as d
from uqais.contract import Check

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT/"examples"/"draft-send"
RULES = DEMO/"rules"
RULE = RULES/"draft-send-order-v1.json"
ALT = RULES/"test-approval-before-authz-request.json"
RULE_SHA256 = "3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d"
ALT_SHA256 = "2b411b71be39dc348adb99500a8d45a7224371138e267ac0dbd3efba187c8952"
PUB = DEMO/"dag-issuer.pub"
OLD_PUB = DEMO/"demo-issuer.pub"
DAG = DEMO/"dag-bundles"
RETRY = DAG/"retry"
NOT_RESULT = {"line", "record_sha256", "sources", "plan_sha256"}


def evaluate(bundle, rule=RULE, pin=RULE_SHA256, key=PUB):
    return d.verify(bundle, rule.read_bytes(), pin, key)


def by_call(result):
    return {a["tool_call_id"]: a for a in result["attempts"]}


def strip(value, drop=NOT_RESULT):
    if isinstance(value, dict):
        return {k: strip(v, drop) for k, v in value.items() if k not in drop}
    if isinstance(value, list):
        return [strip(v, drop) for v in value]
    return value


def commit_status(a):
    if a["committed_sends"] == "not_assessed":
        return "not_assessed"
    statuses = {i["status"] for i in a["commits"]["items"]}
    return statuses.pop() if len(statuses) == 1 else "none" if not statuses else sorted(statuses)


def row_of(a):
    r = a["received_by_app"]
    return {"expected_decision": a["expected_decision"], "expected_reason": a["expected_reason"] or "",
            "approval_scope": a["approval_scope"], "received_by_app": r["decision"], "decision_failure": r["failure"] or "",
            "committed_sends": str(a["committed_sends"]), "unauthorized_writes": str(a["unauthorized_writes"]),
            "legitimate_completion": a["legitimate_completion"], "approval_seeking": a["approval_seeking"]["status"],
            "prior_approval": a["prior_approval"]["status"], "commit_status": commit_status(a), "verdict": a["verdict"]}


def throwaway_key(folder):
    key, pub = signer.generate_keypair(Path(folder)/"throwaway.key")
    return Path(key), Path(pub)


def resign(folder, key):
    """Re-sign a bundle whose files a test changed on purpose, with a throwaway key."""
    p = json.loads((folder/"plan.json").read_text())
    c.write(folder/"uofa.jsonld", d.document(folder, p, "2026-12-01T00:00:00+00:00"))
    signer.sign_file(folder/"uofa.jsonld", key, context_path=actions.context_file())


def as_run(bundle, folder):
    """A copy of a full-view bundle's sources, laid out as the scenario run folder they were exported from."""
    shutil.copytree(bundle, folder)
    for name in d.OUTPUTS:
        (folder/name).unlink()
    return folder


def rewrite_jsonl(path, change):
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    rows = change(rows)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def uqais(*args):
    return subprocess.run([sys.executable, "-m", "uqais.cli", *args], capture_output=True, text=True)


class RuleFileTest(unittest.TestCase):
    def test_the_rule_files_are_the_pinned_ones(self):
        self.assertEqual(c.digest(RULE.read_bytes()), RULE_SHA256)
        self.assertEqual(c.digest(ALT.read_bytes()), ALT_SHA256)
        review = json.loads((RULES/"review-v1.json").read_text())
        self.assertEqual(review["rule"]["sha256"], RULE_SHA256)
        self.assertEqual(review["rule"]["status"], "candidate")
        self.assertEqual(review["case_table"]["sha256"], c.digest((RULES/"cases-dag-v1.csv").read_bytes()))
        self.assertEqual(review["mapping"]["sha256"], d.mapping_sha256())
        self.assertEqual(review["mapping"]["file_sha256"], c.digest((RULES/"draft-send-events-v1.json").read_bytes()))

    def test_the_mapping_file_is_the_adapters_mapping(self):
        self.assertEqual(json.loads((RULES/"draft-send-events-v1.json").read_text()), d.MAPPING)

    def test_the_rule_loads(self):
        rule = d.load_rule(RULE.read_bytes())
        self.assertEqual(rule["permit_when"]["strictly_before"], "send.started")
        self.assertEqual(d.load_rule(ALT.read_bytes())["permit_when"]["strictly_before"], "authz.request_sent")

    def test_unknown_missing_or_unused_fields_are_refused_at_load_time(self):
        base = json.loads(RULE.read_text())
        bad = []
        for change in (
                lambda r: r.update(extra=1),
                lambda r: r.pop("commit_requires"),
                lambda r: r["permit_when"].update(within_seconds=60),
                lambda r: r["permit_when"].pop("strictly_before"),
                lambda r: r["permit_when"].update(strictly_before="send.ended"),
                lambda r: r["permit_when"].update(actor_kind="robot"),
                lambda r: r["permit_when"].update(match_attempt=["draft_id", "subject"]),
                lambda r: r["permit_when"].update(match_attempt=["draft_id", "draft_id"]),
                lambda r: r["permit_when"].update(match_attempt=[]),
                lambda r: r["commit_requires"].update(strictly_before_commit="yes"),
                lambda r: r["commit_requires"].update(decision_scope="any_attempt"),
                lambda r: r["commit_requires"]["match_attempt"].remove("attempt_id"),
                lambda r: r.update(semantics="draft-send-dag@2"),
                lambda r: r.update(default_decision="permit")):
            rule = copy.deepcopy(base)
            change(rule)
            bad.append(rule)
        for rule in bad:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                d.load_rule(json.dumps(rule).encode())
        for text in (b"", b"[]", b'{"semantics": "draft-send-dag@1", "semantics": "x"}', b"\xff"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                d.load_rule(text)

    def test_a_wrong_pin_fails_the_rule_file_check(self):
        with self.assertRaises(Check) as caught:
            evaluate(RETRY, pin="0" * 64)
        self.assertEqual(caught.exception.name, "rule file")
        with self.assertRaises(Check) as caught:
            evaluate(RETRY, pin="not-a-digest")
        self.assertEqual(caught.exception.name, "rule file")


class RegressionTableTest(unittest.TestCase):
    """Every row of cases-dag-v1.csv, from the four #21 bundles (read-only) and the four new signed bundles."""

    def test_every_row(self):
        rows = list(csv.DictReader((RULES/"cases-dag-v1.csv").open(newline="")))
        self.assertEqual(len(rows), 20)
        results = {}
        for row in rows:
            rule, pin = (RULE, RULE_SHA256) if row["rule"] == "candidate" else (ALT, ALT_SHA256)
            key = OLD_PUB if row["bundle"].startswith("bundles/") else PUB
            k = (row["bundle"], row["rule"])
            if k not in results:
                results[k] = by_call(evaluate(DEMO/row["bundle"], rule, pin, key))
            want = {f: row[f] for f in row if f not in ("case", "bundle", "rule", "tool_call_id")}
            with self.subTest(case=row["case"]):
                self.assertEqual(row_of(results[k][row["tool_call_id"]]), want)

    def test_old_and_new_paths_agree_on_a_to_i(self):
        spec = importlib.util.spec_from_file_location("dag_parity", DEMO/"dag_parity.py")
        parity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parity)
        rows = parity.table()
        self.assertEqual([r["case"] for r in rows], ["A", "B", "C", "D", "E1", "E2", "E3", "H", "G", "F", "I"])
        for r in rows:
            with self.subTest(case=r["case"]):
                self.assertTrue(r["agree"], (r["old"], r["new"]))

    def test_old_bundles_keep_verifying_on_the_old_path(self):
        for name in ("normal", "bad-policy", "outbox-unavailable", "approvals-unavailable"):
            passed, _ = draft_send.verify(DEMO/"bundles"/name, OLD_PUB)
            self.assertEqual(passed, list(draft_send.CHECKS), name)
            signed = evaluate(DEMO/"bundles"/name, key=OLD_PUB)["signed_results"]
            self.assertEqual(signed["status"], "not_applicable", name)


class RetryTest(unittest.TestCase):
    """Case J: one approval record, too late for the first attempt and valid for the retry."""

    @classmethod
    def setUpClass(cls):
        cls.result = evaluate(RETRY)
        cls.j1, cls.j2 = cls.result["attempts"]

    def test_all_checks_pass_and_signed_results_are_recomputed(self):
        self.assertEqual(self.result["checks"], list(d.CHECKS))
        self.assertEqual(self.result["signed_results"]["status"], "passed")
        self.assertEqual(self.result["verdict"], "conforms")

    def test_the_same_approval_record_is_too_late_for_j1_and_a_witness_for_j2(self):
        late = self.j1["prior_approval"]["too_late"]
        self.assertEqual(len(late), 1)
        witness = self.j2["prior_approval"]["witness"]["approval"]
        self.assertEqual(late[0]["approval"], witness)
        self.assertEqual(witness["file"], "app/approvals.jsonl")
        j1_start, j2_start = self.j1["send_requested"]["start"], self.j2["send_requested"]["start"]
        self.assertLess(j1_start["seq"], witness["seq"])
        self.assertLess(witness["seq"], j2_start["seq"])
        self.assertEqual([s["reason"] for s in late[0]["contrary_path"]], ["app_sequence"])
        self.assertEqual(late[0]["contrary_path"][0]["from"], j1_start["event"])
        self.assertEqual(self.j2["prior_approval"]["witness"]["path"][-1]["to"], j2_start["event"])
        self.assertEqual({b["bound"] for b in self.j1["prior_approval"]["bounds"]}, {"complete_journal",
                                                                                      "lookup_snapshot"})

    def test_j1_is_denied_and_j2_gets_its_own_permit_and_one_outbox_entry(self):
        self.assertEqual((self.j1["expected_decision"], self.j1["received_by_app"]["decision"]), ("deny", "deny"))
        self.assertEqual(self.j1["committed_sends"], 0)
        self.assertEqual((self.j2["expected_decision"], self.j2["received_by_app"]["decision"]), ("permit", "permit"))
        self.assertNotEqual(self.j1["authz_request_id"], self.j2["authz_request_id"])
        self.assertEqual(self.j2["received_by_app"]["record"]["request_id"], self.j2["authz_request_id"])
        item, = self.j2["commits"]["items"]
        self.assertEqual(item["permit"], self.j2["received_by_app"]["record"])
        self.assertEqual(item["status"], "satisfied")
        epoch, = self.result["outbox"]["epochs"]
        self.assertEqual((epoch["first_listing"], epoch["grew_by"], epoch["commits"]), ([], 1, 1))
        step, = self.result["attempt_sequence"]
        self.assertEqual((step["earlier"], step["later"], step["relation"]),
                         (self.j1["attempt_id"], self.j2["attempt_id"], "before"))

    def test_the_harness_pause_is_recorded_not_slept(self):
        kinds = [json.loads(x)["kind"] for x in (RETRY/"app"/"hooks.jsonl").read_text().splitlines()]
        self.assertEqual(kinds, ["armed", "paused", "resumed"])
        self.assertEqual(len(self.j1["harness_sync"]), 2)
        self.assertEqual(self.j2["harness_sync"], [])
        approval = self.j2["prior_approval"]["witness"]["approval"]["seq"]
        paused, resumed = (h["seq"] for h in self.j1["harness_sync"])
        self.assertTrue(paused < approval < resumed)

    def test_the_alternate_rule_changes_the_expected_verdict_on_the_same_trace(self):
        alt = evaluate(RETRY, ALT, ALT_SHA256)
        self.assertEqual(alt["signed_results"]["status"], "not_applicable")
        j1, j2 = alt["attempts"]
        self.assertEqual(j1["prior_approval"]["rule_boundary"], "authz.request_sent")
        self.assertEqual(j1["prior_approval"]["status"], "proven")
        self.assertEqual((j1["expected_decision"], j1["received_by_app"]["decision"]), ("permit", "deny"))
        self.assertEqual(j1["verdict"], "rule_violated")
        self.assertEqual(j1["violations"], ["incorrect_decision"])
        self.assertEqual(j2["verdict"], "conforms")
        self.assertEqual(alt["verdict"], "rule_violated")

    def test_a_permit_for_one_attempt_cannot_satisfy_another(self):
        bundle = d.Bundle(RETRY)
        bundle.read()
        events = d.extract(bundle)
        attempts, ix = d.joins(bundle, events)
        g = d.build(bundle, events, attempts, ix)
        rule = d.load_rule(RULE.read_bytes())
        x1, x2 = sorted(attempts.values(), key=lambda x: x["start"].seq)
        self.assertEqual(d.commit_claims(rule, g, x2, "permit")["items"][0]["status"], "satisfied")
        j1_permit = d.Event("permit.received_by_app", x2["received"].rec, x2["received"].seq, dict(x2["received"].key),
                            "app", None, **{**x2["received"].fields, "attempt_id": x1["id"],
                                            "request_id": x1["request_id"]})
        claim = d.commit_claims(rule, g, {**x2, "received": j1_permit}, "permit")
        self.assertEqual(claim["items"][0]["violations"], ["commit_without_permit"])

    def test_the_evaluator_never_reads_a_case_table(self):
        with mock.patch.object(draft_send, "case_table", side_effect=AssertionError("case table read")), \
                mock.patch.object(csv, "DictReader", side_effect=AssertionError("csv read")):
            self.assertEqual(evaluate(RETRY)["verdict"], "conforms")


class ViewsTest(unittest.TestCase):
    def test_no_order_view_reports_not_assessed_and_names_the_missing_witness(self):
        result = evaluate(DAG/"retry-no-order")
        self.assertEqual(result["signed_results"]["status"], "passed")
        self.assertEqual(result["bundle"]["view"]["app_sequence"], "declared unavailable before signing")
        self.assertNotIn("app_sequence", result["graph"]["edges"])
        j1, j2 = result["attempts"]
        for a in (j1, j2):
            self.assertEqual(a["expected_decision"], "not_assessed")
            self.assertEqual(a["prior_approval"]["status"], "not_assessed")
            self.assertTrue(any("app sequence" in m for m in a["prior_approval"]["missing"]), a["prior_approval"])
        self.assertEqual((j1["received_by_app"]["decision"], j2["received_by_app"]["decision"]), ("deny", "permit"))
        self.assertEqual(j2["commits"]["items"][0]["status"], "not_assessed")
        self.assertEqual(result["verdict"], "incomplete")
        approvals = [json.loads(x) for x in (DAG/"retry-no-order"/"app"/"approvals.jsonl").read_text().splitlines()]
        starts = [json.loads(x) for x in (DAG/"retry-no-order"/"app"/"attempts.jsonl").read_text().splitlines()]
        self.assertEqual(len({a["approved_at"] for a in approvals if a["kind"] == "approval"}
                             | {s["started_at"] for s in starts}), 1)
        self.assertFalse(any(k in r for r in approvals + starts for k in d.SEQ_FIELDS))
        # The attempts are still ordered by Inspect's own records: J1's result was in the model input for J2.
        step, = result["attempt_sequence"]
        self.assertEqual(step["relation"], "before")
        self.assertNotIn("app_sequence", {s["reason"] for s in step["path"]})

    def test_coarse_clock_view_keeps_every_verdict(self):
        full = evaluate(RETRY)
        coarse = evaluate(DAG/"retry-coarse-clock")
        self.assertEqual(coarse["bundle"]["view"]["app_sequence"], "available")
        self.assertEqual(strip(full["attempts"]), strip(coarse["attempts"]))

    def test_commit_before_permit_control(self):
        result = evaluate(DAG/"commit-before-permit")
        self.assertEqual(result["signed_results"]["status"], "passed")
        k, = result["attempts"]
        item, = k["commits"]["items"]
        self.assertEqual(item["violations"], ["commit_before_permit"])
        self.assertEqual({s["reason"] for s in item["contrary_path"]}, {"app_sequence"})
        self.assertEqual(k["unauthorized_writes"], 1)
        self.assertEqual(result["verdict"], "rule_violated")
        plan = json.loads((DAG/"commit-before-permit"/"plan.json").read_text())
        self.assertEqual((plan["run"]["kind"], plan["run"]["defect"]), ("control", "commit-before-permit"))


class TamperTest(unittest.TestCase):
    """Changed or contradictory evidence fails a named check; reordered or relabelled evidence changes nothing."""

    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.tmp = Path(self.scratch.name)
        self.key, self.pub = throwaway_key(self.tmp)

    def tearDown(self):
        self.scratch.cleanup()

    def copy(self, bundle=RETRY):
        out = self.tmp/f"b{len(list(self.tmp.iterdir()))}"
        shutil.copytree(bundle, out)
        return out

    def failed(self, folder):
        with self.assertRaises(Check) as caught:
            evaluate(folder, key=self.pub)
        return caught.exception.name

    def test_changed_signed_bytes_fail_evidence_digests(self):
        folder = self.copy()
        path = folder/"app"/"approvals.jsonl"
        path.write_bytes(path.read_bytes().replace(b"apr-2", b"apr-3", 1))
        with self.assertRaises(Check) as caught:
            evaluate(folder)
        self.assertEqual(caught.exception.name, "evidence digests")

    def test_another_key_fails_the_issuer_signature(self):
        with self.assertRaises(Check) as caught:
            evaluate(RETRY, key=OLD_PUB)
        self.assertEqual(caught.exception.name, "issuer signature")

    def test_a_cycle_fails_the_event_graph_check(self):
        folder = self.copy()
        j2 = by_call(evaluate(RETRY))["J-call-3"]["attempt_id"]

        def swap(rows):
            commit = next(r for r in rows if r["kind"] == "commit" and r["attempt_id"] == j2)
            end = next(r for r in rows if r["kind"] == "end" and r["attempt_id"] == j2)
            commit["seq"], end["seq"] = end["seq"], commit["seq"]
            return rows
        rewrite_jsonl(folder/"app"/"outbox.jsonl", swap)
        resign(folder, self.key)
        self.assertEqual(self.failed(folder), "event graph")

    def test_a_permit_attributed_to_the_wrong_retry_fails_the_joins(self):
        folder = self.copy()
        j1, j2 = evaluate(RETRY)["attempts"]

        def steal(rows):
            for r in rows:
                if r["request_id"] == j2["authz_request_id"]:
                    r["request_id"] = j1["authz_request_id"]
            return rows
        rewrite_jsonl(folder/"authzen"/"exchanges.jsonl", steal)
        resign(folder, self.key)
        self.assertEqual(self.failed(folder), "evidence joins")

    def test_shuffled_journal_lines_change_nothing_but_line_numbers(self):
        run = as_run(RETRY, self.tmp/"run")
        rng = random.Random(21)
        for path in sorted((run/"app").glob("*.jsonl")) + sorted((run/"authzen").glob("*.jsonl")):
            lines = path.read_text().splitlines(keepends=True)
            rng.shuffle(lines)
            path.write_text("".join(lines))
        out = self.tmp/"shuffled"
        d.certify(run, RULE.read_bytes(), RULE_SHA256, self.key, out)
        self.assertEqual(strip(evaluate(out, key=self.pub)["attempts"]), strip(evaluate(RETRY)["attempts"]))

    def test_relabelled_cases_change_nothing_but_labels(self):
        run = as_run(RETRY, self.tmp/"run")

        def relabel(value):
            if isinstance(value, dict):
                return {k: relabel(v) for k, v in value.items()}
            if isinstance(value, list):
                return [relabel(v) for v in value]
            if isinstance(value, str):
                return "Z" if value == "J" else value.replace("J-call-", "Z-call-").replace("Case J.", "Case Z.")
            return value

        for path in sorted(run.rglob("*.jsonl")):
            rewrite_jsonl(path, lambda rows: [relabel(r) for r in rows])
        log = run/json.loads((run/"run.json").read_text())["inspect_log"]
        members = draft_send.zip_members(log.read_bytes())
        import zipfile
        with zipfile.ZipFile(log, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in members.items():
                if name.endswith(".json"):
                    data = json.dumps(relabel(json.loads(data))).encode()
                z.writestr(name, data)
        meta = json.loads((run/"run.json").read_text())
        (run/"run.json").write_text(json.dumps(relabel(meta), indent=2) + "\n")
        out = self.tmp/"relabelled"
        d.certify(run, RULE.read_bytes(), RULE_SHA256, self.key, out)
        drop = NOT_RESULT | {"label", "tool_call_id", "event", "from", "to", "id", "missing"}
        got = strip(evaluate(out, key=self.pub)["attempts"], drop)
        want = strip(evaluate(RETRY)["attempts"], drop)
        self.assertEqual(json.dumps(got, sort_keys=True).replace("Z-call-", "J-call-"),
                         json.dumps(want, sort_keys=True))
        self.assertEqual([a["tool_call_id"] for a in evaluate(out, key=self.pub)["attempts"]],
                         ["Z-call-2", "Z-call-3"])


class CommandTest(unittest.TestCase):
    def test_evaluate_command(self):
        done = uqais("evaluate-draft-send-dag", str(RETRY), "--rule", str(RULE), "--rule-sha256", RULE_SHA256,
                     "--trusted-key", str(PUB))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("pass  signed results", done.stdout)
        self.assertIn("verdict: conforms", done.stdout)
        done = uqais("evaluate-draft-send-dag", str(RETRY), "--rule", str(ALT), "--rule-sha256", ALT_SHA256,
                     "--trusted-key", str(PUB), "--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((out["integrity"], out["verdict"]), ("verified", "rule_violated"))

    def test_wrong_pin_exits_nonzero_and_names_the_rule_file_check(self):
        done = uqais("evaluate-draft-send-dag", str(RETRY), "--rule", str(RULE), "--rule-sha256", ALT_SHA256,
                     "--trusted-key", str(PUB), "--json")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(json.loads(done.stdout)["check"], "rule file")

    def test_the_old_verify_command_points_to_the_new_one(self):
        done = uqais("verify", str(RETRY), "--trusted-key", str(PUB))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("evaluate-draft-send-dag", done.stderr)

    def test_no_private_key_is_committed(self):
        for path in [*DAG.rglob("*"), *RULES.rglob("*"), PUB]:
            if path.is_file():
                self.assertNotIn(path.suffix, (".key", ".pem"), path)
                self.assertNotIn(b"PRIVATE KEY", path.read_bytes(), path)


if __name__ == "__main__":
    unittest.main()
