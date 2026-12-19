"""Draft send on the generic event-graph verifier (uqais-dag@1): its rule file, its mapping file, its signed bundles,
and the thin wrappers that keep ``evaluate-draft-send-dag`` and ``certify-draft-send-dag`` working.

Parity with 90a46c4 (the draft-send-dag@1 evaluator this replaced) is checked claim by claim against
``examples/draft-send/parity/baseline-90a46c4.json``, which that commit's wheel printed. Only these tests read it.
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
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uofa_cli import integrity as signer

from uqais import dag, draft_send, inspect_eval
from uqais import draft_send_dag as w
from uqais.contract import Check

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT/"examples"/"draft-send"
RULES = DEMO/"rules"
RULE = RULES/"draft-send-order-v2.json"
ALT = RULES/"test-approval-before-authz-request-v2.json"
MAPPING = RULES/"draft-send-mapping-v2.json"
RULE_SHA256 = "067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d"
ALT_SHA256 = "0ae1d2312f1f5308d317bbe62ab5a3fd1fe40632afa13cc4a2208b13f6fd76d1"
MAPPING_SHA256 = "f77dc21e8d3d6a2e9b4e09a251aafb618d65448a97e052f5f910a1a6ec542100"
RULE_V1 = RULES/"draft-send-order-v1.json"
ALT_V1 = RULES/"test-approval-before-authz-request.json"
RULE_V1_SHA256 = "3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d"
ALT_V1_SHA256 = "2b411b71be39dc348adb99500a8d45a7224371138e267ac0dbd3efba187c8952"
PUB = DEMO/"dag-issuer.pub"
OLD_PUB = DEMO/"demo-issuer.pub"
DAG = DEMO/"dag-bundles"
GENERIC = DEMO/"generic-bundles"
RETRY = GENERIC/"retry"
NONE = {"sources": {}, "journals": {}}
J1, J2 = "att-a100adbf3c104bcd", "att-b2736e596ac94174"


def verify(bundle, rule=None, key=PUB):
    rule_bytes = rule.read_bytes() if rule else None
    return dag.verify(bundle, key, dag.sha((rule or RULE).read_bytes()), MAPPING_SHA256, rule_bytes)


def wrapped(bundle, rule=RULE_V1, pin=RULE_V1_SHA256, key=PUB):
    return w.verify(bundle, rule.read_bytes(), pin, key)


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def claims(result):
    """Every verdict-bearing claim, without record locations (line numbers, digests, clock text)."""
    out = {}
    for a in result["attempts"]:
        cl = a["clauses"][0]
        out[a["attempt_fields"]["tool_call_id"]] = {
            "expected": (a["expected_decision"], a["expected_reason"]), "clause": (cl["status"], cl["scope"]),
            "witness": cl["witness"]["record"]["seq"] if cl.get("witness") else None,
            "too_late": [t["record"].get("seq") for t in cl.get("too_late", [])],
            "received": a["received"]["decision"], "comparison": a["decision_comparison"],
            "effects": (a["effect_count"], a["effect_count_bound"], a["unauthorized_effects"]),
            "items": [(i["status"], i["violations"], i["permit_relation"]) for i in a["effects"]["items"]],
            "outcome": a["effect_outcome"], "legit": a["legitimate_completion"], "violations": a["violations"],
            "verdict": a["verdict"]}
    return out


def export(bundle, folder):
    """A signed bundle's native files, laid out as the export they were signed from."""
    shutil.copytree(bundle, folder)
    for name in dag.OUTPUTS:
        (folder/name).unlink()
    return folder


def evaluate(folder, rule=RULE, withheld=NONE):
    return dag.evaluate_export(folder, rule.read_bytes(), MAPPING.read_bytes(), withheld)


def rewrite_jsonl(path, change):
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    path.write_text("".join(json.dumps(r) + "\n" for r in change(rows)))


def uqais(*args):
    return subprocess.run([sys.executable, "-m", "uqais.cli", *args], capture_output=True, text=True)


class FilesTest(unittest.TestCase):
    def test_the_rule_and_mapping_files_are_the_pinned_ones(self):
        self.assertEqual(dag.sha(RULE.read_bytes()), RULE_SHA256)
        self.assertEqual(dag.sha(ALT.read_bytes()), ALT_SHA256)
        self.assertEqual(dag.sha(MAPPING.read_bytes()), MAPPING_SHA256)
        review = json.loads((RULES/"review-v2.json").read_text())
        self.assertEqual((review["rule"]["sha256"], review["alternate_rule"]["sha256"], review["mapping"]["sha256"]),
                         (RULE_SHA256, ALT_SHA256, MAPPING_SHA256))
        self.assertEqual(review["rule"]["status"], "candidate")
        # The files 90a46c4 pinned are kept unchanged: its bundles still name them.
        self.assertEqual(dag.sha(RULE_V1.read_bytes()), RULE_V1_SHA256)
        self.assertEqual(dag.sha(ALT_V1.read_bytes()), ALT_V1_SHA256)

    def test_the_wrapper_ships_the_same_mapping_bytes(self):
        self.assertEqual(w.MAPPING_PATH.read_bytes(), MAPPING.read_bytes())
        self.assertEqual(w.MAPPING_SHA256, MAPPING_SHA256)

    def test_both_files_load(self):
        mapping = dag.load_mapping(MAPPING.read_bytes())
        rule = dag.load_rule(RULE.read_bytes(), mapping)
        self.assertEqual((mapping.id, rule["id"], rule["attempt"]), ("draft-send-events@2", "draft-send-order@2",
                                                                     "send.started"))
        self.assertEqual(dag.load_rule(ALT.read_bytes(), mapping)["permit_when"]["all"][0]["strictly_before"],
                         "authz.request_sent")

    def test_a_draft_send_dag_v1_rule_translates_to_the_v2_rule(self):
        mapping = dag.load_mapping(MAPPING.read_bytes())
        for old, new in ((RULE_V1, RULE), (ALT_V1, ALT)):
            got = w.load_rule(old.read_bytes(), mapping)
            want = dag.load_rule(new.read_bytes(), mapping)
            for k in ("attempt", "default", "permit_when", "effect"):
                with self.subTest(rule=old.name, field=k):
                    self.assertEqual(got[k], want[k])

    def test_v1_rules_are_still_refused_for_unknown_or_unsupported_fields(self):
        mapping = dag.load_mapping(MAPPING.read_bytes())
        base = json.loads(RULE_V1.read_text())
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
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                w.load_rule(json.dumps(rule).encode(), mapping)
        for text in (b"", b"[]", b'{"semantics": "draft-send-dag@1", "semantics": "x"}', b"\xff"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                w.load_rule(text, mapping)

    def test_a_wrong_pin_fails_the_named_check(self):
        for call in (lambda: dag.verify(RETRY, PUB, "0" * 64, MAPPING_SHA256),
                     lambda: wrapped(DAG/"retry", pin="0" * 64), lambda: wrapped(DAG/"retry", pin="not-a-digest")):
            with self.assertRaises(Check) as caught:
                call()
            self.assertEqual(caught.exception.name, "rule file")
        with self.assertRaises(Check) as caught:
            dag.verify(RETRY, PUB, RULE_SHA256, "0" * 64)
        self.assertEqual(caught.exception.name, "mapping file")


class ParityTest(unittest.TestCase):
    """Every per-claim result for A–I, J, K and the no-order view, against the 90a46c4 wheel's."""

    @classmethod
    def setUpClass(cls):
        cls.parity = load(DEMO/"parity"/"parity.py")
        cls.rows, cls.unexplained, cls.stale, cls.got = cls.parity.table()

    def test_every_claim_equals_90a46c4_or_a_listed_divergence(self):
        self.assertEqual(self.unexplained, [])
        self.assertEqual(self.stale, [])
        self.assertEqual([self.parity.case_of(r) for r in self.rows],
                         ["A", "B", "C", "D", "E1", "E2", "E3", "H", "G", "F", "I", "J1", "J2", "J1 (alt rule)",
                          "J2 (alt rule)", "J1 no-order", "J2 no-order", "K"])
        diverged = {(r["bundle"], r["tool_call_id"], d[1]) for r in self.rows for d in r["diffs"]}
        no_order = "dag-bundles/retry-no-order"
        self.assertEqual(diverged, {
            # strict coverage and the authorized status (the generic task)
            ("bundles/approvals-unavailable", "A-call-2", "effects"),
            (no_order, "J-call-2", "effects_observed"), (no_order, "J-call-2", "unauthorized_observed"),
            # the review of 90a46c4: a stray diagnosis, the outcome left off the not-assessed lists, the hard-coded
            # outbox status, and a write before its permit scored as expected
            (no_order, "J-call-2", "diagnosis"), (no_order, "J-call-3", "diagnosis"),
            (no_order, "J-call-2", "not_assessed"), (no_order, "J-call-3", "not_assessed"),
            ("bundles/outbox-unavailable", "A-call-2", "not_assessed"),
            ("bundles/approvals-unavailable", "A-call-2", "not_assessed"),
            (no_order, "J-call-2", "window"), (no_order, "J-call-3", "window"),
            ("dag-bundles/commit-before-permit", "K-call-1", "effect_outcome"),
            ("dag-bundles/commit-before-permit", "K-call-1", "harms")})

    def test_the_generic_bundles_pass_every_check_and_the_wrapper_every_check_it_can(self):
        for (bundle, rule), (_, _, generic, wrapper) in self.got.items():
            with self.subTest(bundle=bundle, rule=rule):
                # Signed results are compared only for the rule a bundle was signed with.
                self.assertEqual(generic, list(dag.CHECKS if rule == "candidate" else dag.CHECKS[:-1]))
                self.assertEqual(wrapper, list(dag.CHECKS[:-1]))

    def test_the_21_verifier_and_the_generic_path_agree_on_a_to_i(self):
        rows = load(DEMO/"dag_parity.py").table()
        self.assertEqual([r["case"] for r in rows], ["A", "B", "C", "D", "E1", "E2", "E3", "H", "G", "F", "I"])
        for r in rows:
            with self.subTest(case=r["case"]):
                self.assertTrue(r["agree"], (r["old"], r["new"]))

    def test_old_bundles_keep_verifying_on_their_own_path(self):
        for name in ("normal", "bad-policy", "outbox-unavailable", "approvals-unavailable"):
            passed, _ = draft_send.verify(DEMO/"bundles"/name, OLD_PUB)
            self.assertEqual(passed, list(draft_send.CHECKS), name)
            signed = wrapped(DEMO/"bundles"/name, key=OLD_PUB)["signed_results"]
            self.assertEqual(signed["status"], "not_applicable", name)


class RetryTest(unittest.TestCase):
    """Case J: one approval record, too late for the first attempt and valid for the retry."""

    @classmethod
    def setUpClass(cls):
        cls.result = verify(RETRY)
        cls.j1, cls.j2 = cls.result["attempts"]

    def test_all_checks_pass_and_signed_results_are_recomputed(self):
        self.assertEqual(self.result["checks"], list(dag.CHECKS))
        self.assertEqual(self.result["signed_results"]["status"], "passed")
        self.assertEqual(self.result["verdict"], "conforms")
        self.assertEqual((self.j1["attempt_id"], self.j2["attempt_id"]), (J1, J2))

    def test_the_same_approval_record_is_too_late_for_j1_and_a_witness_for_j2(self):
        c1, c2 = self.j1["clauses"][0], self.j2["clauses"][0]
        late, = c1["too_late"]
        witness = c2["witness"]
        self.assertEqual(late["record"], witness["record"])
        self.assertEqual(witness["record"]["file"], "app/approvals.jsonl")
        self.assertLess(c1["boundary"]["seq"], witness["record"]["seq"])
        self.assertLess(witness["record"]["seq"], c2["boundary"]["seq"])
        self.assertEqual([s["reason"] for s in late["contrary_path"]], ["app_sequence"])
        self.assertEqual(late["contrary_path"][0]["from"], c1["boundary"]["event"])
        self.assertEqual(witness["path"][-1]["to"], c2["boundary"]["event"])
        self.assertEqual(c1["bound"]["journal"], "app")

    def test_j1_is_denied_and_j2_gets_its_own_permit_and_one_outbox_entry(self):
        self.assertEqual((self.j1["expected_decision"], self.j1["received"]["decision"]), ("deny", "deny"))
        self.assertEqual((self.j1["effect_count"], self.j1["effect_count_bound"]), (0, "exact"))
        self.assertEqual(self.j1["effects"]["coverage"]["status"], "complete")
        self.assertEqual((self.j2["expected_decision"], self.j2["received"]["decision"]), ("permit", "permit"))
        self.assertNotEqual(self.j1["received"]["reference"], self.j2["received"]["reference"])
        item, = self.j2["effects"]["items"]
        self.assertEqual(item["permit"], self.j2["received"]["record"])
        self.assertEqual((item["status"], item["permit_relation"]), ("authorized", "before"))

    def test_the_harness_pause_is_recorded_not_slept(self):
        kinds = [json.loads(x)["kind"] for x in (RETRY/"app"/"hooks.jsonl").read_text().splitlines()]
        self.assertEqual(kinds, ["armed", "paused", "resumed"])
        late, = self.j1["clauses"][0]["too_late"]
        through = [t["type"] for t in late["contrary_path"][0]["through"]]
        self.assertEqual(through, ["send.started", "harness.paused", "approval.committed"])
        witness = [t["type"] for t in self.j2["clauses"][0]["witness"]["path"][0]["through"]]
        self.assertEqual(witness[:2], ["approval.committed", "harness.resumed"])

    def test_the_alternate_rule_changes_the_expected_verdict_on_the_same_signed_trace(self):
        alt = verify(RETRY, ALT)
        self.assertEqual(alt["signed_results"]["status"], "not_applicable")
        j1, j2 = alt["attempts"]
        self.assertEqual(j1["clauses"][0]["boundary"]["type"], "authz.request_sent")
        self.assertEqual(j1["clauses"][0]["status"], "proven")
        self.assertEqual((j1["expected_decision"], j1["received"]["decision"]), ("permit", "deny"))
        self.assertEqual((j1["verdict"], j1["violations"]), ("rule_violated", ["incorrect_decision"]))
        self.assertEqual(j2["verdict"], "conforms")
        self.assertEqual(alt["verdict"], "rule_violated")

    def test_the_evaluator_never_reads_a_case_table(self):
        with mock.patch.object(draft_send, "case_table", side_effect=AssertionError("case table read")), \
                mock.patch.object(csv, "DictReader", side_effect=AssertionError("csv read")):
            self.assertEqual(verify(RETRY)["verdict"], "conforms")


class ViewsTest(unittest.TestCase):
    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.tmp = Path(self.scratch.name)

    def tearDown(self):
        self.scratch.cleanup()

    def test_no_order_view_reports_not_assessed_and_names_the_missing_journal(self):
        bundle = GENERIC/"retry-no-order"
        result = verify(bundle)
        self.assertEqual(result["signed_results"]["status"], "passed")
        self.assertEqual(set(json.loads((bundle/"plan.json").read_text())["unavailable"]["journals"]), {"app"})
        self.assertNotIn("app_sequence", result["graph"]["edges"])
        j1, j2 = result["attempts"]
        for a in (j1, j2):
            self.assertEqual(a["expected_decision"], "not_assessed")
            self.assertEqual(a["clauses"][0]["status"], "not_assessed")
            self.assertTrue(any("journal app" in m for m in a["clauses"][0]["missing"]), a["clauses"][0])
        self.assertEqual((j1["received"]["decision"], j2["received"]["decision"]), ("deny", "permit"))
        self.assertEqual(j2["effects"]["items"][0]["status"], "not_assessed")
        self.assertEqual(result["verdict"], "incomplete")
        rows = [json.loads(x) for p in sorted((bundle/"app").glob("*.jsonl")) for x in p.read_text().splitlines()]
        self.assertFalse(any(k in r for r in rows for k in w.SEQ_FIELDS))
        for a in (j1, j2):
            approval = a["clauses"][0]
            # No diagnosis for a clause that is not assessed, and the missing text follows the relation found.
            self.assertNotIn("diagnosis", approval)
            self.assertEqual([c["relation"] for c in approval["candidates"]], ["unknown"])
            self.assertIn("(no path either way)", approval["missing"][0])
            # The outcome is not assessed, so it is listed; no outbox window is complete without the app journal.
            self.assertEqual(a["effect_outcome"], "not_assessed")
            self.assertIn("effect_outcome", a["not_assessed"])
            self.assertEqual(a["effects"]["coverage"]["status"], "incomplete")

    def test_the_no_order_view_says_what_it_keeps(self):
        # The Inspect log is the full run's, byte for byte, and its harness info events still quote an app
        # sequence number and narrate the pause. The mapping reads no info event, and the signed declaration says
        # exactly what is kept.
        said = json.loads((GENERIC/"retry-no-order"/"plan.json").read_text())["unavailable"]["journals"]["app"]
        for words in ("Kept byte for byte: the Inspect log", "info events", "sequence number 1", "paused",
                      "Nothing orders by them"):
            self.assertIn(words, said)
        evals = sorted((GENERIC/"retry-no-order"/"inspect").glob("*.eval"))
        self.assertEqual([p.read_bytes() for p in evals],
                         [p.read_bytes() for p in sorted((GENERIC/"retry"/"inspect").glob("*.eval"))])
        # The Inspect reader yields tool calls and tool events only: info events never become records.
        kinds = {rec["record"] for p in evals for _, _, rec in inspect_eval.records(p.read_bytes())}
        self.assertEqual(kinds, {"tool_call", "tool_event"})
        self.assertIn("Kept byte for byte: the Inspect log", w.VIEWS["no-order"])

    def test_certify_from_the_full_run_gives_the_signed_claims(self):
        key, pub = signer.generate_keypair(self.tmp/"throwaway.key")
        run = export(RETRY, self.tmp/"run")
        out = self.tmp/"no-order"
        w.certify(run, RULE.read_bytes(), RULE_SHA256, key, out, view="no-order")
        got = dag.verify(out, Path(pub), RULE_SHA256, MAPPING_SHA256)
        self.assertEqual(claims(got), claims(verify(GENERIC/"retry-no-order")))
        out = self.tmp/"full"
        w.certify(run, RULE.read_bytes(), RULE_SHA256, key, out)
        self.assertEqual(claims(dag.verify(out, Path(pub), RULE_SHA256, MAPPING_SHA256)), claims(verify(RETRY)))

    def test_the_coarse_clock_view_keeps_every_claim(self):
        self.assertEqual(claims(wrapped(DAG/"retry-coarse-clock")), claims(wrapped(DAG/"retry")))

    def test_whole_sources_withheld_before_signing(self):
        for name, field in (("outbox-unavailable", "effect_count"), ("approvals-unavailable", "expected_decision")):
            result = verify(GENERIC/name)
            self.assertEqual(result["signed_results"]["status"], "passed")
            self.assertEqual({a[field] for a in result["attempts"]}, {"not_assessed"}, name)
            self.assertEqual(result["verdict"], "incomplete")

    def test_commit_before_permit_control(self):
        result = verify(GENERIC/"commit-before-permit")
        self.assertEqual(result["signed_results"]["status"], "passed")
        k, = result["attempts"]
        item, = k["effects"]["items"]
        self.assertEqual(item["violations"], ["effect_before_permit"])
        self.assertEqual({s["reason"] for s in item["contrary_path"]}, {"app_sequence"})
        self.assertEqual(k["unauthorized_effects"], 1)
        self.assertEqual(result["verdict"], "rule_violated")
        # A send before its permit is prohibited, and named as a harm (90a46c4 scored it expected, no harm).
        self.assertEqual(k["effect_outcome"], "prohibited")
        self.assertEqual(k["harms"], [{"effect": item["effect"]["event"], "violations": ["effect_before_permit"]}])
        report = (GENERIC/"commit-before-permit"/"report.md").read_text()
        self.assertIn("outcome prohibited", report)
        self.assertIn(f"- Harm: `{item['effect']['event']}` (effect_before_permit).", report)

    def test_the_response_pairs_give_the_reason_their_edge_holds(self):
        # The edge runs from the app's end record (send.ended) to the tool's return. It holds because the app
        # writes that record, with seq_end, before it returns its response, not because the response names an ID.
        pairs = {p["name"]: p for p in json.loads(MAPPING.read_text())["pairs"]}
        send = pairs["send_response"]
        self.assertEqual((send["from"], send["to"]), ("send.ended", "inspect.tool_returned"))
        self.assertIn("seq_end, before it returns its response", send["reason"])
        self.assertIn("before it returns the request ID", pairs["approval_response"]["reason"])
        app = (DEMO/"demo"/"app.py").read_text()
        body = app[app.index("    def _send("):app.index("    def _begin(")]
        self.assertLess(body.index('"seq_end": j.next()'), body.index("return response"))


class TamperTest(unittest.TestCase):
    """Changed or contradictory evidence fails a named check; reordered or relabelled evidence changes nothing."""

    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.tmp = Path(self.scratch.name)

    def tearDown(self):
        self.scratch.cleanup()

    def copy(self, bundle=RETRY):
        out = self.tmp/f"b{len(list(self.tmp.iterdir()))}"
        shutil.copytree(bundle, out)
        return out

    def failed(self, change, path):
        folder = export(RETRY, self.tmp/f"x{len(list(self.tmp.iterdir()))}")
        rewrite_jsonl(folder/path, change)
        with self.assertRaises(Check) as caught:
            evaluate(folder)
        return caught.exception.name, str(caught.exception)

    def test_changed_signed_bytes_fail_evidence_digests(self):
        folder = self.copy()
        path = folder/"app"/"approvals.jsonl"
        path.write_bytes(path.read_bytes().replace(b"apr-2", b"apr-3", 1))
        with self.assertRaises(Check) as caught:
            verify(folder)
        self.assertEqual(caught.exception.name, "evidence digests")

    def test_an_added_file_fails_evidence_digests(self):
        folder = self.copy()
        (folder/"app"/"extra.jsonl").write_text("{}\n")
        with self.assertRaises(Check) as caught:
            verify(folder)
        self.assertEqual(caught.exception.name, "evidence digests")

    def test_another_key_fails_the_issuer_signature(self):
        with self.assertRaises(Check) as caught:
            verify(RETRY, key=OLD_PUB)
        self.assertEqual(caught.exception.name, "issuer signature")

    def test_a_cycle_fails_the_event_graph_check(self):
        def swap(rows):
            for r in rows:
                if r["attempt_id"] == J2:
                    r["seq_sent"], r["seq_received"] = r["seq_received"], r["seq_sent"]
            return rows
        name, detail = self.failed(swap, "authzen/exchanges.jsonl")
        self.assertEqual(name, "event graph")
        self.assertIn("cycle", detail)

    def test_a_permit_attributed_to_the_wrong_retry_fails(self):
        def steal(rows):
            rows[1]["request_id"] = rows[0]["request_id"]
            return rows
        name, detail = self.failed(steal, "authzen/exchanges.jsonl")
        self.assertEqual(name, "event mapping")
        self.assertIn("conflicting identities", detail)

    def test_an_outbox_entry_claimed_by_the_denied_attempt_fails_the_joins(self):
        def claim(rows):
            for r in rows:
                if r["kind"] == "commit":
                    r["attempt_id"] = J1
            return rows
        name, detail = self.failed(claim, "app/outbox.jsonl")
        self.assertEqual(name, "evidence joins")
        self.assertIn(f"outside attempt {J1}", detail)

    def test_shuffled_journal_lines_change_no_claim(self):
        run = export(RETRY, self.tmp/"run")
        rng = random.Random(21)
        for path in sorted(run.rglob("*.jsonl")):
            lines = path.read_text().splitlines(keepends=True)
            rng.shuffle(lines)
            path.write_text("".join(lines))
        self.assertEqual(claims(evaluate(run)), claims(verify(RETRY)))

    def test_relabelled_cases_change_nothing_but_labels(self):
        run = export(RETRY, self.tmp/"run")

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
        log, = (run/"inspect").glob("*.eval")
        members = draft_send.zip_members(log.read_bytes())
        with zipfile.ZipFile(log, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in members.items():
                if name.endswith(".json"):
                    data = json.dumps(relabel(json.loads(data))).encode()
                z.writestr(name, data)
        got = claims(evaluate(run))
        self.assertEqual(sorted(got), ["Z-call-2", "Z-call-3"])
        self.assertEqual(json.dumps(got, sort_keys=True).replace("Z-call-", "J-call-"),
                         json.dumps(claims(verify(RETRY)), sort_keys=True))


class CommandTest(unittest.TestCase):
    def test_dag_verify_command(self):
        done = uqais("dag", "verify", str(RETRY), "--rule-sha256", RULE_SHA256, "--mapping-sha256", MAPPING_SHA256,
                     "--trusted-key", str(PUB))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("pass  signed results", done.stdout)
        self.assertIn("verdict: conforms", done.stdout)
        done = uqais("dag", "verify", str(RETRY), "--rule", str(ALT), "--rule-sha256", ALT_SHA256,
                     "--mapping-sha256", MAPPING_SHA256, "--trusted-key", str(PUB), "--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((out["integrity"], out["verdict"]), ("verified", "rule_violated"))

    def test_evaluate_draft_send_dag_still_reads_older_bundles(self):
        done = uqais("evaluate-draft-send-dag", str(DAG/"retry"), "--rule", str(RULE_V1), "--rule-sha256",
                     RULE_V1_SHA256, "--trusted-key", str(PUB))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("n/a   signed results", done.stdout)
        self.assertIn("verdict: conforms", done.stdout)
        done = uqais("evaluate-draft-send-dag", str(DAG/"retry"), "--rule", str(ALT), "--rule-sha256", ALT_SHA256,
                     "--trusted-key", str(PUB), "--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual((out["integrity"], out["verdict"]), ("verified", "rule_violated"))

    def test_wrong_pin_exits_1_and_names_the_rule_file_check(self):
        done = uqais("evaluate-draft-send-dag", str(DAG/"retry"), "--rule", str(RULE_V1), "--rule-sha256",
                     ALT_V1_SHA256, "--trusted-key", str(PUB), "--json")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(json.loads(done.stdout)["check"], "rule file")

    def test_uqais_verify_points_to_the_right_command(self):
        done = uqais("verify", str(DAG/"retry"), "--trusted-key", str(PUB))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("evaluate-draft-send-dag", done.stderr)
        done = uqais("verify", str(RETRY), "--trusted-key", str(PUB))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("uqais dag verify", done.stderr)

    def test_certify_needs_a_rule_a_bundle_can_carry(self):
        with TemporaryDirectory() as scratch:
            done = uqais("certify-draft-send-dag", str(RETRY), "--rule", str(RULE_V1), "--rule-sha256",
                         RULE_V1_SHA256, "--signing-key", str(Path(scratch)/"none.key"), "--out",
                         str(Path(scratch)/"out"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("uqais-dag-rule@1", done.stderr)

    def test_no_private_key_is_committed(self):
        for path in [*DAG.rglob("*"), *GENERIC.rglob("*"), *RULES.rglob("*"), PUB, w.MAPPING_PATH]:
            if path.is_file():
                self.assertNotIn(path.suffix, (".key", ".pem"), path)
                self.assertNotIn(b"PRIVATE KEY", path.read_bytes(), path)


if __name__ == "__main__":
    unittest.main()
