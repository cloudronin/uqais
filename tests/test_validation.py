"""Model error: the committed demos verify, the metric is exact, and contamination fails loudly."""
import json
import math
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli.integrity import generate_keypair
from uqais import contract, population, validation

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT/"examples"/"model-error"
KEY = DEMO/"demo-issuer.pub"
FAMILY = "physmap-naca-gp@1"


def cou(name):
    return json.loads((DEMO/f"cou-{name}.json").read_text())


def bundle(name):
    folder = DEMO/name
    return json.loads((folder/"plan.json").read_text()), (folder/"receipts.jsonl").read_text()


def edit(receipts, row_id, change):
    rows = [json.loads(line) for line in receipts.splitlines()]
    for row in rows:
        if row["native"]["row_id"] == row_id:
            change(row["native"])
    return "".join(json.dumps(row) + "\n" for row in rows)


class DemoTest(unittest.TestCase):
    def test_the_two_committed_demos_verify(self):
        for name in ("entrance", "fully-developed"):
            passed = validation.verify(DEMO/name, KEY)
            self.assertIn("contamination: no reference row, or for leave-one-group-out its group, in its own "
                          "training set", passed)
            self.assertEqual(passed[-1], "report")

    def test_entrance_is_measured_and_fully_developed_is_not_assessed(self):
        entrance = json.loads((DEMO/"entrance"/"model-error.json").read_text())
        self.assertEqual((entrance["status"], entrance["points"], entrance["refits"]), ("measured", 45, 1))
        self.assertAlmostEqual(entrance["area_metric_nu"], 11.25, places=2)
        self.assertAlmostEqual(entrance["area_metric_pct"], 10.61, places=2)
        self.assertEqual(entrance["inside_band"], 26)
        self.assertLess(entrance["worst_drop_ratio"], 2)
        developed = json.loads((DEMO/"fully-developed"/"model-error.json").read_text())
        self.assertEqual((developed["status"], developed["points"], developed["refits"]), ("not assessed", 40, 5))
        self.assertEqual(developed["status_reason"], "5 distinct reference values")
        self.assertGreater(developed["worst_drop_ratio"], 2)
        for name in ("entrance", "fully-developed"):
            self.assertIn(validation.NEVER_TRAINED, (DEMO/name/"report.md").read_text())

    def test_artifact_pins(self):
        from uofa_cli.furnishers import pins
        for name in ("entrance", "fully-developed"):
            doc = json.loads((DEMO/name/"uofa.jsonld").read_text())
            self.assertTrue(pins.re_derivable(doc))
            self.assertEqual([p["supports"] for p in doc["sourcePin"]], ["re-derivation", "re-derivation"])

    def test_the_metric_can_be_checked_by_hand_from_the_receipts(self):
        p, receipts = bundle("entrance")
        rows = [json.loads(line)["native"] for line in receipts.splitlines()]
        diffs = [abs(r["nu_predicted"] - r["nu_measured"]) for r in rows]
        result = validation.replay(p, receipts)
        self.assertAlmostEqual(result["area_metric_nu"], sum(diffs) / len(diffs), places=12)
        band = [d <= r["nu_measured"] * math.hypot(3, 5) / 100 for d, r in zip(diffs, rows)]
        self.assertEqual(result["inside_band"], sum(band))


class MetricTest(unittest.TestCase):
    def test_u_pooling_area_known_values(self):
        self.assertAlmostEqual(validation.u_pooling_area([0.5]), 0.25)
        self.assertAlmostEqual(validation.u_pooling_area([0.0] * 7), 0.5)
        self.assertAlmostEqual(validation.u_pooling_area([1.0] * 7), 0.5)
        n = 40
        self.assertAlmostEqual(validation.u_pooling_area([(k + 0.5) / n for k in range(n)]), 1 / (4 * n))

    def test_normal_cdf(self):
        self.assertAlmostEqual(validation.normal_cdf(10, 10, 2), 0.5)
        self.assertAlmostEqual(validation.normal_cdf(12, 10, 2), 0.8413447460685429)


class ContaminationTest(unittest.TestCase):
    """A reference row put into training on purpose must fail by name, whoever wrote the receipt."""

    def test_a_row_in_its_own_training_set_is_caught(self):
        for name, row_id in (("entrance", 1), ("fully-developed", 10)):
            p, receipts = bundle(name)
            leaked = edit(receipts, row_id, lambda r: r["train_row_ids"].append(r["row_id"]))
            with self.assertRaises(contract.Check) as caught:
                validation.replay(p, leaked)
            self.assertEqual(caught.exception.name, "contamination")

    def test_a_group_sibling_in_training_is_caught_for_leave_one_group_out(self):
        p, receipts = bundle("fully-developed")
        # Row 11 shares row 10's (Re, Pr): no row ID repeats, but the surrogate has seen the input.
        leaked = edit(receipts, 10, lambda r: r["train_row_ids"].append(11))
        with self.assertRaises(contract.Check) as caught:
            validation.replay(p, leaked)
        self.assertEqual(caught.exception.name, "contamination")

    def test_the_runner_refuses_to_train_on_a_reference_row(self):
        runner = contract.load(FAMILY)
        real = runner._refits
        try:
            runner._refits = lambda context: [(refit, train + ref[:1], ref) for refit, train, ref in real(context)]
            with self.assertRaises(ValueError):
                runner.run("entrance")
        finally:
            runner._refits = real


class TamperTest(unittest.TestCase):
    def test_changed_receipts_are_caught_by_name(self):
        p, receipts = bundle("fully-developed")
        cases = [
            ("".join(receipts.splitlines(True)[:-1]), "completeness"),
            (edit(receipts, 10, lambda r: r.update(nu_measured=99.0)), "reference rows"),
            (edit(receipts, 10, lambda r: r.update(refit="Re=26400,Pr=0.71")), "reference rows"),
            (edit(receipts, 10, lambda r: r["train_row_ids"].pop()), "training sets"),
            (edit(receipts, 10, lambda r: r.update(nu_predicted_std=0.0)), "receipt values"),
        ]
        for broken, name in cases:
            with self.assertRaises(contract.Check) as caught:
                validation.replay(p, broken)
            self.assertEqual(caught.exception.name, name)

    def test_an_edited_bundle_fails_verify(self):
        with TemporaryDirectory() as scratch:
            copy = Path(scratch)/"edited"
            shutil.copytree(DEMO/"entrance", copy)
            result = json.loads((copy/"model-error.json").read_text())
            result["area_metric_nu"] = 1.0
            (copy/"model-error.json").write_text(json.dumps(result))
            with self.assertRaises(contract.Check) as caught:
                validation.verify(copy, KEY)
            self.assertEqual(caught.exception.name, "evidence digests")
            with self.assertRaises(contract.Check) as caught:
                validation.verify(DEMO/"entrance", ROOT/"examples"/"surrogate"/"fixture.pub")
            self.assertEqual(caught.exception.name, "issuer signature")


class PlanTest(unittest.TestCase):
    def test_refusals(self):
        with self.assertRaises(ValueError):
            validation.plan(FAMILY, "made-up", cou("entrance"))
        with self.assertRaises(ValueError):
            validation.plan("physmap-naca-entrance@1", "entrance", cou("entrance"))
        with self.assertRaises(ValueError):
            population.plan(FAMILY, cou("entrance"), 1)
        for extra in ({"tolerance": 0.05}, {"envelope": {}}, {"made_up": "x"}):
            with self.assertRaises(ValueError):
                validation.plan(FAMILY, "entrance", {**cou("entrance"), **extra})
        broken = cou("entrance")
        del broken["decision"]
        with self.assertRaises(ValueError):
            validation.plan(FAMILY, "entrance", broken)

    def test_a_fresh_plan_matches_the_committed_one(self):
        for name in ("entrance", "fully-developed"):
            committed = json.loads((DEMO/name/"plan.json").read_text())
            fresh = validation.plan(FAMILY, name, cou(name))
            self.assertEqual(fresh["uqais_version"], contract.__version__)
            self.assertEqual({**fresh, "uqais_version": committed["uqais_version"]}, committed)

    def test_certify_then_verify_round_trip_with_a_new_key(self):
        committed, receipts = bundle("entrance")
        p = {**committed, "uqais_version": contract.__version__}

        def plan_hash(plan):
            return contract.digest((json.dumps(plan, sort_keys=True, separators=(",", ":")) + "\n").encode())

        with TemporaryDirectory() as scratch:
            private, public = generate_keypair(Path(scratch)/"k.key")
            folder = Path(scratch)/"bundle"
            folder.mkdir()
            validation.certify(p, receipts, private, folder)
            self.assertEqual(validation.verify(folder, public)[-1], "report")
            # Same report as the 0.1.0 demo, apart from the hash of a plan that names this release.
            demo = (DEMO/"entrance"/"report.md").read_text()
            self.assertIn(plan_hash(committed), demo)
            self.assertEqual((folder/"report.md").read_text(), demo.replace(plan_hash(committed), plan_hash(p)))


class ReperformanceTest(unittest.TestCase):
    """Retraining is re-performance, not re-derivation: close agreement is expected, not identical bytes."""

    def test_retraining_here_reproduces_the_committed_predictions(self):
        runner = contract.load(FAMILY)
        for name in ("entrance", "fully-developed"):
            _p, receipts = bundle(name)
            committed = [json.loads(line)["native"] for line in receipts.splitlines()]
            for new, old in zip(runner.run(name), committed):
                self.assertEqual(new["row_id"], old["row_id"])
                self.assertTrue(math.isclose(new["nu_predicted"], old["nu_predicted"], rel_tol=1e-3),
                                f"{name} row {new['row_id']}: {new['nu_predicted']} vs {old['nu_predicted']}")


if __name__ == "__main__":
    unittest.main()
