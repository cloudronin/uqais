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


class SendsTwo:
    """A stand-in method: sends the two cases with the largest x to the solver."""
    name = "sends-two"

    def fit(self, build, bound):
        return {}

    def decide(self, kept_back):
        top = {c["case_id"] for c in sorted(kept_back, key=lambda c: -c["x"])[:2]}
        return [{"case_id": c["case_id"], "route": "r", "to_solver": c["case_id"] in top, "bound": None}
                for c in kept_back]


class RandomRunsReference(unittest.TestCase):
    bound = [{"case_id": f"b{i}", "part": "bound", "qoi_predicted": 1.0, "qoi_reference": 1.0 + i / 100}
             for i in range(30)]
    kept = [{"case_id": f"k{i}", "x": i} for i in range(8)]

    def decide(self, seed=None):
        ref = methods.RandomRuns(SendsTwo(), "drivaerml", seed=seed)
        ref.fit([], self.bound)
        return ref, ref.decide(self.kept)

    def test_same_count_as_the_method(self):
        ref, decisions = self.decide()
        self.assertEqual(ref.matched, 2)
        self.assertEqual(sum(d["to_solver"] for d in decisions), 2)
        bound = methods.OneEntryTable().fit([], self.bound)["all"]["bound"]
        for d in decisions:
            self.assertEqual(d["bound"], None if d["to_solver"] else bound)

    def test_seed_is_fixed_and_derived(self):
        a, first = self.decide()
        b, again = self.decide()
        self.assertEqual(first, again)
        self.assertEqual(a.seed, methods.RandomRuns.derive_seed("drivaerml", "sends-two"))
        self.assertNotEqual(a.seed, methods.RandomRuns.derive_seed("pipe", "sends-two"))
        picks = {tuple(sorted(d["case_id"] for d in self.decide(seed)[1] if d["to_solver"])) for seed in range(20)}
        self.assertGreater(len(picks), 1)

    def test_seed_is_logged(self):
        with TemporaryDirectory() as tmp:
            cases.write("drivaerml", tmp)
            preds = Path(tmp)/"predictions.jsonl"
            ref = methods.RandomRuns(methods.OneEntryTable(), "drivaerml")
            info = methods.run(ref, "drivaerml", Path(tmp)/"cases.csv", preds)
            logged = json.loads(Path(str(preds) + ".run.json").read_text())
        self.assertEqual(logged["seed"], ref.seed)
        self.assertEqual((logged["matched"], logged["to_solver"]), (0, 0))
        self.assertEqual(info["predictions_sha256"], logged["predictions_sha256"])


if __name__ == "__main__":
    unittest.main()
