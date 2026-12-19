"""``uqais bound``: one endpoint's one-sided exact binomial (Clopper-Pearson) bound, clopper-pearson-one-sided@1."""
import ast
import json
import subprocess
import sys
import unittest
from decimal import Decimal, localcontext
from pathlib import Path

from uqais import binomial_bound as b

SRC = Path(__file__).resolve().parents[1]/"src"/"uqais"/"binomial_bound.py"

# Direction, observed, unknown, n, the bound in percent as given (checked independently).
VECTORS = [("upper", 0, 0, 299, "0.996915"), ("upper", 0, 3, 299, "2.572647"), ("upper", 3, 0, 100, "7.5711"),
           ("lower", 3, 0, 3, "36.8403"), ("upper", 0, 1, 100, "4.6560"), ("lower", 95, 1, 100, "89.7747"),
           ("upper", 0, 0, 30, "9.5034")]


def bound(direction, n, observed, unknown, **level):
    return Decimal(b.compute(direction, n=n, observed=observed, unknown=unknown, **level)["bound_decimal"])


def uqais(*args):
    return subprocess.run([sys.executable, "-m", "uqais.cli", "bound", *args], capture_output=True, text=True)


class VectorsTest(unittest.TestCase):
    def test_the_given_vectors(self):
        for direction, observed, unknown, n, percent in VECTORS:
            with self.subTest(direction=direction, observed=observed, unknown=unknown, n=n):
                got = bound(direction, n, observed, unknown) * 100
                places = len(percent.split(".")[1])
                self.assertLessEqual(abs(got - Decimal(percent)), Decimal(5).scaleb(-places - 1), got)

    def test_closed_forms_to_thirty_places_rounded_outward(self):
        # With k = 0 the upper bound is 1 - alpha**(1/n); with k = n the lower bound is alpha**(1/n).
        for n in (1, 2, 30, 299, 1000):
            for alpha in ("0.05", "0.0125"):
                with self.subTest(n=n, alpha=alpha), localcontext() as ctx:
                    ctx.prec = 80
                    root = (Decimal(alpha).ln() / n).exp()
                    upper = bound("upper", n, 0, 0, alpha=alpha)
                    lower = bound("lower", n, n, 0, alpha=alpha)
                    # Outward rounding: never better than the exact bound, and at most one unit in the 30th place
                    # away (n = 1 shows the unit: the exact upper bound 1 - alpha has few digits).
                    self.assertTrue(0 <= upper - (1 - root) <= Decimal("1e-30"), upper - (1 - root))
                    self.assertTrue(0 <= root - lower <= Decimal("1e-30"), root - lower)

    def test_the_tail_probability_at_the_bound_is_alpha(self):
        with localcontext() as ctx:
            ctx.prec = 80
            for direction, observed, unknown, n, _ in VECTORS:
                r = b.compute(direction, n=n, observed=observed, unknown=unknown)
                p, k = Decimal(r["bound_decimal"]), r["k"]
                tail = b._at_most(k, n, p) if direction == "upper" else 1 - b._at_most(k - 1, n, p)
                self.assertLess(abs(tail - Decimal("0.05")), Decimal("1e-27"), (direction, k, n))


class EdgesTest(unittest.TestCase):
    def test_n_zero_gives_no_bound(self):
        for direction in b.DIRECTIONS:
            r = b.compute(direction, n=0, observed=0, unknown=0)
            self.assertEqual((r["bound"], r["bound_decimal"]), (None, None))
            self.assertIn("n = 0", r["no_bound"])

    def test_upper_with_k_equal_to_n_is_one(self):
        for observed, unknown in ((5, 0), (2, 3), (0, 5)):
            r = b.compute("upper", n=5, observed=observed, unknown=unknown)
            self.assertEqual((r["k"], r["bound"], Decimal(r["bound_decimal"])), (5, 1.0, Decimal(1)))

    def test_lower_with_k_zero_is_zero(self):
        for unknown in (0, 4):
            r = b.compute("lower", n=5, observed=0, unknown=unknown)
            self.assertEqual((r["k"], r["bound"], Decimal(r["bound_decimal"])), (0, 0.0, Decimal(0)))

    def test_invalid_input_is_refused(self):
        bad = [dict(direction="both", n=5, observed=0, unknown=0), dict(direction="upper", n=5, observed=4, unknown=2),
               dict(direction="upper", n=-1, observed=0, unknown=0), dict(direction="upper", n=5, observed=True,
                                                                          unknown=0),
               dict(direction="upper", n=5.0, observed=0, unknown=0),
               dict(direction="upper", n=5, observed=0, unknown=0, alpha="0"),
               dict(direction="upper", n=5, observed=0, unknown=0, alpha="1"),
               dict(direction="upper", n=5, observed=0, unknown=0, confidence="95%"),
               dict(direction="upper", n=5, observed=0, unknown=0, confidence=0.95),
               dict(direction="upper", n=5, observed=0, unknown=0, confidence="0.95", alpha="0.05")]
        for kwargs in bad:
            with self.subTest(**{k: repr(v) for k, v in kwargs.items()}), self.assertRaises(ValueError):
                b.compute(**kwargs)


class UnknownsTest(unittest.TestCase):
    """Turning a confirmed outcome into an unknown never improves the bound."""

    def check(self, n, observed, unknown):
        others = n - observed - unknown
        upper, lower = bound("upper", n, observed, unknown), bound("lower", n, observed, unknown)
        if observed:  # a confirmed adverse outcome (upper) or success (lower) becomes unknown
            self.assertGreaterEqual(bound("upper", n, observed - 1, unknown + 1), upper)
            self.assertLessEqual(bound("lower", n, observed - 1, unknown + 1), lower)
        if others:  # a confirmed outcome of the other kind becomes unknown
            self.assertGreaterEqual(bound("upper", n, observed, unknown + 1), upper)
            self.assertLessEqual(bound("lower", n, observed, unknown + 1), lower)

    def test_every_count_up_to_eight(self):
        for n in range(1, 9):
            for observed in range(n + 1):
                for unknown in range(n - observed + 1):
                    with self.subTest(n=n, observed=observed, unknown=unknown):
                        self.check(n, observed, unknown)

    def test_larger_samples(self):
        for n, observed, unknown in ((30, 0, 0), (30, 2, 1), (100, 3, 0), (100, 95, 1), (299, 0, 3), (299, 10, 10)):
            with self.subTest(n=n, observed=observed, unknown=unknown):
                self.check(n, observed, unknown)

    def test_an_unknown_is_a_possible_adverse_outcome_and_never_a_success(self):
        self.assertEqual(b.compute("upper", n=100, observed=2, unknown=3)["k"], 5)
        self.assertEqual(b.compute("lower", n=100, observed=90, unknown=3)["k"], 90)


class AlphaTest(unittest.TestCase):
    def test_alpha_and_confidence_name_the_same_level(self):
        self.assertEqual(bound("upper", 50, 2, 1, alpha="0.025"), bound("upper", 50, 2, 1, confidence="0.975"))
        r = b.compute("lower", n=50, observed=45, unknown=0)
        self.assertEqual((r["confidence"], r["alpha"]), ("0.95", "0.05"))

    def test_a_bonferroni_split_is_applied_as_given(self):
        # Two joint criteria at a family alpha of 0.05: the frozen plan gives each 0.025.
        split = b.compute("upper", n=299, observed=0, unknown=3, alpha="0.025")
        self.assertEqual((split["alpha"], split["confidence"]), ("0.025", "0.975"))
        self.assertGreater(Decimal(split["bound_decimal"]), bound("upper", 299, 0, 3))
        self.assertLess(bound("lower", 100, 95, 1, alpha="0.025"), bound("lower", 100, 95, 1))


class CommandTest(unittest.TestCase):
    def test_json_echoes_every_input(self):
        done = uqais("--direction", "upper", "--n", "299", "--observed", "0", "--unknown", "3", "--alpha", "0.025")
        self.assertEqual(done.returncode, 0, done.stderr)
        r = json.loads(done.stdout)
        self.assertEqual({k: r[k] for k in ("calculation", "direction", "n", "observed", "unknown", "alpha",
                                            "confidence", "k")},
                         {"calculation": "clopper-pearson-one-sided@1", "direction": "upper", "n": 299, "observed": 0,
                          "unknown": 3, "alpha": "0.025", "confidence": "0.975", "k": 3})
        self.assertEqual(r, b.compute("upper", n=299, observed=0, unknown=3, alpha="0.025"))

    def test_no_bound_is_a_result_and_bad_input_a_usage_error(self):
        done = uqais("--direction", "lower", "--n", "0", "--observed", "0", "--unknown", "0")
        self.assertEqual((done.returncode, json.loads(done.stdout)["bound"]), (0, None))
        for args in (["--direction", "upper", "--n", "3", "--observed", "3", "--unknown", "1"],
                     ["--direction", "upper", "--n", "3", "--observed", "0", "--unknown", "0", "--alpha", "0.05",
                      "--confidence", "0.95"],
                     ["--direction", "upper", "--n", "3", "--observed", "0"],
                     ["--direction", "upper", "--n", "3", "--observed", "0", "--unknown", "0", "--confidence", "2"]):
            with self.subTest(args=args):
                done = uqais(*args)
                self.assertEqual((done.returncode, done.stdout), (2, ""), done.stderr)

    def test_help_documents_the_calculation(self):
        done = uqais("--help")
        self.assertEqual(done.returncode, 0)
        text = " ".join(done.stdout.split())
        for words in ("Clopper-Pearson", "k = observed + unknown", "confirmed successes only", "With k = n it is 1",
                      "With k = 0 it is 0", "n = 0 gives no bound", "Bonferroni", "--confidence C is the same as "
                      "--alpha 1-C", "rounded outward"):
            self.assertIn(words, text)
        listing = subprocess.run([sys.executable, "-m", "uqais.cli", "--help"], capture_output=True, text=True)
        self.assertIn("bound", listing.stdout)


class StandardLibraryTest(unittest.TestCase):
    def test_only_the_standard_library_is_imported(self):
        tree = ast.parse(SRC.read_text())
        names = {a.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for a in node.names}
        names |= {node.module.split(".")[0] for node in ast.walk(tree)
                  if isinstance(node, ast.ImportFrom) and node.level == 0}
        self.assertTrue(names)
        self.assertLessEqual(names, set(sys.stdlib_module_names))
        self.assertFalse(any(isinstance(node, ast.ImportFrom) and node.level for node in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
