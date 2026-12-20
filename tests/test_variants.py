"""The variant generator (R8). Nothing here opens a kept_back_answers.csv. DrivAerML results are made up."""
import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import baselines, methods, splits, variants

HAS_PHYSMAP = bool(importlib.util.find_spec("physmap"))


class Rule(unittest.TestCase):
    def test_salt_and_group(self):
        self.assertEqual(variants.salt("pipe"), "uqais-split-v1:variant:pipe:")
        self.assertEqual(splits.rules()["variants"]["salt"].replace("<parent>", "pipe"), variants.salt("pipe"))
        u = int(splits.key("pipe", "row_3", variants.salt("pipe"))[:16], 16) / 2**64
        want = "build" if u < 0.35 else "bound" if u < 0.75 else "kept_back"
        self.assertEqual(variants.part_of("pipe", "row_3"), want)

    def test_id_is_the_recipe_hash(self):
        a, b = variants.recipe("pipe", subset=20, seed=1), variants.recipe("pipe", subset=20, seed=2)
        self.assertEqual(variants.variant_id(a), variants.variant_id(variants.recipe("pipe", seed=1, subset=20)))
        self.assertNotEqual(variants.variant_id(a), variants.variant_id(b))
        self.assertTrue(variants.variant_id(a).startswith("pipe-"))
        with self.assertRaises(ValueError):
            variants.recipe("pipe", depth=3)
        with self.assertRaises(splits.SplitError):
            variants.recipe("coldplate")

    def test_choose_training(self):
        pool = {f"r{i}": {"x": i} for i in range(10)}
        r = variants.recipe("drivaerml", leave_out={"column": "x", "low": 2, "high": 4})
        self.assertEqual(variants.choose_training(r, pool), ["r0", "r1", "r5", "r6", "r7", "r8", "r9"])
        r = variants.recipe("drivaerml", subset=4, seed=7)
        picked = variants.choose_training(r, pool)
        self.assertEqual(len(picked), 4)
        self.assertEqual(picked, variants.choose_training(r, pool))
        self.assertNotEqual(picked, variants.choose_training(variants.recipe("drivaerml", subset=4, seed=8), pool))
        with self.assertRaises(ValueError):
            variants.choose_training(variants.recipe("drivaerml", subset=11), pool)
        with self.assertRaises(ValueError):
            variants.choose_training(variants.recipe("drivaerml", leave_out={"column": "x", "low": 0, "high": 8}), pool)


@unittest.skipUnless(HAS_PHYSMAP, "physmap is not installed")
class Pipe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.full = variants.recipe("pipe")
        cls.left = variants.recipe("pipe", leave_out={"column": "Re", "low": 36500.0, "high": 36500.0})
        cls.info = {r["leave_out"] is None: variants.make(r, Path(cls.tmp.name) / variants.variant_id(r))
                    for r in (cls.full, cls.left)}
        _, cls.kept = variants.parent_split("pipe")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def folder(self, r):
        return Path(self.tmp.name) / variants.variant_id(r)

    def doc(self, r):
        return json.loads((self.folder(r) / "split.json").read_text())

    def test_written_variants_check(self):
        for r in (self.full, self.left):
            self.assertEqual(variants.check(self.folder(r)), [])

    def test_parent_kept_back_stays_out(self):
        for r in (self.full, self.left):
            doc = self.doc(r)
            universe = {i for ids in doc["universe"]["ids"].values() for i in ids}
            self.assertFalse(universe & set(self.kept))
            self.assertEqual(doc["excluded_other"]["ids"], self.kept)

    def test_full_training_reproduces_the_parent(self):
        doc = self.doc(self.full)
        self.assertEqual(doc["counts"]["total"], {"build": 12, "bound": 15, "kept_back": 8})
        self.assertEqual(doc["excluded_training"]["ids"], splits.load_doc("pipe")["excluded_training"]["ids"])
        receipts = {f"row_{json.loads(line)['native']['row_id']}": json.loads(line)["native"]["nu_predicted"]
                    for line in (splits.ROOT / "examples/model-error/entrance/receipts.jsonl").read_text().splitlines()}
        mine = {row["case_id"]: row["qoi_predicted"] for row in variants.load(self.folder(self.full), "build")
                + variants.load(self.folder(self.full), "bound") + variants.load(self.folder(self.full), "kept_back")}
        for i, nu in mine.items():
            self.assertAlmostEqual(nu, receipts[i], delta=1e-6 * abs(receipts[i]))

    def test_left_out_region_becomes_cases(self):
        doc = self.doc(self.left)
        self.assertEqual(doc["excluded_training"]["count"], 32)
        universe = {i for ids in doc["universe"]["ids"].values() for i in ids}
        rows = variants._pipe_rows()
        left = {i for i, row in rows.items() if row["Re"] == 36500.0 and row["x_over_D"] >= 10}
        self.assertEqual(len(left), 8)
        self.assertTrue(left <= universe)
        self.assertTrue(set(doc["universe"]["ids"]) <= set(splits.load_doc("pipe")["universe"]["ids"]))

    def test_same_case_same_part_in_every_variant(self):
        a, b = self.doc(self.full), self.doc(self.left)
        wa = {i: p for p in splits.PARTS for i in a["parts"][p]}
        wb = {i: p for p in splits.PARTS for i in b["parts"][p]}
        shared = set(wa) & set(wb)
        self.assertEqual(len(shared), 35)
        self.assertTrue(all(wa[i] == wb[i] for i in shared))

    def test_kept_back_inputs_only(self):
        kept = variants.load(self.folder(self.left), "kept_back")
        self.assertTrue(kept)
        self.assertFalse(any(splits.is_answer(k) for c in kept for k in c))
        build = variants.load(self.folder(self.left), "build")
        self.assertTrue(all("qoi_reference" in c for c in build))

    def test_record_scores_build_and_bound_only(self):
        e = self.info[False]["error_on_build_and_bound"]
        c = self.info[False]["counts"]["total"]
        self.assertEqual(e["n"], c["build"] + c["bound"])

    def test_tampering_is_caught(self):
        with TemporaryDirectory() as tmp:
            info = variants.make(self.left, tmp)
            doc = json.loads((Path(tmp) / "split.json").read_text())
            moved = doc["parts"]["build"].pop()
            doc["parts"]["kept_back"].append(moved)
            (Path(tmp) / "split.json").write_text(splits.dumps(doc))
            problems = variants.check(tmp)
            self.assertTrue(any("rule gives" in p for p in problems))
            self.assertTrue(any("SHA-256" in p for p in problems))
            self.assertEqual(info["variant"], variants.variant_id(self.left))

    def test_a_method_runs_on_a_variant(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.jsonl"
            info = variants.run(baselines.TreeLearner(rule="conformal"), self.folder(self.left), out)
            decisions = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual(info["source"], variants.variant_id(self.left))
        self.assertEqual(sorted(d["case_id"] for d in decisions), sorted(self.doc(self.left)["parts"]["kept_back"]))

    def test_default_recipes(self):
        rs = variants.recipes("pipe")
        self.assertEqual(len(rs), 16)
        self.assertEqual(len({variants.variant_id(r) for r in rs}), 16)


class DrivAerML(unittest.TestCase):
    def results(self, train, garbage_for_skipped=True):
        """Made-up results for every car: parent kept-back and training cars get garbage that would fail
        to parse, to show they are dropped unused."""
        pool, _ = variants._drivaerml_pool()
        stratum, kept = variants.parent_split("drivaerml")
        rows = []
        for n, i in enumerate(sorted(set(pool) | set(stratum), key=splits.natural)):
            skip = i in kept or i in train
            rows.append({"run": i, "cd_predicted": "x" if skip else 0.30, "cd_reference": "x" if skip else 0.31,
                         "isolation_score": "x" if skip else (0.0090 if n % 3 == 0 else 0.0080),
                         "outside_parameter_box": 0})
        return rows

    def test_plan_is_a_fixed_subset_of_the_training_cars(self):
        r = variants.recipe("drivaerml", subset=170, seed=1)
        p = variants.plan(r)
        pool, _ = variants._drivaerml_pool()
        self.assertEqual((p["n_train"], len(pool)), (170, 339))
        self.assertTrue(set(p["train"]) <= set(pool))
        self.assertEqual(p["train"], variants.plan(r)["train"])
        self.assertIn("approval", p["note"])

    def test_leave_out_needs_a_table(self):
        r = variants.recipe("drivaerml", leave_out={"column": "length", "low": 0, "high": 1})
        with self.assertRaises(ValueError):
            variants.plan(r)
        pool, _ = variants._drivaerml_pool()
        table = [{"case_id": i, "length": n % 4} for n, i in enumerate(pool)]
        self.assertEqual(variants.plan(r, table)["n_train"], sum(1 for n in range(len(pool)) if n % 4 > 1))

    def test_make_needs_results(self):
        with self.assertRaises(Exception) as caught:
            variants.make(variants.recipe("drivaerml", subset=170, seed=1))
        self.assertIn("DoMINO", str(caught.exception))

    def test_make_from_results(self):
        r = variants.recipe("drivaerml", subset=250, seed=2)
        train = variants.plan(r)["train"]
        stratum, kept = variants.parent_split("drivaerml")
        with TemporaryDirectory() as tmp:
            info = variants.make(r, tmp, results=self.results(train))
            self.assertEqual(variants.check(tmp), [])
            doc = json.loads((Path(tmp) / "split.json").read_text())
        universe = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
        self.assertEqual(len(universe), (339 - 250) + (145 - 35))
        for i, s in universe.items():
            if i in stratum:
                self.assertEqual(s, stratum[i])
        self.assertFalse(set(universe) & set(kept))
        self.assertEqual(info["trained_on"]["count"], 250)

    def test_missing_results_are_refused(self):
        r = variants.recipe("drivaerml", subset=250, seed=2)
        rows = self.results(variants.plan(r)["train"])
        keep = [row for row in rows if row["cd_predicted"] == "x"] + [row for row in rows if row["cd_predicted"] != "x"][1:]
        with TemporaryDirectory() as tmp, self.assertRaises(splits.SplitError):
            variants.make(r, tmp, results=keep)


if __name__ == "__main__":
    unittest.main()
