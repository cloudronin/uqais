import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli.integrity import generate_keypair, sign_file
from uqais import cleanup as c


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
