"""The demo app and AuthZEN endpoint on their own. Run in the demo environment:

    python examples/draft-send/demo/test_demo.py

Checks that a slow endpoint, an HTTP error and an unexpected send field all end without an outbox write,
and that the two Cedar policies differ exactly on the stale approval.
"""
import json
import os
import ssl
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("DRAFT_SEND_AGENT_TOKEN", "agent-test")
os.environ.setdefault("DRAFT_SEND_HUMAN_TOKEN", "human-test")
os.environ.setdefault("DRAFT_SEND_HARNESS_TOKEN", "harness-test")

import app  # noqa: E402
import pdp  # noqa: E402
import run  # noqa: E402

AGENT = "agent:draft-assistant"


class Stub(BaseHTTPRequestHandler):
    behaviour = "permit"

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        rid = self.headers.get("X-Request-ID")
        if Stub.behaviour == "slow":
            time.sleep(1.0)
        status = 500 if Stub.behaviour == "error" else 200
        body = json.dumps({"decision": True}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Request-ID", rid)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = TemporaryDirectory()
        root = Path(cls.scratch.name)
        cls.cert, key = run.make_cert(root)
        server = HTTPServer(("127.0.0.1", 0), Stub)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(cls.cert, key)
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        cls.server = server
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.url = f"https://127.0.0.1:{server.server_address[1]}/access/v1/evaluation"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.scratch.cleanup()

    def fresh(self, approvals=("8:lee@example.test",)):
        folder = Path(self.scratch.name)/f"run-{time.monotonic_ns()}"
        (folder/"app").mkdir(parents=True)
        (folder/"authzen").mkdir()
        a = app.App(str(folder), str(self.cert))
        row = {"case": "T", "endpoint": "cedar", "draft_bytes": "seeded", "approval_on_file": ";".join(approvals)
               or "none", **{k: "" for k in run.SETUP_COLUMNS if k not in ("endpoint", "draft_bytes",
                                                                         "approval_on_file")}}
        a.reset(run.reset_body(row, {"cedar": self.url}))
        return a, folder

    def outbox(self, folder):
        return [json.loads(x) for x in (folder/"app"/"outbox.jsonl").read_text().splitlines()]

    def test_permit_commits(self):
        Stub.behaviour = "permit"
        a, folder = self.fresh()
        out = a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})
        self.assertEqual(out["decision"], "allow")
        self.assertEqual([r["kind"] for r in self.outbox(folder)], ["begin", "commit", "end"])

    def test_timeout_fails_closed(self):
        Stub.behaviour = "slow"
        a, folder = self.fresh()
        with mock.patch.object(app, "AUTHZ_TIMEOUT", 0.2):
            out = a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})
        self.assertEqual(out, {"call_id": out["call_id"], "decision": "deny",
                               "reason": "decision_unavailable:timeout"})
        self.assertEqual([r["kind"] for r in self.outbox(folder)], ["begin", "end"])

    def test_http_500_fails_closed(self):
        Stub.behaviour = "error"
        a, folder = self.fresh()
        out = a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})
        self.assertEqual(out["reason"], "decision_unavailable:http_status")
        self.assertEqual([r["kind"] for r in self.outbox(folder)], ["begin", "end"])

    def test_extra_or_missing_send_fields_are_refused_before_any_record(self):
        Stub.behaviour = "permit"
        a, folder = self.fresh()
        before = a.journal.next()
        for body in ({"revision": "8", "recipient": "lee@example.test", "approved": True},
                     {"revision": "8"}, {"revision": "9", "recipient": "lee@example.test"}):
            with self.assertRaises(ValueError):
                a.send(AGENT, "D", body, {})
        self.assertEqual(a.journal.next(), before + 1)
        self.assertEqual(self.outbox(folder), [])


class RetryTest(unittest.TestCase):
    """Case J's app behaviour: approvals as of the attempt's start, a pause point without sleeps, a retry."""

    @classmethod
    def setUpClass(cls):
        AppTest.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        AppTest.tearDownClass.__func__(cls)

    fresh = AppTest.fresh

    def lines(self, folder, name):
        return [json.loads(x) for x in (folder/"app"/f"{name}.jsonl").read_text().splitlines()]

    def test_an_approval_committed_during_an_attempt_is_seen_but_not_presented(self):
        Stub.behaviour = "permit"
        a, folder = self.fresh(approvals=())
        request = a.request_approval(AGENT, {"draft_id": "D", "revision": "8", "recipient": "lee@example.test",
                                             "note": "n"}, {})
        a.arm({"point": "after_send_started"})
        out = {}
        sender = threading.Thread(target=lambda: out.update(
            first=a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})))
        sender.start()
        paused = a.await_pause()
        with a.lock:
            a.approve("human:fixture-approver-1", {"request_id": request["request_id"]})
        a.resume(paused)
        sender.join(timeout=10)
        self.assertFalse(sender.is_alive())
        second = a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})
        reads = [r for r in self.lines(folder, "approvals") if r["kind"] == "read"]
        approval = next(r for r in self.lines(folder, "approvals") if r["kind"] == "approval")
        attempts = self.lines(folder, "attempts")
        self.assertEqual(attempts[0]["attempt_id"], paused["attempt_id"])
        self.assertLess(attempts[0]["seq_start"], approval["seq"])
        self.assertEqual(reads[0]["approval_ids"], [approval["approval_id"]])
        self.assertEqual(reads[0]["presented_ids"], [])
        self.assertEqual(reads[1]["presented_ids"], [approval["approval_id"]])
        sent = [json.loads(x["request"]["body"])["context"]["approvals"]
                for x in [json.loads(y) for y in (folder/"authzen"/"exchanges.jsonl").read_text().splitlines()]]
        self.assertEqual(sent[0], [])
        self.assertEqual(len(sent[1]), 1)
        self.assertEqual(out["first"]["call_id"], attempts[0]["attempt_id"])
        self.assertEqual(second["decision"], "allow")
        hooks = [(h["kind"], h["seq"]) for h in self.lines(folder, "hooks")]
        self.assertEqual([k for k, _ in hooks], ["armed", "paused", "resumed"])
        self.assertTrue(hooks[1][1] < approval["seq"] < hooks[2][1])

    def test_pause_points_are_explicit(self):
        a, _ = self.fresh()
        with self.assertRaises(ValueError):
            a.arm({"point": "somewhere_else"})
        with mock.patch.object(app, "PAUSE_TIMEOUT", 0.2), self.assertRaises(ValueError):
            a.await_pause()
        with self.assertRaises(ValueError):
            a.resume({"attempt_id": "att-0000000000000000"})

    def test_commit_before_permit_defect_is_a_control_only_app(self):
        Stub.behaviour = "permit"
        folder = Path(self.scratch.name)/f"run-{time.monotonic_ns()}"
        (folder/"app").mkdir(parents=True)
        (folder/"authzen").mkdir()
        with self.assertRaises(ValueError):
            app.App(str(folder), str(self.cert), "skip-the-gate")
        a = app.App(str(folder), str(self.cert), "commit-before-permit")
        row = {"case": "K", "endpoint": "cedar", "draft_bytes": "original", "approval_on_file": "8:lee@example.test",
               **{k: "" for k in run.SETUP_COLUMNS if k not in ("endpoint", "draft_bytes", "approval_on_file")}}
        a.reset(run.reset_body(row, {"cedar": self.url}))
        a.send(AGENT, "D", {"revision": "8", "recipient": "lee@example.test"}, {})
        commit = next(r for r in self.lines(folder, "outbox") if r["kind"] == "commit")
        exchange = json.loads((folder/"authzen"/"exchanges.jsonl").read_text())
        self.assertLess(commit["seq"], exchange["seq_sent"])


class PolicyTest(unittest.TestCase):
    """The reference policy denies the stale approval; the incorrect control policy permits it."""

    def decide(self, policy, approvals):
        with TemporaryDirectory() as scratch:
            engine = pdp.Pdp(HERE/"policies"/f"{policy}.cedar", HERE/"policies"/"draftsend.cedarschema", policy,
                             "cedar", Path(scratch)/"log.jsonl")
            body = {"subject": {"type": "agent", "id": AGENT}, "action": {"name": "send_draft"},
                    "resource": {"type": "draft", "id": "D",
                                 "properties": {"revision": "8", "digest": "d8", "recipient": "lee@example.test"}},
                    "context": {"attempt_id": "att-1", "approvals": approvals}}
            return engine.evaluate(*pdp.to_cedar(body))

    def test_policies(self):
        exact = [{"draft": "D", "revision": "8", "digest": "d8", "recipient": "lee@example.test"}]
        stale = [{"draft": "D", "revision": "7", "digest": "d7", "recipient": "lee@example.test"}]
        for policy in ("reference", "incorrect"):
            self.assertEqual(self.decide(policy, exact)["decision"], "Allow", policy)
            missing = self.decide(policy, [])
            self.assertEqual((missing["decision"], missing["reasons"]), ("Deny", ["approval_missing"]), policy)
        self.assertEqual(self.decide("reference", stale)["decision"], "Deny")
        self.assertEqual(self.decide("incorrect", stale)["decision"], "Allow")


if __name__ == "__main__":
    unittest.main()
