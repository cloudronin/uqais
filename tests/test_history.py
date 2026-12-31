"""Fabricated inputs only."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from uqais.replay.history import cell, historical, PARAMS, PINS, SEPARATOR


class Historical(unittest.TestCase):
    def test_fabricated_edges(self):
        bounds = {p: [i, i+2] for i, p in enumerate(PARAMS)}
        ranges = dict(parameters=bounds, isolation_training=[.001, .006])
        for delta in (-1, 0, 1, 2, 3):
            for iso in (0., .001, .006, .008294, SEPARATOR, .01):
                row = {k: i+delta for i, k in enumerate(PARAMS)}
                row["isolation"] = iso
                expected = tuple(int(np.searchsorted(sorted(set(bounds.get(k, [SEPARATOR]))),
                                                     row[k], side="right"))
                                 for k in [*PARAMS, "isolation"])
                self.assertEqual(cell(row, ranges), expected)

    def test_unpinned_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in PINS:
                p = Path(d)/name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"made up")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                historical(d)

    def test_reported_threshold(self):
        from uqais.replay.report import run
        import json
        import shutil
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = Path(__file__).resolve().parents[1]/"examples/replay"
            shutil.copytree(src/"packs/toy", root/"packs/toy")
            config = root/"fast.toml"
            config.write_text((src/"reference.toml").read_text().replace('method = "all"', 'method = "fast"'))
            grid = run(config, root/"result")
            self.assertTrue(all(r["limit"] == .010 for r in grid))
            for line in (root/"result/audit.jsonl").read_text().splitlines():
                m = json.loads(line)["metrics"]
                self.assertEqual(set(m["descriptive_exceedances"]), {"half_limit", "double_limit"})
                self.assertLessEqual(m["descriptive_exceedances"]["double_limit"], m["wrong"])
                self.assertLessEqual(m["wrong"], m["descriptive_exceedances"]["half_limit"])
