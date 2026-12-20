"""Step 4 analysis for work package E (studies/drivaerml/domain_check_analysis.py), on made-up data only."""
import importlib.util
import json
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studies/drivaerml"))
_spec = importlib.util.spec_from_file_location("dca", ROOT / "studies/drivaerml/domain_check_analysis.py")
dca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dca)
SPLIT = json.loads((ROOT / "studies/drivaerml/split.json").read_text())


def fake(slope, seed=0):
    """Made-up scores and errors for the 145 held-out cars. Not model output."""
    rng = np.random.default_rng(seed)
    runs = SPLIT["in_range"] + SPLIT["out_of_range"]
    score = {r: (rng.uniform(0.0070, 0.0083) if r in SPLIT["in_range"] else rng.uniform(0.0083, 0.0114)) for r in runs}
    rows = [{"run": r, "error_counts": float(slope * (score[r] - 0.007) + rng.normal(0, 3))} for r in runs]
    return rows, score


class OrderStatisticTest(unittest.TestCase):
    def test_vishnus_coverage_numbers(self):
        self.assertAlmostEqual(dca.order_stat(48, 0.90)["confidence"], 0.99363, places=4)
        self.assertAlmostEqual(dca.order_stat(97, 0.95)["confidence"], 0.99310, places=4)
        self.assertAlmostEqual(dca.order_stat(48, 0.90)["coverage_at_99"], 0.90853, places=4)
        self.assertAlmostEqual(dca.order_stat(97, 0.95)["one_new_car"], 97 / 98)

    def test_the_max_covers_q_of_the_population_as_often_as_stated(self):
        rng = np.random.default_rng(3)
        hits = np.mean([np.mean(rng.exponential(size=48).max() >= rng.exponential(size=4000)) >= 0.90
                        for _ in range(2000)])
        self.assertGreater(hits, 0.985)


    def test_the_subgroup_is_stated_at_81_percent_at_99_with_no_rounded_up_figure(self):
        rows, score = fake(slope=0)
        o, *_ = dca.analyze(rows, score, SPLIT, "made up")
        line = next(x for x in dca.report(o).splitlines() if x.strip().startswith("subgroup"))
        self.assertIn("covers 81.11% at 99% confidence", line)
        self.assertNotIn("90%", line)


class TrendTest(unittest.TestCase):
    def test_jackknife_plus_upper_line_covers_new_cars(self):
        rng = np.random.default_rng(1)
        hit = []
        for _ in range(300):
            x = rng.uniform(0, 1, 146)
            y = 2 + 5 * x + rng.standard_t(4, 146)
            _, hi = dca.jackknife_plus(x[:-1], y[:-1], x[-1:])
            hit.append(y[-1] <= hi[0])
        self.assertGreaterEqual(np.mean(hit), 0.90)

    def test_flat_on_noise_and_not_flat_on_a_clear_slope(self):
        rng = np.random.default_rng(2)
        x = rng.uniform(0, 1, 145)
        lo, hi = dca.slope_ci(x, rng.normal(0, 1, 145))
        self.assertTrue(lo <= 0 <= hi)
        lo, hi = dca.slope_ci(x, 10 * x + rng.normal(0, 1, 145))
        self.assertGreater(lo, 0)


    def test_the_trend_is_also_fitted_without_run_393_and_a_disagreement_is_said(self):
        rows, score = fake(slope=4000, seed=5)
        o, *_ = dca.analyze(rows, score, SPLIT, "made up")
        t0, t1 = o["trend"], o["trend_without_393"]
        self.assertEqual((t0["cars"], t1["cars"]), (145, 144))
        self.assertLess(t1["grid"][-1], t0["grid"][-1] + 1e-12)
        text = dca.report(o)
        self.assertIn("Trend, all 145 cars (primary)", text)
        self.assertIn("Trend, without run_393", text)
        self.assertNotIn("rests on run_393 alone", text)
        t1["flat"] = not t0["flat"]
        self.assertIn("rests on run_393 alone", dca.report(o))

    def test_one_far_car_alone_does_not_make_the_trend_rise(self):
        # Made up: no trend in 144 cars, one far car with a huge error. The bootstrap drops that car
        # from about a third of the resamples, so the slope interval reaches zero: reported flat.
        rows, score = fake(slope=0, seed=5)
        score["run_393"] = 0.0114
        for r in rows:
            if r["run"] == "run_393":
                r["error_counts"] = 200.0
        o, *_ = dca.analyze(rows, score, SPLIT, "made up")
        self.assertTrue(o["trend"]["flat"])
        self.assertTrue(o["trend_without_393"]["flat"])


class CheckFailureTest(unittest.TestCase):
    def test_misses_and_false_flags(self):
        f = dca.failures([1, 2, 3, 4], [12, 5, 20, 3], in_max=2)
        self.assertEqual((f["inside"], f["large"], f["misses_inside_and_large"], f["false_flags_outside_not_large"]),
                         (2, 2, 1, 1))
        self.assertEqual(dca.failures([1], [10.0], 2)["large"], 0)  # large means more than 10


class EndToEndTest(unittest.TestCase):
    def test_a_slope_gives_a_rising_bound_and_nothing_past_the_tested_edge(self):
        rows, score = fake(slope=4000)
        o, *_ = dca.analyze(rows, score, SPLIT, "made up")
        self.assertFalse(o["trend"]["flat"])
        self.assertEqual(o["bounds"]["in_range"]["n"], 48)
        self.assertEqual(o["bounds"]["out_of_range"]["n"], 97)
        self.assertEqual(o["check_failures"]["changed_side"], [])
        z = o["zones"]
        inside = dca.bound_for(z["inside_up_to"] * 0.99, o)
        mid = dca.bound_for((z["inside_up_to"] + z["tested_up_to"]) / 2, o)
        edge = dca.bound_for(z["tested_up_to"], o)
        past = dca.bound_for(z["tested_up_to"] * 1.01, o)
        self.assertEqual((inside["zone"], inside["status"]), (dca.IN, "measured"))
        self.assertEqual((mid["zone"], mid["status"]), (dca.BEYOND, "estimate"))
        self.assertLess(mid["bound_counts"], edge["bound_counts"])
        self.assertEqual((past["zone"], past["bound_counts"]), (dca.NA, None))
        self.assertIn("NOT FLAT", dca.report(o))

    def test_a_flat_trend_is_reported_flat_and_falls_back_to_the_set_bound(self):
        rows, score = fake(slope=0, seed=5)
        o, *_ = dca.analyze(rows, score, SPLIT, "made up")
        self.assertTrue(o["trend"]["flat"])
        mid = dca.bound_for((o["zones"]["inside_up_to"] + o["zones"]["tested_up_to"]) / 2, o)
        self.assertEqual(mid["bound_counts"], o["bounds"]["out_of_range"]["bound_counts"])
        self.assertIn("FLAT: the score does not predict error", dca.report(o))


if __name__ == "__main__":
    unittest.main()
