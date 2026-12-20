"""The search harness and the freeze record (R9).

Made-up answers, plus pipe variants built in a temporary folder (their kept-back cases are never the
parent's). Freeze tests write into temporary copies of studies/splits and studies/racecar, never the real
ones, and never draw a race car check shape.
"""
import contextlib
import importlib.util
import io
import json
import random
import shutil
import subprocess
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import baselines, freeze, methods, search, splits, variants


def made_up(n, part, seed, prefix):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        u = (i + rng.random()) / n
        x = 0.8 * u if u < 0.5 else 0.2 + 0.8 * u
        e = 0.01 * (0.5 + rng.random()) if x <= 0.5 else 0.1 * (1 + rng.random())
        out.append({"case_id": f"{prefix}{i}", "part": part, "x": x, "qoi_predicted": 1.0, "qoi_reference": 1.0 + e})
    return out


def surrogate(name, parent, seed):
    kept = made_up(60, "kept_back", seed + 2, "k")
    return search.Surrogate(name, parent, made_up(60, "build", seed, "u"), made_up(60, "bound", seed + 1, "b"),
                            [{k: v for k, v in c.items() if not splits.is_answer(k)} for c in kept], kept)


def touched():
    return (splits.splits_dir() / "touched.jsonl").read_text()


class DevOnly(unittest.TestCase):
    def test_test_and_holdout_sources_are_refused(self):
        before = touched()
        for source in ("coldplate", "superwing", "carbench", "racecar"):
            with self.assertRaises(search.NotDev):
                search.DevPool(parents=[source], include_parents=True)
        with self.assertRaises(splits.SplitError):
            search.DevPool(parents=["pipe"])
        self.assertEqual(touched(), before)

    def test_a_variant_of_a_test_source_is_refused(self):
        with TemporaryDirectory() as tmp:
            (Path(tmp) / "split.json").write_text(json.dumps({"source": "coldplate", "variant": "coldplate-0"}))
            with self.assertRaises(search.NotDev):
                search.DevPool(variant_dirs=[tmp])

    def test_kept_back_inputs_only(self):
        with self.assertRaises(splits.SplitError):
            search.Surrogate("s", "pipe", [], [], [{"case_id": "k", "qoi_reference": 1.0}], [])


class Fitness(unittest.TestCase):
    T = {"made-up": {"red": 0.02, "yellow": 0.05}}

    def test_a_route_that_misses_does_not_count(self):
        truth = {"a": {"qoi_predicted": 0, "qoi_reference": 0.5}, "b": {"qoi_predicted": 0, "qoi_reference": 0.01}}
        d = [{"case_id": "a", "route": "r", "to_solver": False, "bound": 0.02},
             {"case_id": "b", "route": "r", "to_solver": False, "bound": 0.02}]
        self.assertEqual(search.coverage_share(d, truth, 0.05), 0.0)
        d[0]["route"] = "s"
        self.assertEqual(search.coverage_share(d, truth, 0.05), 0.5)
        self.assertEqual(search.coverage_share(d, truth, 0.01), 0.0)

    def test_tree_beats_one_entry_on_made_up_data(self):
        pool = search.DevPool.of([surrogate("a", "made-up", 1), surrogate("b", "made-up", 11)])
        tree = search.evaluate(lambda s: baselines.TreeLearner(max_depth=1), pool, self.T)
        flat = search.evaluate(lambda s: methods.OneEntryTable(), pool, self.T)
        self.assertGreater(tree["fitness"], flat["fitness"])
        self.assertAlmostEqual(tree["fitness"], 0.5, delta=0.1)
        self.assertEqual(len(tree["surrogates"]), 2)

    def test_decisions_are_hashed_before_answers(self):
        order = []

        class Watch(search.Surrogate):
            def answers(self):
                order.append("answers")
                return super().answers()

        class Method(methods.OneEntryTable):
            def decide(self, kept_back):
                order.append("decide")
                return super().decide(kept_back)

        s = surrogate("a", "made-up", 1)
        w = Watch(s.name, s.parent, s.build, s.bound, s.kept_back, s._answers)
        search.evaluate(lambda _: Method(), search.DevPool.of([w]), self.T)
        self.assertEqual(order, ["decide", "answers"])

    def test_variants_count_as_repeats_of_their_parent(self):
        pool = search.DevPool.of([surrogate("a1", "a", 1), surrogate("a2", "a", 2), surrogate("b1", "b", 3)])
        T = {"a": self.T["made-up"], "b": self.T["made-up"]}
        res = search.evaluate(lambda s: baselines.TreeLearner(max_depth=1), pool, T)
        self.assertAlmostEqual(res["fitness"], (res["by_parent"]["a"] + res["by_parent"]["b"]) / 2)


class Run(unittest.TestCase):
    T = {"made-up": {"red": 0.02, "yellow": 0.05}}
    pool = search.DevPool.of([surrogate("a", "made-up", 1)])

    def go(self, budget, seed=5, root=None):
        with TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            summary = search.run(search.random_proposer(search.baseline_space(), per_generation=4), self.pool,
                                 self.T, budget, seed, log, root=root)
            lines = [json.loads(line) for line in log.read_text().splitlines()]
        return summary, lines

    def test_budget_and_log(self):
        summary, lines = self.go(10)
        self.assertEqual(summary["evaluated"], 10)
        self.assertEqual(summary["generations"], 3)
        self.assertEqual([r["kind"] for r in lines], ["start"] + ["candidate"] * 10 + ["end"])
        self.assertEqual(lines[0]["budget"], 10)
        self.assertIn("reference", lines[0])

    def test_seeded(self):
        a, la = self.go(8, seed=3)
        b, lb = self.go(8, seed=3)
        self.assertEqual([r.get("id") for r in la], [r.get("id") for r in lb])
        self.assertEqual(a["best"], b["best"])

    def test_stop_line(self):
        summary, _ = self.go(12)
        if summary["beats_reference"]:
            self.assertIsNone(summary["stop_line"])
        else:
            self.assertIn("not possible", summary["stop_line"])
        self.assertEqual(summary["beats_reference"], summary["best"]["fitness"] > summary["reference_fitness"])

    def test_budget_must_be_positive(self):
        with self.assertRaises(ValueError):
            self.go(0)


@unittest.skipUnless(importlib.util.find_spec("physmap"), "physmap is not installed")
class OnPipeVariants(unittest.TestCase):
    def test_pool_of_variants(self):
        with TemporaryDirectory() as tmp:
            dirs = []
            for r in variants.recipes("pipe")[:3]:
                d = Path(tmp) / variants.variant_id(r)
                variants.make(r, d)
                dirs.append(d)
            pool = search.DevPool(variant_dirs=dirs)
            res = search.evaluate(lambda s: baselines.TreeLearner(rule="conformal"), pool, {"pipe": {"t": 1.0}})
        self.assertEqual(len(res["surrogates"]), 3)
        self.assertEqual(set(res["by_parent"]), {"pipe"})


def frozen_root(tmp):
    """A temporary copy of the split files, laid out as in the repository."""
    root = Path(tmp) / "studies"
    shutil.copytree(splits.ROOT / "studies" / "splits", root / "splits")
    (root / "racecar").mkdir()
    for f in (splits.ROOT / "studies" / "racecar").glob("racecar*.json"):
        shutil.copy(f, root / "racecar" / f.name)
    return root / "splits"


def record():
    return {"procedure": {"path": "src/uqais/baselines.py", "note": "a stand-in for the frozen procedure"},
            "bound_rule": {"rule": "tolerance", "coverage": 0.9, "confidence": 0.95,
                           "assumptions": "a route's check cases are exchangeable with its calibration cases"},
            "comparators": [{"name": m, "path": "src/uqais/baselines.py"} for m in methods.METHODS],
            "budgets": {"evaluations": 500}, "seeds": {"search": 1}, "sampling": {"zones": "made up"},
            "analysis": {"alpha": 0.05, "coverage": 0.9, "savings": 0.10}, "R": 1, "primary_routes": ["inside"],
            "T": {"value": 0.1, "unit": "m^2"},
            "signed_use": {"quantity": "downforce area", "unit": "m^2", "use": "screen a configuration",
                           "signed_by": "test", "signed_on": "2027-01-10"}}


HEAD = subprocess.run(["git", "-C", str(splits.ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ON_TIME = date(2027, 1, 30)


class Freeze(unittest.TestCase):
    def setUp(self):
        quiet = contextlib.redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_refused_before_jan_30(self):
        with TemporaryDirectory() as tmp:
            root = frozen_root(tmp)
            with self.assertRaises(splits.SplitError):
                freeze.write(record(), HEAD, root, today=date(2026, 12, 20))
            self.assertFalse((root / "freeze.json").exists())
            with self.assertRaises(splits.HoldoutLocked):
                splits.require_freeze(root)

    def test_written_once_and_unlocks_the_generator_gate(self):
        with TemporaryDirectory() as tmp:
            root = frozen_root(tmp)
            search.require_open(root)
            doc = freeze.write(record(), HEAD, root, today=ON_TIME)
            self.assertEqual(splits.require_freeze(root)["freeze_commit"], HEAD)
            with self.assertRaises(splits.SplitError):
                freeze.write(record(), HEAD, root, today=ON_TIME)
            with self.assertRaises(splits.SplitError):
                search.require_open(root)
            self.assertEqual(splits.check(root, out=io.StringIO()), [])
        data = subprocess.run(["git", "-C", str(splits.ROOT), "show", f"{HEAD}:src/uqais/baselines.py"],
                              capture_output=True, check=True).stdout
        import hashlib
        self.assertEqual(doc["procedure"]["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(doc["split"]["manifest_sha256"], splits.SPLITS_V1_SHA256)
        self.assertEqual([r["route"] for r in doc["result_table"]["routes"]], ["inside"])
        self.assertEqual(len(doc["result_table"]["comparators"]), len(methods.METHODS))
        self.assertTrue(all(v is None for row in doc["result_table"]["routes"] for k, v in row.items() if k != "route"))

    def test_bad_commit_and_bad_records_are_refused(self):
        with TemporaryDirectory() as tmp:
            root = frozen_root(tmp)
            for commit in ("abc123", "0" * 40):
                with self.assertRaises(splits.SplitError):
                    freeze.write(record(), commit, root, today=ON_TIME)
            bad = [dict(record(), R=3), dict(record(), primary_routes=["a", "b"]), dict(record(), T={"value": 0}),
                   dict(record(), comparators=record()["comparators"][1:]),
                   dict(record(), bound_rule={"rule": "guess", "assumptions": "x"}),
                   {k: v for k, v in record().items() if k != "signed_use"}]
            for r in bad:
                self.assertTrue(freeze.problems(r))
                with self.assertRaises(splits.SplitError):
                    freeze.write(r, HEAD, root, today=ON_TIME)
            self.assertFalse((root / "freeze.json").exists())
            omitted = dict(record(), comparators=record()["comparators"][1:],
                           omitted_comparators={methods.METHODS[0]: "a reference, not a competitor"})
            self.assertEqual(freeze.problems(omitted), [])

    def test_the_real_split_folder_has_no_freeze(self):
        self.assertFalse((splits.splits_dir() / "freeze.json").exists())


if __name__ == "__main__":
    unittest.main()
