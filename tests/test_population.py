import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli.integrity import generate_keypair
from uqais import bound, contract, population

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT/"examples"/"surrogate"
KEY = ROOT/"examples"/"cleanup"/"fixture.pub"
FAMILY = "physmap-naca-entrance@1"


def cou(name):
    return json.loads((DEMO/f"cou-{name}.json").read_text())


class BoundTest(unittest.TestCase):
    def test_known_limits(self):
        self.assertAlmostEqual(bound.upper_limit([0]*35+[2], 60), .0697815447, places=8)
        self.assertAlmostEqual(bound.upper_limit([0]*35+[5], 157), .0497913546, places=8)
        self.assertEqual(bound.upper_limit([157]+[0]*35, 157), 1.0)
        with self.assertRaises(ValueError):
            bound.upper_limit([0]*20, 157)

    def test_display_rounds_up(self):
        self.assertEqual(contract.pct_up(0.0101720), "1.02%")
        self.assertEqual(contract.pct_up(0.05), "5.00%")


class PopulationTest(unittest.TestCase):
    def test_the_two_committed_demos_verify(self):
        for name in ("fully-developed", "entrance-included"):
            self.assertIn("report", population.verify(DEMO/name, KEY))

    def test_same_surrogate_changed_context_changes_the_decision(self):
        cleared = json.loads((DEMO/"fully-developed"/"population-result.json").read_text())
        refused = json.loads((DEMO/"entrance-included"/"population-result.json").read_text())
        self.assertTrue(cleared["cleared"])
        self.assertLess(cleared["upper_limit"], .011)
        self.assertFalse(refused["cleared"])
        self.assertTrue(cleared["limit_covers_known"] and refused["limit_covers_known"])

    def test_a_population_plan_needs_tolerance_and_envelope(self):
        for field in ("tolerance", "envelope"):
            broken = cou("fully-developed")
            del broken[field]
            with self.assertRaises(ValueError):
                population.plan(FAMILY, broken, 1)

    def test_tampering_is_caught_by_name(self):
        with TemporaryDirectory() as scratch:
            private, public = generate_keypair(Path(scratch)/"k.key")
            p = population.plan(FAMILY, cou("entrance-included"), 3, tasks=30, runs=10)
            receipts = population.run(p)
            rows = receipts.splitlines()
            flipped = json.loads(rows[0])
            flipped["native"]["closure_validity_fired"] = not flipped["native"]["closure_validity_fired"]
            for broken, name in [("\n".join(rows[:-1]) + "\n", "completeness"),
                                 ("\n".join([json.dumps(flipped)] + rows[1:]) + "\n", "re-derived receipts")]:
                with self.assertRaises(contract.Check) as caught:
                    population.replay(p, broken)
                self.assertEqual(caught.exception.name, name)
            folder = Path(scratch)/"bundle"
            folder.mkdir()
            population.certify(p, receipts, private, folder)
            population.verify(folder, public)
            copy = Path(scratch)/"edited"
            shutil.copytree(folder, copy)
            plan = json.loads((copy/"plan.json").read_text())
            plan["context_of_use"]["tolerance"] = 0.5
            (copy/"plan.json").write_text(json.dumps(plan))
            with self.assertRaises(contract.Check):
                population.verify(copy, public)


class RegistryTest(unittest.TestCase):
    def test_unknown_family_and_wrong_contract_are_refused(self):
        with self.assertRaises(ValueError):
            contract.pin("made-up@1")
        with self.assertRaises(ValueError):
            population.plan("file-cleanup@1", cou("fully-developed"), 1)


if __name__ == "__main__":
    unittest.main()


class PinTest(unittest.TestCase):
    def test_artifact_pins_on_re_derivable_bundles(self):
        from uofa_cli.furnishers import pins
        for folder in (DEMO/"fully-developed", ROOT/"examples"/"cleanup"/"bundle"):
            doc = json.loads((folder/"uofa.jsonld").read_text())
            self.assertTrue(pins.re_derivable(doc))
            self.assertEqual([p["supports"] for p in doc["sourcePin"]], ["re-derivation", "re-derivation"])
            self.assertIn("2 artifact pins (re-derivable)", (folder/"report.md").read_text())
