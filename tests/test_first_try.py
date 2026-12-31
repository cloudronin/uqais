"""Small controlled fixtures. The real step solve is exercised by test_solvers."""
from unittest import TestCase
from unittest.mock import patch

from uqais import first_try as demo


class FirstTry(TestCase):
    def exercise(self, fail=None, bad_proof=False):
        calls = []
        fitted = []
        expected = demo.stepflow.designs(110, seed=0)
        ids = [r["case_id"] for r in expected]

        def solve(settings, row):
            k = row["case_id"]
            calls.append(k)
            if k == fail:
                return None, dict(status="failed")
            value = 9. if bad_proof and k in ids[30:70] else 1.
            return value, dict(status="ok")

        def fit(rows, answers):
            self.assertCountEqual(calls, ids[:20])
            self.assertEqual(rows, expected[:20])
            self.assertEqual(answers, [1.]*20)
            fitted.extend(rows)
            return lambda designs: [1.]*len(designs)

        with patch.object(demo.solvers, "solve", solve), patch.object(demo.stepflow, "fast_model", fit):
            report = demo.first_try()
        self.assertEqual(len(calls), len(set(calls)))
        self.assertCountEqual(calls, report["ledger"])
        counts = report["counts"]
        self.assertEqual(counts["calls"], sum(counts[k] for k in ("training", "learn", "proof", "fallback")))
        self.assertEqual(counts["calls"]+counts["trusted"], 110)
        self.assertEqual(len(fitted), 0 if fail in ids[:20] else 20)
        return report

    def test_paid_only(self):
        report = self.exercise()
        self.assertEqual(len(report["ledger"]), 70)
        self.assertEqual(report["counts"]["net_saved"], 40)
        self.assertIsNone(report["counts"]["wrong_trusted"])
        self.assertIsNone(report["counts"]["error_adjusted_net"])
        for decision in report["routing"]["decisions"]:
            self.assertNotIn(decision["case_id"], report["ledger"])

    def test_decline(self):
        counts = self.exercise(bad_proof=True)["counts"]
        self.assertEqual(counts["fallback"], 40)
        self.assertEqual(counts["wrong_trusted"], 0)
        self.assertEqual(counts["net_saved"], 0)
        self.assertEqual(counts["proof_exceedances"], 40)

    def test_failed_training(self):
        counts = self.exercise(fail="design-001")["counts"]
        self.assertEqual((counts["calls"], counts["failed_calls"], counts["fallback"]), (110, 1, 90))
        self.assertIsNone(counts["net_saved"])

    def test_failed_proof(self):
        data = self.exercise(fail="design-031")
        self.assertEqual(data["counts"]["proof_observed"], 39)
        self.assertEqual(data["counts"]["failed_calls"], 1)
        self.assertEqual(data["routing"]["regions"][0]["wrong"], 1)
        self.assertIsNone(data["counts"]["net_saved"])
