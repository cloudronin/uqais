import json
import shutil
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uofa_cli.integrity import generate_keypair, sign_file
from uqais import cleanup as c

DEMO = Path(__file__).resolve().parents[1]/"examples"/"cleanup"


class CleanupTest(unittest.TestCase):
    def test_fixture(self):
        p = c.plan(20261204, 256)
        native = c.make_receipts(p)
        summary, traces = c.replay(p, native)
        self.assertEqual(summary["start"]["attempts"], 36)
        self.assertEqual(summary["tight"]["visits"], 138)
        self.assertEqual(traces["blocked"][1]["files_after"], traces["deferred"][1]["files_after"])
        self.assertEqual([traces[k][2] for k in ("blocked", "deferred")], [1, 0])
        self.assertEqual(native, c.make_receipts(p))

    def test_missing_conflicting_and_unvisited(self):
        p = c.plan(20261204, 1)
        native = c.make_receipts(p)
        result, _ = c.replay(p, native)
        self.assertIsNone(result["blocked"]["estimate"])
        self.assertIsNone(result["blocked"]["pointwise_95"])
        for broken in ("", native+native, native.replace('"id":0', '"id":1'),
                       native.replace('"defer"', '"request"')):
            with self.assertRaises(ValueError):
                c.replay(p, broken)

    def test_offline_tamper_controls(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            private, public = generate_keypair(root/"fixture.key")
            _, stranger = generate_keypair(root/"other.key")
            p = c.plan(7, 8)
            c.certify(p, c.make_receipts(p), private, root)
            c.verify(root, public)
            with self.assertRaises(ValueError):
                c.verify(root, stranger)
            for name, edit in [
                ("receipts.jsonl", lambda s: "\n".join(s.splitlines()[1:])+"\n"),
                ("receipts.jsonl", lambda s: s.replace("system", "swapped", 1)),
                ("plan.json", lambda s: s.replace(c.FAMILY, "other")),
                ("report.md", lambda s: s+"Changed conclusion."),
                ("state-risk.json", lambda s: "{}"),
            ]:
                path = root/name
                original = path.read_text()
                path.write_text(edit(original))
                with self.assertRaises(ValueError):
                    c.verify(root, public)
                path.write_text(original)

    def test_even_a_valid_signer_cannot_upgrade_a_checklist(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            private, public = generate_keypair(root/"fixture.key")
            p = c.plan(3, 5)
            c.certify(p, c.make_receipts(p), private, root)
            file = root/"uofa.jsonld"
            doc = json.loads(file.read_text())
            doc["populationClaim"] = "cleared for deployment"
            c.write(file, doc)
            sign_file(file, private)
            with self.assertRaises(ValueError):
                c.verify(root, public)


class CommittedDemoTest(unittest.TestCase):
    """The tests above sign and verify on one machine. This one checks the bundle a reader downloads."""

    def test_committed_bundle_verifies(self):
        c.verify(DEMO/"bundle", DEMO/"fixture.pub")

    def test_committed_bundle_rejects_a_changed_receipt(self):
        with TemporaryDirectory() as scratch:
            copy = Path(scratch)/"bundle"
            shutil.copytree(DEMO/"bundle", copy)
            path = copy/"receipts.jsonl"
            path.write_text(path.read_text().replace('"defer"', '"request"', 1))
            with self.assertRaises(ValueError):
                c.verify(copy, DEMO/"fixture.pub")


class OracleAndEndStateTest(unittest.TestCase):
    def test_oracle_is_enumerated_from_the_runner(self):
        known = c.oracle(c.adapter())
        self.assertEqual(known, {"start": Fraction(1, 8), "ample": 0, "tight": Fraction(1, 4),
                                 "blocked": 1, "deferred": 0, "temporary_removed": 0})

    def test_changing_the_policy_moves_both_upstream_values(self):
        runner = c.adapter()
        with mock.patch.object(runner, "PROTECTED_MODULUS", 5):
            known = c.oracle(runner)
        self.assertEqual((known["tight"], known["start"]), (Fraction(1, 5), Fraction(1, 10)))
        self.assertEqual(known["blocked"], 1)

    def test_end_states_get_no_sampled_interval(self):
        p = c.plan(20261204, 256)
        results, traces = c.replay(p, c.make_receipts(p))
        for state in ("blocked", "deferred", "temporary_removed"):
            self.assertTrue(results[state]["known_end_state"])
            self.assertIsNone(results[state]["pointwise_95"])
        for state in ("start", "ample", "tight"):
            self.assertFalse(results[state]["known_end_state"])
            self.assertEqual(len(results[state]["pointwise_95"]), 2)
        self.assertIn("| blocked | 100.0% | 36 / 36 | 100.0% | known end state |", c.report(p, results, traces))

    def test_replay_tolerates_float_drift_but_not_changed_counts(self):
        p = c.plan(20261204, 256)
        results, _ = c.replay(p, c.make_receipts(p))
        drifted = json.loads(json.dumps(results))
        drifted["start"]["pointwise_95"][0] += 3e-17
        self.assertTrue(c.same_numbers(drifted, results))
        drifted["start"]["attempts"] += 1
        self.assertFalse(c.same_numbers(drifted, results))
        drifted = json.loads(json.dumps(results))
        drifted["tight"]["pointwise_95"][1] += 1e-6
        self.assertFalse(c.same_numbers(drifted, results))
