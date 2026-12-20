"""The method interface on the shared split: fit on build and bound, decide kept-back from inputs alone.

These tests stop at the predictions file. They never score real kept-back cases: scoring belongs to the
scoring session. tests/test_splits.py checks the scorer on made-up answers.
"""
import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import cases, methods, splits


class OneEntry(unittest.TestCase):
    def decide(self, source):
        with TemporaryDirectory() as tmp:
            cases.write(source, tmp)
            preds = Path(tmp)/"predictions.jsonl"
            info = methods.run(methods.OneEntryTable(), source, Path(tmp)/"cases.csv", preds)
            decisions = [json.loads(line) for line in preds.read_text().splitlines()]
        kept = splits.load_doc(source)["parts"]["kept_back"]
        self.assertEqual(sorted(d["case_id"] for d in decisions), sorted(kept))
        for d in decisions:
            self.assertEqual(set(d), set(splits.DECISION_FIELDS) | {"case_id"})
        return info, decisions

    @unittest.skipUnless(importlib.util.find_spec("physmap"), "physmap is not installed")
    def test_pipe_is_unbounded(self):
        info, decisions = self.decide("pipe")
        self.assertEqual((info["learned"]["all"]["n"], info["learned"]["all"]["status"]), (20, "unbounded"))
        self.assertTrue(all(d["to_solver"] and d["bound"] is None for d in decisions))

    def test_drivaerml_is_bounded(self):
        info, decisions = self.decide("drivaerml")
        learned = info["learned"]["all"]
        self.assertEqual((learned["n"], learned["rank"], learned["status"]), (60, 59, "bounded"))
        self.assertTrue(all(not d["to_solver"] and d["bound"] == learned["bound"] for d in decisions))

    def test_decide_before_fit_fails(self):
        with self.assertRaises(RuntimeError):
            methods.OneEntryTable().decide([{"case_id": "a"}])


if __name__ == "__main__":
    unittest.main()
