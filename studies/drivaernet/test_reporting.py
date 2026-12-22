"""Checks of the supplementary tables and the CART feature sets."""
import json
import unittest

import numpy as np

from analysis import cart_routes, run
from cart_checks import matrices
from prepare import DIMS, TRAITS, parts
from recuts import load_study
from report import DATA, paired, referrals, verify


class Reporting(unittest.TestCase):
    def test_means_include_all_cfd_cuts(self):
        stats = referrals([600, 600, 300])
        self.assertEqual(stats["cuts_keeping_any"], 1)
        self.assertEqual(stats["fraction_keeping_any"], 1/3)
        self.assertEqual(stats["mean_cfd_share"], 5/6)
        self.assertEqual(stats["median_cfd_share"], 1)
        self.assertEqual(paired([0, 300, 300, 600], [600, 400, 300, 400]),
                         {"fewer": 2, "tied": 1, "more": 1})
        with self.assertRaises(ValueError):
            paired([600, 300], [600])

    def test_ledger_replay(self):
        data = json.loads((DATA/"results.json").read_text())
        supplement = json.loads((DATA/"referrals.json").read_text())
        self.assertEqual(json.loads(json.dumps(verify(data))), supplement)
        self.assertEqual(set(supplement["scales"]), {"220", "440", "880"})
        for sweep in supplement["scales"].values():
            self.assertEqual(set(sweep), {"5", "10", "15", "20", "30"})
            for stats in sweep.values():
                counts = stats["fill_vs_box_95"]
                self.assertEqual(sum(counts[k] for k in ("fewer", "tied", "more")), 500)
                self.assertAlmostEqual(counts["relative_mean_saving"],
                    1 - stats["fill"]["mean_cfd_share"]/stats["box_95"]["mean_cfd_share"])
        checks = supplement["primary_checks"]
        self.assertEqual(sum(r["cuts"] for r in checks["fill_confidence"]), 500)
        for row in checks["fill_confidence"]:
            self.assertEqual(row["confidence"], run.route_bound.split_confidence(.95, 2, row["pieces"]))
            self.assertEqual(row["minimum_bound_cases"], run.route_bound.cases_needed(.90, row["confidence"]))

    def test_size_trees_against_stock_cart(self):
        # Reference column-based implementation. No point files or network needed.
        _, rows, contract, _ = load_study(DATA)
        samples = {r["id"]: np.full((2, 3), r["pos"], dtype=np.float32) for r in rows}
        size, size_type, points_type = matrices(rows, samples)
        self.assertEqual(size.shape, (len(rows), 3))
        np.testing.assert_array_equal(size_type[:, 3:], points_type[:, 6:])
        levels = [(k, v) for k in TRAITS for v in sorted({r[k] for r in rows})]
        for r in rows:
            for k, v in levels:
                r[k+"_"+v] = int(r[k] == v)
        roles = {r["id"]: r["role"] for r in rows}
        by_id = {r["id"]: r for r in rows}
        for cut in (1, 17, 500):
            build = [by_id[x] for x in parts(roles, 880, cut)["build"]]
            tol = contract["tolerance"]
            for x, columns in ((size, list(DIMS)), (size_type, list(DIMS)+[k+"_"+v for k,v in levels])):
                self.assertEqual(cart_routes(build, x)(tol)(rows), run.cart_router(build, columns, tol)(rows))
