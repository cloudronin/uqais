"""uqais.remit: a Surrogate REMIT reads into the same contract steps 4 to 7 used, with no hand step.

The hand contracts in studies/rq1-throwaway/steps4to7/contracts/ were typed from the blind runs. Each is
rebuilt here from the REMIT file in forms/ and compared field by field on everything run.py reads. The
variable names differ only where a REMIT name has to be an identifier ("Ncrit / transition" is
"transition"), so variables are compared by position.
"""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

HAVE_REMIT = importlib.util.find_spec("uofa_cli.remit") is not None
STUDY = Path(__file__).resolve().parents[1] / "studies" / "rq1-throwaway" / "steps4to7"
CASES = {  # contract: (REMIT file, owner statement overrides)
    "sphere-fluid-known": ("sphere", {}),
    "sphere-fluid-unknown": ("sphere", {"S1": False}),
    "airfoil": ("airfoil", {}),
    "pipe-wall-known": ("pipe", {}),
    "pipe-wall-unknown": ("pipe", {"P1": False}),
}


@unittest.skipUnless(HAVE_REMIT, "needs a uofa with uofa_cli.remit (Surrogate REMIT); the pinned 0.20.0 has none")
class TestRemitReader(unittest.TestCase):
    def setUp(self):
        from uqais import remit
        self.remit = remit

    def build(self, name):
        form_name, statements = CASES[name]
        form = self.remit.load_form(STUDY / "forms" / f"{form_name}.remit.json")
        return self.remit.to_contract(form, example=form_name, contract=name, statements=statements)

    def test_every_hand_contract_is_rebuilt_from_remit(self):
        from uofa_cli import expr
        for name in CASES:
            with self.subTest(contract=name):
                hand = json.loads((STUDY / "contracts" / f"{name}.json").read_text())
                built = self.build(name)
                for key in ("example", "qoi", "regimes", "validity", "error", "tolerance", "solver_numerical_error"):
                    self.assertEqual(built[key], hand[key], key)
                self.assertEqual(len(built["variables"]), len(hand["variables"]))
                for b, h in zip(built["variables"], hand["variables"]):
                    for key in ("column", "varied_in_training", "known_at_use"):
                        self.assertEqual(b[key], h[key], f"{h['name']} {key}")
                    self.assertEqual(b.get("held_value"), h.get("held_value"), h["name"])
                    if b.get("held_match", {}).get("kind") == "relative":
                        self.assertEqual(b["held_match"]["within"], hand["held_match_rel"])
                self.assertEqual([(g["name"], expr.canonical(g["expr"]), g["needs"]) for g in built["groups"]],
                                 [(g["name"], expr.canonical(g["expr"]), g["needs"]) for g in hand["groups"]])

    def test_open_items_ride_along(self):
        self.assertEqual([o["code"] for o in self.build("airfoil")["open"]], ["T-OPEN-SOLVER"])
        self.assertIsNone(self.build("airfoil")["solver_numerical_error"])

    def test_refuses_remit_with_an_error(self):
        form = self.remit.load_form(STUDY / "forms" / "sphere.remit.json")
        bad = copy.deepcopy(form)
        bad["missing"]["variables"][0]["column"] = "fluid kinematic viscosity"
        with self.assertRaises(self.remit.RemitError):
            self.remit.to_contract(bad, example="sphere", contract="x")

    def test_formula_never_reaches_python_eval(self):
        self.assertAlmostEqual(self.remit.evaluate("U * D / nu", {"U": 2.0, "D": 0.05, "nu": 1e-5}), 1e4)
        from uofa_cli.expr import ExpressionError
        with self.assertRaises(ExpressionError):
            self.remit.evaluate("__import__('os').getcwd()", {})


if __name__ == "__main__":
    unittest.main()
