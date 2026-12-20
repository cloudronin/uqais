"""Judging pieces of studies/drivaerml/guard_candidates.py, on toy data only."""
import importlib.util
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studies/drivaerml"))
_spec = importlib.util.spec_from_file_location("gc", ROOT / "studies/drivaerml/guard_candidates.py")
gc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gc)


class ThresholdTest(unittest.TestCase):
    def test_a_clean_split_is_found(self):
        t = gc.pick_threshold([1, 2, 3, 10, 11], [0, 0, 0, 1, 1])
        self.assertTrue(3 <= t < 10)
        j = gc.judge([1, 2, 3, 10, 11], np.array([0, 0, 0, 1, 1], bool), t)
        self.assertEqual((j["caught"], j["missed"], j["false_alarms"]), (2, 0, 0))

    def test_a_useless_guard_flags_nothing(self):
        t = gc.pick_threshold([5, 4, 3, 2], [0, 0, 1, 1])  # the large ones have the LOW scores
        self.assertEqual(gc.judge([5, 4, 3, 2], np.array([0, 0, 1, 1], bool), t)["caught"], 0)

    def test_ties_go_to_fewer_flags(self):
        # flagging {3} or {2,3} both give J = 0.5 - 0 ... pick the higher threshold
        t = gc.pick_threshold([1, 2, 3, 4], [0, 1, 1, 0])
        self.assertGreaterEqual(t, 1.5)


class McNemarTest(unittest.TestCase):
    def test_counts_and_p(self):
        cand = [1, 1, 1, 1, 1, 0, 0]
        base = [0, 0, 0, 0, 0, 0, 1]
        b, c, p = gc.mcnemar_greater(np.array(cand, bool), np.array(base, bool))
        self.assertEqual((b, c), (5, 1))
        self.assertAlmostEqual(p, 7 / 64)  # P(X >= 5 | n = 6, 1/2)
        self.assertEqual(gc.mcnemar_greater(np.array([1], bool), np.array([1], bool))[2], 1.0)

    def test_extra_needed(self):
        self.assertEqual(gc.extra_needed(5, 0), 0)  # 1/32 < 0.05 already
        self.assertEqual(gc.extra_needed(0, 0), 5)


class PiecesTest(unittest.TestCase):
    def test_rear_cut_and_knn_and_holm(self):
        p = np.array([[-0.5, 0, 0], [2.0, 0, 0], [3.5, 0, 0]], np.float32)
        self.assertEqual(len(gc.rear(p)), 2)
        self.assertAlmostEqual(gc.knn_mean([4, 1, 3, 2], 2), 1.5)
        np.testing.assert_allclose(gc.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_z_scaler_uses_training_cars(self):
        m, s = gc.z_scaler([[0, 10], [2, 30]])
        np.testing.assert_allclose(m, [1, 20])
        np.testing.assert_allclose(s, [np.sqrt(2), np.sqrt(200)])


if __name__ == "__main__":
    unittest.main()
