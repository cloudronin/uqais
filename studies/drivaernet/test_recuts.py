"""Synthetic test of the parallel schedule against the registered serial calls."""
import json
import unittest

import numpy as np
from uqais import remit
import analysis
import recuts
from prepare import HERE, read_cases, parts


class TestRecuts(unittest.TestCase):
    def test_parallel_schedule(self):
        rng = np.random.default_rng(64004)
        c = remit.to_contract(json.loads((HERE/"reference.remit.json").read_text()),
                              example="drivaernet", contract="reference")
        coords, _ = analysis.run.readable(c)
        rows = [r for r in read_cases() if r["role"] in ("method", "audit")]
        for i, r in enumerate(rows):
            r.update(pos=i, err=float(rng.random() * (.012 if r["car_type"]=="F_D" else .025)),
                     cell=analysis.run.cell_of(r, coords, c))
        by_id = {r["id"]: r for r in rows}
        features = {label: rng.random((len(rows), k), dtype=np.float32)
                    for label, k in (("cart", 16), ("cart_type", 24))}
        roles = {r["id"]: r["role"] for r in rows}
        pool = [r for r in rows if r["role"] == "audit"]
        for n in (220, 440, 880):
            item = recuts.one_cut(n, 15, c, coords, by_id, roles, pool, features)
            subsets = {k: [by_id[x] for x in ids] for k, ids in parts(roles, n, 15).items()}
            for t, b in item["type_bounds"].items():
                self.assertEqual(b is None, n == 220)
            trees = {k: analysis.cart_routes(subsets["build"], x) for k, x in features.items()}
            for k in analysis.SWEEP:
                serial = analysis.measure(dict(c, tolerance=k/1000), coords, subsets, pool, trees)
                self.assertEqual(item["audit"][k], serial)
                self.assertLessEqual(item["judged"][k]["kept"], item["judged"][k]["table"])
                self.assertEqual(len(serial), 7)
                for route in serial.values():
                    self.assertEqual(route["total"]["n"], 600)
                    self.assertEqual(route["total"]["cfd"], sum(v["cfd"] for v in route["by_type"].values()))
