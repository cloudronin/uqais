"""The route case calculator: cases one route needs, what a budget buys, and the uqais route-cases command."""
import contextlib
import io
import sys
import unittest
from unittest import mock

from scipy.stats import binom

from uqais import cli
from uqais import route_bound as rb
from uqais.splits import MIN_ROUTE_CASES


def run_cli(*argv):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["uqais", "route-cases", *argv]), contextlib.redirect_stdout(out):
        cli.main()
    return out.getvalue()


class CasesNeeded(unittest.TestCase):
    def test_known_answers(self):
        self.assertEqual(rb.cases_needed(), 29)
        self.assertEqual(rb.cases_needed(0.90, 0.95, over=1), 46)
        self.assertEqual(rb.cases_needed(0.95, 0.95), 59)
        self.assertEqual(rb.cases_needed(0.80, 0.90), 11)

    def test_defaults_match_the_route_bound_rule(self):
        self.assertEqual(rb.cases_needed(), MIN_ROUTE_CASES)

    def test_agrees_with_rank(self):
        for coverage, confidence in ((0.9, 0.95), (0.95, 0.95), (0.8, 0.9), (0.99, 0.99), (0.5, 0.5)):
            n = rb.cases_needed(coverage, confidence)
            self.assertIsNotNone(rb.rank(n, coverage, confidence))
            self.assertIsNone(rb.rank(n - 1, coverage, confidence))
            for over in (1, 2, 5):
                n = rb.cases_needed(coverage, confidence, over)
                self.assertLessEqual(rb.rank(n, coverage, confidence), n - over)
                m = rb.rank(n - 1, coverage, confidence)
                self.assertTrue(m is None or m > n - 1 - over)

    def test_the_tail_statement(self):
        # smallest n with P(Binomial(n, 1 - coverage) <= over) <= 1 - confidence
        for over in (0, 1, 3):
            n = rb.cases_needed(0.9, 0.95, over)
            self.assertLessEqual(binom.cdf(over, n, 0.1), 0.05 + 1e-12)
            self.assertGreater(binom.cdf(over, n - 1, 0.1), 0.05)

    def test_bad_inputs(self):
        for kwargs in ({"coverage": 1.0}, {"confidence": 0.0}, {"over": -1}):
            with self.assertRaises(ValueError):
                rb.cases_needed(**kwargs)


class Budget(unittest.TestCase):
    def test_budget_and_share(self):
        b = rb.budget(200, 0.1)
        self.assertEqual((b["needed"], b["routes"], b["smallest"], b["bounded"], b["budget_needed"]),
                         (29, 6, 20, False, 290))
        self.assertAlmostEqual(b["strongest_coverage"], 0.05 ** (1 / 20))
        self.assertTrue(rb.budget(290, 0.1)["bounded"])

    def test_share_arithmetic_is_exact(self):
        # 29 / 0.1 in floats is 290.00000000000006; the needed budget is 290, not 291
        self.assertEqual(rb.budget(0, 0.1)["budget_needed"], 290)
        self.assertEqual(rb.budget(290, 0.1)["smallest"], 29)

    def test_strongest_coverage_round_trips(self):
        for n in (29, 46, 100):
            c = rb.strongest_coverage(n)
            self.assertIsNotNone(rb.rank(n, c - 1e-9))
        self.assertIsNone(rb.strongest_coverage(1, over=1))

    def test_bad_share(self):
        for share in (0, 1.5):
            with self.assertRaises(ValueError):
                rb.budget(100, share)


class Command(unittest.TestCase):
    def test_per_route(self):
        self.assertIn("per route   29 bound cases", run_cli())
        self.assertIn("per route   46 bound cases", run_cli("--over", "1"))
        self.assertIn("per route   59 bound cases", run_cli("--coverage", "0.95"))
        self.assertIn("per route   11 bound cases", run_cli("--coverage", "0.8", "--confidence", "0.9"))

    def test_budget(self):
        out = run_cli("--budget", "200", "--share", "0.1")
        self.assertIn("at most 6 route(s)", out)
        self.assertIn("20 cases at a 10% share: unbounded", out)
        self.assertIn("a budget of 290", out)

    def test_budget_needs_share(self):
        with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()):
            run_cli("--budget", "200")
        self.assertEqual(stop.exception.code, 1)


if __name__ == "__main__":
    unittest.main()


class SplitAlpha(unittest.TestCase):
    """--candidates and --routes: the v0.6 rule's split miss chance (keep the one-entry table as a candidate)."""

    def test_split_counts(self):
        self.assertIn("per route   36 bound cases", run_cli("--candidates", "2"))
        for routes, n in ((2, 42), (3, 46), (4, 49)):
            self.assertIn(f"per route   {n} bound cases", run_cli("--candidates", "2", "--routes", str(routes)))

    def test_default_output_unchanged(self):
        out = run_cli()
        self.assertNotIn("split", out)
        self.assertIn("per route   29 bound cases", out)

    def test_budget_uses_split_confidence(self):
        out = run_cli("--candidates", "2", "--budget", "72", "--share", "0.5")
        self.assertIn("smallest    36 cases at a 50% share: bounded", out)
        out = run_cli("--candidates", "2", "--budget", "70", "--share", "0.5")
        self.assertIn("unbounded", out)
