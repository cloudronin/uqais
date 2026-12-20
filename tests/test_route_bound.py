"""The per-route bound: Wilks order statistic, 29 cases at 90 % coverage and 95 % confidence, else unbounded."""
import random
import unittest

from scipy.stats import beta, binom

from uqais import route_bound as rb
from uqais.splits import MIN_ROUTE_CASES


class RouteBound(unittest.TestCase):
    def test_29_is_the_minimum(self):
        self.assertIsNone(rb.rank(MIN_ROUTE_CASES - 1))
        self.assertEqual(rb.rank(MIN_ROUTE_CASES), MIN_ROUTE_CASES)
        self.assertEqual([rb.rank(n) for n in (60, 91)], [59, 87])

    def test_rank_gives_the_stated_confidence(self):
        for n in (29, 35, 60, 91, 200):
            m = rb.rank(n)
            # the coverage of the m-th smallest of n is Beta(m, n - m + 1)
            self.assertGreaterEqual(beta.sf(rb.COVERAGE, m, n - m + 1), rb.CONFIDENCE - 1e-12)
            if m > 1:
                self.assertLess(binom.cdf(m - 2, n, rb.COVERAGE), rb.CONFIDENCE)

    def test_bound_and_unbounded(self):
        errors = [float(i) for i in range(1, 30)]
        self.assertEqual(rb.bound(errors)["bound"], 29.0)
        self.assertEqual(rb.bound(errors[:-1])["status"], rb.UNBOUNDED)
        self.assertIsNone(rb.bound(errors[:-1])["bound"])

    def test_coverage_holds_in_simulation(self):
        rnd = random.Random(3)
        hits = 0
        for _ in range(4000):
            errs = [rnd.random() for _ in range(40)]
            hits += rb.bound(errs)["bound"] >= 0.9   # covers >= 90 % of a Uniform(0, 1) error
        self.assertGreater(hits / 4000, 0.94)

    def test_bounds_learn_on_bound_cases_only(self):
        case = {"case_id": "a", "part": "kept_back", "qoi_predicted": 1.0, "qoi_reference": 2.0}
        with self.assertRaises(ValueError):
            rb.route_bounds([case], lambda c: "all")
        bound_cases = [dict(case, case_id=str(i), part="bound", qoi_predicted=1.0 + i / 100) for i in range(30)]
        out = rb.route_bounds(bound_cases, lambda c: "all", kind="rel")
        self.assertEqual(out["all"]["status"], "bounded")
        self.assertEqual(out["all"]["error"], "rel")


    def test_conformal_rule(self):
        self.assertEqual([rb.conformal_rank(n) for n in (8, 9, 19, 29, 60)], [None, 9, 18, 27, 55])
        errors = [float(i) for i in range(1, 30)]
        out = rb.bound(errors, rule="conformal")
        self.assertEqual((out["bound"], out["rank"], out["confidence"], out["rule"]), (27.0, 27, None, "conformal"))
        self.assertEqual(rb.bound(errors[:8], rule="conformal")["status"], rb.UNBOUNDED)
        with self.assertRaises(ValueError):
            rb.bound(errors, rule="other")
        rnd = random.Random(5)
        hits = 0
        for _ in range(4000):   # marginal coverage of one new case is at least 90 %
            errs = [rnd.random() for _ in range(20)]
            hits += rnd.random() <= rb.bound(errs, rule="conformal")["bound"]
        self.assertGreater(hits / 4000, 0.89)


if __name__ == "__main__":
    unittest.main()
