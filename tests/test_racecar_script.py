"""Work package H: the scripted car, its source log, the sampling plan and the batch runner.

The geometry tests need manifold3d, trimesh and scipy; they are skipped where those are not
installed (the package's own test run does not need them).
"""

import csv
import importlib.util
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

RACECAR = Path(__file__).resolve().parents[1] / "studies" / "racecar"
sys.path.insert(0, str(RACECAR))

HAVE_GEOM = all(importlib.util.find_spec(m) for m in ("manifold3d", "trimesh", "scipy", "numpy"))


def _source_ids_in_log():
    text = (RACECAR / "sources.md").read_text()
    return set(re.findall(r"^\| ((?:R|A1|D)-[0-9.]+) \|", text, flags=re.M))


class SourceLog(unittest.TestCase):
    """A dimension with no source is a bug (spec, cleanroom rule)."""

    def test_every_dimension_cites_a_logged_source(self):
        from carscript.dims import DIMS, PARAMS

        logged = _source_ids_in_log()
        for name, (_, sid) in DIMS.items():
            self.assertIn(sid, logged, f"dimension {name} cites {sid}, which is not in sources.md")
        for name, spec in PARAMS.items():
            self.assertIn(spec["source"], logged, f"parameter {name}")

    def test_every_dimension_the_geometry_reads_is_registered(self):
        from carscript.dims import DIMS

        src = (RACECAR / "carscript" / "geometry.py").read_text() + (RACECAR / "carscript" / "check.py").read_text()
        used = set(re.findall(r'dim\("([a-z0-9_]+)"\)', src))
        self.assertTrue(used)
        self.assertEqual(used - set(DIMS), set(), "geometry.py reads dimensions with no registry entry")

    def test_cfd_choices_are_logged(self):
        logged = _source_ids_in_log()
        for f in ("cfd/case.py", "cfd/run_case.py"):
            for sid in re.findall(r"\bD-[0-9]{2}\b", (RACECAR / f).read_text()):
                if sid.endswith("49"):
                    continue  # range end in a docstring ("D-40..D-49")
                self.assertIn(sid, logged, f"{f} cites {sid}")

    def test_no_other_partys_geometry_in_the_study(self):
        bad = [p for p in RACECAR.rglob("*") if p.suffix.lower() in (".stl", ".step", ".stp", ".iges", ".igs", ".obj")]
        self.assertEqual(bad, [], "geometry files must be generated, never committed or imported")


class SamplingPlan(unittest.TestCase):
    def setUp(self):
        with open(RACECAR / "design.csv") as f:
            self.rows = list(csv.DictReader(f))

    def test_counts_and_split(self):
        from collections import Counter

        c = Counter(r["split"] for r in self.rows)
        self.assertEqual(c, {"train": 192, "test_in": 48, "test_out": 40})
        self.assertEqual(len({r["case_id"] for r in self.rows}), 280)
        self.assertEqual(sorted(int(r["run_order"]) for r in self.rows), list(range(280)))

    def test_ranges_and_out_of_range_rule(self):
        from carscript.dims import PARAMS

        train_min_hf = min(float(r["front_ride_height"]) for r in self.rows if r["split"] != "test_out")
        for r in self.rows:
            for n, spec in PARAMS.items():
                v = float(r[n])
                if r["split"] == "test_out" and n == "front_ride_height":
                    lo, hi = spec["oor"]
                    self.assertTrue(lo <= v < hi, (r["case_id"], n, v))
                    self.assertLess(v, train_min_hf)
                else:
                    lo, hi = spec["train"]
                    self.assertTrue(lo <= v <= hi, (r["case_id"], n, v))

    @unittest.skipUnless(HAVE_GEOM, "scipy not installed")
    def test_committed_plan_is_reproducible(self):
        import design

        fresh = design.plan()
        for a, b in zip(fresh, self.rows):
            self.assertEqual(a["case_id"], b["case_id"])
            self.assertEqual(a["split"], b["split"])
            for n in design.NAMES:
                self.assertAlmostEqual(a[n], float(b[n]), places=2)


@unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
class Watertight(unittest.TestCase):
    """Gate H0.3 on a sample: nominal car plus the two extreme corners of the box."""

    def test_nominal_and_extremes(self):
        from carscript.check import check_one, corner_sets
        from carscript.dims import NOMINAL
        from carscript.geometry import build_car

        v0 = build_car(NOMINAL, half=True)["body"].volume()
        corners = list(corner_sets())
        for p in (NOMINAL, corners[0], corners[-1]):
            r = check_one(p, v0)
            self.assertTrue(r["pass"], (p, r["fails"]))

    def test_design_revision_b_is_watertight_and_follows_the_rules(self):
        import numpy as np

        import carscript.dims as dims
        from carscript.check import check_one, corner_sets
        from carscript.dims import dim
        from carscript.geometry import build_car

        old = dims.SHAPE_REVISION
        try:
            dims.SHAPE_REVISION = "B"
            body = build_car(dims.NOMINAL, half=True)["body"]
            corners = list(corner_sets())
            for p in (dims.NOMINAL, corners[0], corners[-1]):
                r = check_one(p, body.volume())
                self.assertTrue(r["pass"], (p, r["fails"]))
            # Art. 12.4.1: the principal roll structure reaches Z=968 at XC=35 (XF=1865);
            # A1-9.1: nothing above Z=970. Body frame: undo the nominal ride height and rake.
            st = dim("airbox_stations")
            tops = {x: zt for x, _, _, zt in st}
            self.assertGreaterEqual(max(z for x, z in tops.items() if 1830 <= x <= 2130), 968)
            self.assertLessEqual(max(tops.values()), 970)
            # Art. 12.5.2: the helmet's rearmost point lies between XC=-50 and XC=-125
            x, z, ax, ay, az = dim("helmet")
            xc_rear = x + ax - dim("cc_from_aa")   # XA=XF here (D-01), C-C at XA=1830
            self.assertTrue(-125 <= xc_rear <= -50, xc_rear)
            # Art. 3.14.1(e): no fairing dimension over 100 mm, 150 mm for the driveshaft fairing
            for key in ("susp_front", "susp_rear"):
                for name, _, _, chord, thick in dim(key):
                    limit = 150 if "driveshaft" in name else 100
                    self.assertLessEqual(max(chord, thick), limit, name)
                self.assertEqual(len(dim(key)), 6)   # Art. 10.3.2
            v = np.asarray(body.to_mesh().vert_properties)[:, :3]
            self.assertGreater(v[:, 2].max(), 0.968)
            # Art. 3.5.2: at most four fences a side, each within 4 mm of its virtual surface,
            # plan angle to X at most 50 degrees
            self.assertLessEqual(len(dim("floor_fences")), 4)
            self.assertLessEqual(dim("floor_fence_thickness"), 8.0)
            for _, _, _, a0, a1 in dim("floor_fences"):
                self.assertLessEqual(max(a0, a1), 40.0)
            # Art. 3.5.3(c): floor-edge wing section area at most 2000 mm^2 (NACA 00xx area ~0.685 t c^2)
            chord, tc, ang, zc, _ = dim("floor_edge_wing")
            self.assertLessEqual(0.685 * tc * chord**2, 2000.0)
            # A1-8.2: RV-FLOOR-EDGE reaches Z=75 (body frame)
            top = zc + 0.5 * chord * math.sin(math.radians(ang)) + 0.5 * tc * chord
            self.assertLessEqual(top, 75.0)
        finally:
            dims.SHAPE_REVISION = old

    def test_out_of_declared_range_is_refused(self):
        from carscript.dims import NOMINAL
        from carscript.geometry import build_car

        with self.assertRaises(ValueError):
            build_car({**NOMINAL, "front_ride_height": 5.0})

    def test_ride_height_moves_the_body_not_the_wheels(self):
        from carscript.dims import NOMINAL
        from carscript.geometry import build_car

        low = build_car({**NOMINAL, "front_ride_height": 25.0, "rear_ride_height": 60.0})
        high = build_car({**NOMINAL, "front_ride_height": 55.0, "rear_ride_height": 130.0})
        self.assertGreater(high["body"].bounding_box()[2], low["body"].bounding_box()[2])
        self.assertEqual(high["wheel_front"].bounding_box(), low["wheel_front"].bounding_box())


class BatchRunner(unittest.TestCase):
    """Resume without redoing finished cases; one log line per case; disk guard."""

    def _fake_run_case(self, calls):
        def run(cid, params, h0, runs_root, data_root, end_iter):
            calls.append(cid)
            out = Path(data_root) / cid
            out.mkdir(parents=True, exist_ok=True)
            s = {"case_id": cid, "kept_files_verified": True, "wall_s": 3600.0, "cells": 1000,
                 "finished_utc": "2026-12-06T00:00:00Z",
                 "forces": {"all": {"downforce_N": 3000.0, "drag_N": 1500.0, "CLA_m2": 2.0, "CDA_m2": 1.0}},
                 "checks": {"all_pass": True}}
            (out / "summary.json").write_text(json.dumps(s))
            return s
        return run

    def _design(self, d, n=4):
        p = Path(d) / "design.csv"
        with open(p, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run_order", "case_id", "split", "front_ride_height", "rear_ride_height",
                        "fw_flap_angle", "rw_flap_angle", "diffuser_exit_height"])
            for i in range(n):
                w.writerow([i, f"c{i:03d}", "train", 40, 95, 22, 35, 215])
        return p

    def test_resume_skips_finished_cases_and_logs_one_line_each(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d)
            calls = []
            args = ["--root", d, "--design", str(design), "--h0", "0.32", "--iters", "10"]
            self.assertEqual(batch.main(args + ["--max-cases", "2"], run_case=self._fake_run_case(calls)), 0)
            self.assertEqual(calls, ["c000", "c001"])
            # "restart": a fresh process sees two finished cases and does only the rest
            self.assertEqual(batch.main(args, run_case=self._fake_run_case(calls)), 0)
            self.assertEqual(calls, ["c000", "c001", "c002", "c003"])
            lines = [ln for ln in (Path(d) / "batch.log").read_text().splitlines() if not ln.startswith("#")]
            self.assertEqual(len(lines), 4)
            self.assertTrue(all(" ok " in ln for ln in lines))

    def test_disk_guard_pauses_before_a_case(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d, 2)
            calls = []
            old = batch.MIN_FREE_GB
            batch.MIN_FREE_GB = 1e9  # any real disk is "too full"
            try:
                batch.main(["--root", d, "--design", str(design), "--h0", "0.32", "--iters", "10"],
                           run_case=self._fake_run_case(calls))
            finally:
                batch.MIN_FREE_GB = old
            self.assertEqual(calls, [])
            self.assertTrue((Path(d) / "PAUSED").exists())
            self.assertIn("PAUSED", (Path(d) / "batch.log").read_text())

    def test_first_case_failing_checks_pauses_the_batch(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d, 3)
            calls = []

            def bad(*a, **k):
                s = self._fake_run_case(calls)(*a, **k)
                s["checks"] = {"all_pass": False, "downforce_points_down": False}
                return s

            batch.main(["--root", d, "--design", str(design), "--h0", "0.32", "--iters", "10"], run_case=bad)
            self.assertEqual(calls, ["c000"])
            self.assertTrue((Path(d) / "PAUSED").exists())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_GEOM, "numpy / scipy not installed")
class MeshStudyMaths(unittest.TestCase):
    def test_richardson_recovers_order_and_limit(self):
        from cfd.mesh_study import richardson

        hs = [0.40, 0.32, 0.25]
        cells = [h**-3 for h in hs]
        f = [100.0 + 30.0 * h**2 for h in hs]
        r = richardson(f, cells)
        self.assertAlmostEqual(r["observed_order"], 2.0, places=4)
        self.assertAlmostEqual(r["extrapolated"], 100.0, places=4)

    def test_richardson_refuses_oscillating_values(self):
        from cfd.mesh_study import richardson

        self.assertIsNone(richardson([100.0, 102.0, 101.0], [1.0, 2.0, 4.0]))
