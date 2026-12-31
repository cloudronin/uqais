"""The six replaceable steps. Fabricated cases only."""
import random
import tempfile
import unittest
from pathlib import Path

from uqais.replay.pack import load
from uqais.replay.plugins import HERE
from uqais.replay.sweep import cell, prepare
from uqais.workflow import CannotRun, FilePart, Recipe, Waiting, load_recipe, names, play

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "examples/replay/packs"
FACTS = dict(limit=.010, x=["x_width", "x_length"], h=[], training_runs=0)


def cases(pack="toy", model="linear", seed=0, share=50):
    rows, truth, *_ = load(PACKS, pack, model, "all")
    return (*prepare(rows, seed, share * len(rows) // 100), truth)


def run(recipe, rows, solve, seed=0, limit=.010):
    return play(recipe, rows, solve, limit=limit, seed=seed, budget=sum(r["split"] != "test" for r in rows), x=FACTS["x"])


class Steps(unittest.TestCase):
    def test_frozen_copies(self):
        for name in ("tacr-bakeoff/compare.py", "tacr-bakeoff/ag.py", "tacr-bakeoff/tacr.py", "tacr-bakeoff-2/methods/fix3.py"):
            self.assertEqual((HERE / "studies" / name).read_bytes(), (ROOT / "studies" / name).read_bytes())

    def test_same_as_the_frozen_rule(self):
        saved = 0
        for pack in ("toy", "toy_shift"):
            for model in ("linear", "curved"):
                for share in (25, 50, 75):
                    rows, seeds, truth = cases(pack, model, share, share)
                    a = cell(rows, truth, share, seeds, "v012", share, HERE, FACTS)
                    b = cell(rows, truth, share, seeds, "v012", share, HERE, FACTS, plugin=Recipe())
                    self.assertEqual((a["decisions"], a["metrics"]), (b["decisions"], b["metrics"]))
                    saved += a["metrics"]["raw_saved"]
        self.assertGreater(saved, 0)

    def test_no_unpaid_answer_and_any_order(self):
        rows, _, truth = cases(share=75)
        paid = {}
        done = run(Recipe(), rows, lambda ids, role: {k: paid.setdefault(k, truth[k]) for k in ids})
        wrong = {k: paid.get(k, 1e9) for k in truth}
        self.assertEqual(run(Recipe(), rows, lambda ids, role: {k: wrong[k] for k in ids}), done)
        have = {}

        def live(ids, role):
            missing = [k for k in ids if k not in have]
            if missing:
                raise Waiting(missing, role)
            return {k: have[k] for k in ids}
        for _ in range(500):
            try:
                self.assertEqual(run(Recipe(), rows, live), done)
                break
            except Waiting as w:
                for k in random.Random(1).sample(w.ids, max(1, len(w.ids) // 2)):
                    have[k] = truth[k]
        self.assertEqual(set(have), set(paid))

    def test_a_failed_proof_run_counts_as_wrong(self):
        rows, _, truth = cases(share=75)
        done = run(Recipe(), rows, lambda ids, role: {k: truth[k] for k in ids})
        self.assertTrue(any(d["decision"] == "keep" for d in done["decisions"]))
        lost = run(Recipe(), rows, lambda ids, role: {k: truth[k] if role == "learn" else None for k in ids})
        self.assertFalse(any(d["decision"] == "keep" for d in lost["decisions"]))
        self.assertTrue(all(d["text"] for d in [*done["decisions"], *lost["decisions"]]))

    def test_parts_by_name_class_and_file(self):
        rows, _, truth = cases(share=75)
        solve = lambda ids, role: {k: truth[k] for k in ids}
        base = run(Recipe(), rows, solve)
        text = ("import numpy as np\n"
                "def score(learn, cases, job):\n"
                "    return dict(learn=[c['x'][0] for c in learn], cases=[c['x'][0] for c in cases])\n")

        class ByWidth:
            def score(self, learn, cases, job):
                return dict(learn=[c["x"][0] for c in learn], cases=[c["x"][0] for c in cases])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "mine.py").write_text(text)
            part = FilePart(Path(d) / "mine.py")
            a, b = run(Recipe("a", dict(score=ByWidth)), rows, solve), run(Recipe("b", dict(score=part)), rows, solve)
            self.assertEqual(a, b)
            self.assertNotEqual(a["regions"], base["regions"])
            again = load_recipe(Recipe("b", dict(score=part)).save(Path(d) / "saved"))
            self.assertEqual(again.fingerprint(), Recipe("b", dict(score=part)).fingerprint())
            for body, message in (("open('x')", "NameError"), ("__import__('os').listdir('/')", "ImportError"),
                                  ("__import__('io').open('/etc/hosts').read()", "PermissionError")):
                (Path(d) / "bad.py").write_text(f"def score(learn, cases, job):\n    {body}\n")
                with self.assertRaisesRegex(ValueError, message):
                    run(Recipe("bad", dict(score=FilePart(Path(d) / "bad.py"))), rows, solve)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                FilePart(Path(d) / "mine.py", "0" * 64)
        for name in ("flat-score", "guardrails-score"):
            self.assertEqual(len(run(Recipe("n", dict(score=name)), rows, solve)["decisions"]), 60)
        self.assertIn("tacr-score", [p["name"] for p in names()["parts"]])

    def test_a_step_cannot_break_the_rules(self):
        rows, _, truth = cases(share=50)

        class Greedy:
            def learn_checks(self, cases, budget, job):
                return [c["case_id"] for c in cases if c["role"] == "request"][:3]

            def proof_checks(self, plan, state, budget, job):
                return "all"
        with self.assertRaisesRegex(ValueError, "dealt for learning"):
            run(Recipe("g", dict(checks=Greedy)), rows, lambda ids, role: {k: truth[k] for k in ids})
        short = [r for r in rows if r["split"] != "build"]
        with self.assertRaises(CannotRun):
            run(Recipe(), short, lambda ids, role: {k: truth[k] for k in ids})
        kept = run(Recipe("w", dict(act="warn-act")), rows, lambda ids, role: {k: truth[k] for k in ids})
        self.assertGreater(kept["outside_proof"], 0)


class DefaultSolver(unittest.TestCase):
    def test_published_case(self):
        from uqais import stepflow
        self.assertAlmostEqual(stepflow.check()["step_heights"], 4.91, delta=.05)      # Ansys Fluent, case VMFL064
        with self.assertRaises(ValueError):
            stepflow.solve(5, 5, 5)


if __name__ == "__main__":
    unittest.main()
