import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "studies" / "drivaerml"))
import surface_error  # noqa: E402


class RelL2(unittest.TestCase):
    def test_exact_prediction_is_zero(self):
        t = np.array([1.0, -2.0, 3.0])
        self.assertEqual(surface_error.rel_l2(t.copy(), t), 0.0)

    def test_double_is_one(self):
        t = np.array([1.0, -2.0, 3.0])
        self.assertAlmostEqual(surface_error.rel_l2(2 * t, t), 1.0)

    def test_vector_sums_all_components(self):
        t = np.array([[3.0, 4.0, 0.0], [0.0, 0.0, 0.0]])
        p = np.array([[3.0, 4.0, 0.0], [0.0, 0.0, 5.0]])
        self.assertAlmostEqual(surface_error.rel_l2(p, t), 1.0)

    def test_area_weighting(self):
        t = np.array([1.0, 1.0])
        p = np.array([1.0, 2.0])
        self.assertAlmostEqual(surface_error.rel_l2(p, t), np.sqrt(1 / 2))
        self.assertAlmostEqual(surface_error.rel_l2(p, t, np.array([3.0, 1.0])), np.sqrt(1 / 4))


if __name__ == "__main__":
    unittest.main()
