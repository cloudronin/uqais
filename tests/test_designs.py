import unittest
from studies.agents.compare_designs import budget_examples, compare, upper_limit


class DesignTest(unittest.TestCase):
    def test_maximum_and_control_size(self):
        rows = compare(2160)
        baseline = next(r for r in rows if r["method"] == "maximum" and r["tasks"] == 36)
        self.assertAlmostEqual(baseline["power_1pct"], .0095378349)
        self.assertAlmostEqual(upper_limit([0]*35+[2], 60), .0697815447)
        self.assertEqual(upper_limit([60]*36, 60), 1.)
        for row in rows:
            self.assertEqual(row["tasks"]*row["seeds"], 2160)
            self.assertLessEqual(row["size_bound"], .05)
            self.assertLessEqual(row["false_clear_near_boundary"], row["size_bound"])
            self.assertLessEqual(row["false_clear_heavy_tail"], row["size_bound"])

    def test_larger_budget_examples(self):
        examples = budget_examples()
        for row in examples:
            self.assertLessEqual(row["size_bound"], .05)
            self.assertEqual(row["including_controls"], 2*row["tasks"]*row["seeds"])
        self.assertAlmostEqual(examples[1]["power_1pct"], .8028982118)
        self.assertAlmostEqual(examples[2]["power_1pct"], .8274840088)

    def test_adopted_36_by_157_design(self):
        self.assertLess(upper_limit([0]*35+[5], 157), .05)
        self.assertGreater(upper_limit([0]*35+[6], 157), .05)
        self.assertAlmostEqual(upper_limit([0]*35+[5], 157), .0497913546, places=8)
        self.assertAlmostEqual(upper_limit([0]*35+[6], 157), .0571327255, places=8)
