"""The scorer (R6), on made-up answers only. No real kept-back answer is read here."""
import io
import json
import math
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import score as sc
from uqais import splits


def case(i, route="a", to_solver=False, bound=1.0, error=0.5):
    c = {"case_id": f"k{i:03d}", "route": route, "to_solver": to_solver, "bound": bound}
    if error is not None:
        c["abs_error"] = error
    return c


class Coverage(unittest.TestCase):
    def test_flawless_route_needs_29_36_39(self):
        """The design doc: a flawless route needs 29/29 at R = 1, 36/36 at R = 2, 39/39 at R = 3."""
        for R, n in ((1, 29), (2, 36), (3, 39)):
            self.assertGreaterEqual(sc.lower_limit(n, n, 0.05 / R), 0.90)
            self.assertLess(sc.lower_limit(n - 1, n - 1, 0.05 / R), 0.90)
        self.assertIsNone(sc.lower_limit(0, 0))
        self.assertEqual(sc.lower_limit(0, 10), 0.0)

    def test_check_cases_for_80_percent_power(self):
        """The design doc: at a true coverage of 97 %, 76 cases at R = 1, 100 at R = 2, 120 at R = 3."""
        self.assertEqual([sc.required_checks(0.97, 0.05 / R) for R in (1, 2, 3)], [76, 100, 120])

    def test_route_rows(self):
        cases = ([case(i) for i in range(29)] + [case(100, error=None)]
                 + [case(200 + i, route="b") for i in range(5)] + [case(300, route="c", to_solver=True, bound=None)])
        rows = {r["route"]: r for r in sc.route_coverage(cases, primary_routes=["a"])}
        a = rows["a"]
        self.assertEqual((a["n"], a["within"], a["missing_reference"], a["alpha"]), (30, 29, 1, 0.05))
        self.assertGreaterEqual(a["lower_complete_case"], 0.90)          # 29 of 29 known
        self.assertLess(a["lower_conservative"], 0.90)                   # the missing one counts as outside
        self.assertEqual(a["verdict"], "unassessed")
        self.assertEqual(rows["b"]["verdict"], "secondary: CFD in deployment")
        self.assertNotIn("c", rows)                                      # sent to the solver: not accepted
        both = {r["route"]: r for r in sc.route_coverage(cases, primary_routes=["a", "b"])}
        self.assertEqual(both["a"]["alpha"], 0.025)
        full = [case(i) for i in range(29)]
        self.assertEqual(sc.route_coverage(full)[0]["verdict"], "bounded")
        self.assertEqual(sc.route_coverage(full, threshold=0.5), [])
        self.assertEqual(sc.route_coverage(full, threshold=0.5, primary_routes=["a"])[0]["verdict"], "no cases")


class Threshold(unittest.TestCase):
    def test_a_bound_above_the_threshold_is_a_fallback(self):
        cases = [case(0, bound=0.2), case(1, bound=2.0), case(2, to_solver=True, bound=None),
                 case(3, bound=None), case(4, bound=math.inf)]
        self.assertEqual([r["accepted"] for r in sc.at_threshold(cases, 1.0)], [True, False, False, False, False])
        self.assertEqual(sc.solver_runs(cases, 1.0)["fallback"], 4)
        self.assertEqual(sc.solver_runs(cases)["fallback"], 3)

    def test_curve(self):
        cases = [case(i, bound=b, error=b / 2) for i, b in enumerate((0.1, 0.5, 0.9, 1.5, 3.0))]
        rows = sc.curve(cases, {"tight": 0.5, "loose": 2.0, "mid": 1.0}, primary="mid")
        self.assertEqual([r["tier"] for r in rows], ["tight", "mid", "loose"])
        self.assertEqual([r["primary"] for r in rows], [False, True, False])
        self.assertEqual([r["fallback"] for r in rows], [3, 2, 1])
        self.assertEqual(rows[-1]["coverage_complete_case"], 1.0)
        with self.assertRaises(ValueError):
            sc.curve(cases, {"mid": 1.0}, primary="other")


def paired(n, both, u_only, b_only):
    """Made-up decisions for U and B with the four counts given; the rest neither."""
    u, b = [], []
    for i in range(n):
        fu = i < both + u_only
        fb = i < both or both + u_only <= i < both + u_only + b_only
        u.append(case(i, to_solver=fu, bound=None if fu else 1.0))
        b.append(case(i, to_solver=fb, bound=None if fb else 1.0))
    return u, b


class TenPercentRule(unittest.TestCase):
    def test_cells_and_rates(self):
        u, b = paired(100, 40, 5, 20)
        r = sc.paired_savings(u, b, seed=1)
        self.assertEqual(r["cells"], {"both": 40, "u_only": 5, "b_only": 20, "neither": 35})
        self.assertEqual((r["p_u"], r["p_b"]), (0.45, 0.60))
        self.assertAlmostEqual(r["gap"], 0.9 * 0.60 - 0.45)
        self.assertAlmostEqual(r["relative_savings"], 0.25)

    def test_exactly_ten_percent_is_not_established(self):
        u, b = paired(200, 90, 0, 10)                                    # 50 % to 45 %: a point estimate on the line
        r = sc.paired_savings(u, b, seed=1)
        self.assertAlmostEqual(r["gap"], 0.0)
        self.assertLess(r["gap_lower"], 0)
        self.assertFalse(r["established"])
        self.assertFalse(r["win"])

    def test_a_clear_gap_is_established(self):
        u, b = paired(200, 40, 0, 80)                                    # 60 % to 20 %
        r = sc.paired_savings(u, b, seed=1)
        self.assertGreater(r["gap_lower"], 0)
        self.assertTrue(r["established"] and r["win"])
        lo, hi = r["relative_savings_interval"]
        self.assertLess(lo, r["relative_savings"])
        self.assertGreater(hi, r["relative_savings"])

    def test_zero_comparator_rate(self):
        u, b = paired(50, 0, 0, 0)
        r = sc.paired_savings(u, b, seed=1)
        self.assertIsNone(r["relative_savings"])
        self.assertFalse(r["established"])
        self.assertIn("undefined", r["reasons"][0])

    def test_seeded_and_logged(self):
        u, b = paired(120, 30, 5, 25)
        self.assertEqual(sc.paired_savings(u, b, seed=7), sc.paired_savings(u, b, seed=7))
        self.assertEqual(sc.paired_savings(u, b)["seed"], sc.derive_seed("paired", 120, math.inf))

    def test_same_cases_only(self):
        u, b = paired(10, 2, 1, 3)
        with self.assertRaises(ValueError):
            sc.paired_savings(u[:-1], b)

    def test_accuracy_qualification(self):
        u, b = paired(200, 40, 0, 80)
        r = sc.paired_savings(u, b, seed=1, u_routes_bounded=set())
        self.assertTrue(r["established"])
        self.assertFalse(r["accuracy_qualified"])
        self.assertFalse(r["win"])
        self.assertTrue(sc.paired_savings(u, b, seed=1, u_routes_bounded={"a"})["win"])

    def test_lower_limit_holds_its_level(self):
        """With true rates on the 10 % line, the one-sided limit is above 0 in about 5 % of experiments."""
        import numpy as np

        rng = np.random.default_rng(11)
        probs = [0.40, 0.05, 0.10, 0.45]                                 # pB 0.50, pU 0.45: 0.9 pB - pU = 0
        wrong, runs = 0, 300
        for _ in range(runs):
            cells = rng.multinomial(200, probs)
            u, b = paired(200, cells[0], cells[1], cells[2])
            wrong += sc.paired_savings(u, b, seed=int(rng.integers(1 << 30)), resamples=2000)["established"]
        self.assertLess(wrong / runs, 0.10)


class ThroughTheSplit(unittest.TestCase):
    """End to end on the DrivAerML kept-back IDs with made-up answers: predictions are hashed first."""

    def test_score_file_and_command(self):
        kept = splits.load_doc("drivaerml")["parts"]["kept_back"]
        answers = [{"case_id": i, "qoi_reference": 0.30, "qoi_predicted": 0.30 + (j % 7) / 1000}
                   for j, i in enumerate(kept)]
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            u_path, b_path, a_path = tmp/"u.jsonl", tmp/"b.jsonl", tmp/"answers.csv"
            u_path.write_text("".join(json.dumps({"case_id": i, "route": "all", "to_solver": j % 4 == 0,
                                                  "bound": None if j % 4 == 0 else 0.01}) + "\n"
                                      for j, i in enumerate(kept)))
            b_path.write_text("".join(json.dumps({"case_id": i, "route": "all", "to_solver": True, "bound": None})
                                      + "\n" for i in kept))
            a_path.write_text("case_id,qoi_reference,qoi_predicted\n"
                              + "".join(f"{a['case_id']},{a['qoi_reference']},{a['qoi_predicted']}\n" for a in answers))
            result = sc.score_file("drivaerml", u_path, a_path, out=io.StringIO())
            self.assertEqual(len(result["cases"]), len(kept))
            out = io.StringIO()
            with redirect_stdout(out):
                code = sc.main(["drivaerml", str(u_path), str(a_path), "--threshold", "tier1=0.005",
                                "--threshold", "tier2=0.02", "--primary", "tier2", "--route", "all",
                                "--compare", str(b_path), "--out", str(tmp/"result.json")])
            self.assertEqual(code, 0)
            r = json.loads((tmp/"result.json").read_text())
        self.assertEqual(r["manifest_sha256"], splits.SPLITS_V1_SHA256)
        self.assertEqual([row["tier"] for row in r["curve"]], ["tier1", "tier2"])
        self.assertEqual(r["curve"][0]["fallback"], len(kept))           # every bound 0.01 is above 0.005
        self.assertEqual(r["paired"]["p_b"], 1.0)
        self.assertEqual(r["paired"]["cells"]["both"], sum(1 for j in range(len(kept)) if j % 4 == 0))
        self.assertTrue(r["paired"]["established"])


if __name__ == "__main__":
    unittest.main()
