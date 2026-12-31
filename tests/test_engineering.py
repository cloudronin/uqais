"""Offline checks for the packaged engineering examples and CLI surface."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from uqais import cli, contract


class EngineeringInterface(unittest.TestCase):
    def test_families(self):
        self.assertEqual(set(contract.REGISTRY), {"physmap-naca-entrance@1", "physmap-naca-gp@1"})
        self.assertEqual({r["contract"] for r in contract.REGISTRY.values()}, set(contract.RUNNER_API))
        output = io.StringIO()
        with patch.object(sys, "argv", ["uqais", "families"]), contextlib.redirect_stdout(output):
            cli.main()
        self.assertEqual([line.split()[0] for line in output.getvalue().splitlines()], list(contract.REGISTRY))

    def test_example_file_digests(self):
        # Detect accidental edits independently of the full signed verification tests.
        root = Path(__file__).resolve().parents[1] / "examples"
        for folder, key, runs in [
            ("surrogate", "fixture.pub", ("fully-developed", "entrance-included")),
            ("model-error", "demo-issuer.pub", ("fully-developed", "entrance")),
        ]:
            self.assertTrue((root / folder / key).is_file())
            for run in runs:
                path = root / folder / run
                doc = json.loads((path / "uofa.jsonld").read_text())
                files = doc["https://github.com/cloudronin/uqais#evidence"]
                self.assertTrue({"plan.json", "receipts.jsonl", "report.md"} <= files.keys())
                for name, digest in files.items():
                    self.assertEqual(hashlib.sha256((path / name).read_bytes()).hexdigest(), digest, name)
