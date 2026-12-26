"""Work package H: the scripted car, its source log, the sampling plan and the batch runner.

The geometry tests need manifold3d, trimesh and scipy; they are skipped where those are not
installed (the package's own test run does not need them).
"""

import csv
import importlib.util
import json
import os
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

    def test_committed_reserve_is_reproducible_and_in_its_pools(self):
        import design

        with open(RACECAR / "reserve.csv") as f:
            committed = list(csv.DictReader(f))
        fresh = design.reserve()
        self.assertEqual(len(committed), design.N_RES_IN + design.N_RES_OUT)
        for a, b in zip(fresh, committed):
            self.assertEqual((a["case_id"], a["pool"]), (b["case_id"], b["pool"]))
            for n in design.NAMES:
                self.assertAlmostEqual(a[n], float(b[n]), places=2)
            frh = float(b["front_ride_height"])
            lo, hi = design.PARAMS["front_ride_height"]["train" if b["pool"] == "in" else "oor"]
            self.assertTrue(lo <= frh <= hi)
        plan_ids = {r["case_id"] for r in design.plan()}
        self.assertFalse(plan_ids & {r["case_id"] for r in committed})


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

    def test_revision_c_opens_the_tunnel_mouths(self):
        # D-66: up to revision B the skirt crossed every tunnel mouth along the swept leading
        # edge; from revision C a line along X through the tunnel meets no solid there
        import carscript.dims as dims
        from carscript.geometry import build_car
        from manifold3d import Manifold

        old = dims.SHAPE_REVISION
        try:
            hits = {}
            for rev in ("B", "C"):
                dims.SHAPE_REVISION = rev
                body = build_car(dims.NOMINAL, half=True)["body"]
                # CFD frame, metres: Z = 0.07 is above the reference plane and below the roof
                probe = Manifold.cube([0.8, 0.004, 0.004]).translate([0.5, 0.448, 0.068])
                hits[rev] = len((body ^ probe).decompose())
            self.assertGreater(hits["B"], 0)
            self.assertEqual(hits["C"], 0)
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


@unittest.skipUnless(HAVE_GEOM, "numpy / scipy not installed")
class MeshGate(unittest.TestCase):
    """Preflight stage 2 reads snappyHexMesh and checkMesh logs; rejects only a broken mesh."""

    CHECK = """    cells:            1785058
Checking patch topology for multiply connected surfaces...
                   Patch    Faces   Points  Surface topology
                    body   258921   272682  ok (non-closed singly connected)
             wheel_front     6736     8101  ok (non-closed singly connected)
              wheel_rear     8293     9753  ok (non-closed singly connected)
    Number of regions: 1 (OK).
    Mesh non-orthogonality Max: 64.98813 average: 8.2254821
 ***Max skewness = 5.1774948, 1 highly skew faces detected which may impair the quality of the results
"""
    SNAPPY = "Extruding 900 out of 1000 faces (90%)\nExtruding 950 out of 1000 faces (95%)\nFinished meshing without any errors\n"

    def _gate(self, check, snappy):
        from carscript.preflight import stage2

        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "log.checkMesh").write_text(check)
            (Path(d) / "log.snappyHexMesh").write_text(snappy)
            return stage2(Path(d))

    def test_a_good_mesh_passes_with_a_warning_for_one_skewed_face(self):
        g = self._gate(self.CHECK, self.SNAPPY)
        self.assertEqual(g["reject"], [])
        self.assertEqual(g["values"]["cells"], 1785058)
        self.assertEqual(g["values"]["ground_layer_cover_pct"], 95.0)
        self.assertTrue(any(w.startswith("S3") for w in g["warn"]))

    def test_broken_meshes_are_rejected(self):
        bad = self.CHECK.replace(" ***Max skewness", " ***Zero or negative cell volume detected.\n ***Max skewness")
        self.assertTrue(any(r.startswith("S2") for r in self._gate(bad, self.SNAPPY)["reject"]))
        self.assertTrue(any(r.startswith("S1") for r in self._gate(self.CHECK, "aborted")["reject"]))
        lost = self.CHECK.replace("wheel_rear     8293", "wheel_rear        0")
        self.assertTrue(any(r.startswith("S4") for r in self._gate(lost, self.SNAPPY)["reject"]))
        from carscript.preflight import MEM_LIMIT_MB, MEM_MEASURED

        cells, mb = max(MEM_MEASURED)[:2]          # the largest measured mesh sets the rate above it
        over = int(MEM_LIMIT_MB / mb * cells) + 1000
        big = self.CHECK.replace("1785058", str(over))
        self.assertTrue(any(r.startswith("S5") for r in self._gate(big, self.SNAPPY)["reject"]))

    def test_the_measured_fine_mesh_is_not_rejected_for_memory(self):
        """The base car's 0.25 m mesh ran in 4776 MB (D-109). At 1900 MB per million cells the gate put it at
        7145 MB and rejected it."""
        g = self._gate(self.CHECK.replace("1785058", "3760345"), self.SNAPPY)
        self.assertEqual(g["reject"], [])
        self.assertEqual(g["values"]["mem_estimate_MB"], 4776)
        self.assertEqual(g["values"]["mem_estimate_basis"], "inside the measured range")
        g = self._gate(self.CHECK.replace("1785058", "3900000"), self.SNAPPY)   # a variant a little larger
        self.assertEqual(g["reject"], [])
        self.assertEqual(g["values"]["mem_estimate_basis"], "above the largest measured mesh")

    def test_memory_estimate_is_never_under_a_measured_run(self):
        from carscript.preflight import MEM_MEASURED, _mem_envelope, mem_estimate

        for cells, mb, run in MEM_MEASURED:
            self.assertGreaterEqual(mem_estimate(cells)[0], mb - 1e-6, run)
        for cells, mb in _mem_envelope():                       # and it equals the highest ones
            self.assertAlmostEqual(mem_estimate(cells)[0], mb, places=6)

    def test_memory_estimate_outside_the_measured_range(self):
        from carscript.preflight import MEM_MEASURED, mem_estimate

        lo, hi = min(MEM_MEASURED), max(MEM_MEASURED)
        est, basis = mem_estimate(2 * hi[0])                    # in proportion to the largest measured run
        self.assertAlmostEqual(est, 2 * hi[1], places=6)
        self.assertEqual(basis, "above the largest measured mesh")
        est, basis = mem_estimate(lo[0] // 2)                   # not below the smallest measured run's value
        self.assertEqual((est, basis), (lo[1], "below the smallest measured mesh"))

    def test_memory_estimate_follows_the_measured_rows_alone(self):
        """No rate is fixed in the code: a new measured run changes the estimate."""
        from carscript.preflight import MEM_MEASURED, mem_estimate

        cells, mb = max(MEM_MEASURED)[:2]
        more = MEM_MEASURED + ((cells, mb + 500.0, "a heavier run on the same mesh"), (2 * cells, 7000.0, "a larger mesh"))
        self.assertAlmostEqual(mem_estimate(cells, more)[0], mb + 500.0, places=6)
        self.assertAlmostEqual(mem_estimate(2 * cells, more)[0], 7000.0, places=6)
        self.assertEqual(mem_estimate(2 * cells, more)[1], "inside the measured range")
        self.assertAlmostEqual(mem_estimate(4 * cells, more)[0], 14000.0, places=6)

    def test_every_measured_memory_run_is_in_the_source_log(self):
        from carscript.preflight import MEM_MEASURED

        row = next(ln for ln in (RACECAR / "sources.md").read_text().splitlines() if ln.startswith("| D-109 |"))
        for cells, mb, run in MEM_MEASURED:
            self.assertIn(f"{cells:,}", row, run)
            self.assertIn(f"{mb:.0f} MB", row, run)


def _PASS(params, h0):
    return {"reject": [], "warn": [], "values": {}}


class _OldWing:
    """The D-99/D-100 wing (fw391 off): for the tests of those decisions, which D-103 replaced."""

    def __enter__(self):
        from carscript import dims as D
        self._old = D.DIMS["fw391"]
        D.DIMS["fw391"] = (False, "D-103")

    def __exit__(self, *exc):
        from carscript import dims as D
        D.DIMS["fw391"] = self._old


@unittest.skipUnless(HAVE_GEOM, "numpy / scipy not installed")
class AverageRule(unittest.TestCase):
    """D-105: a case is judged by its average, and runs on (to a cap) while that is not known well enough."""

    def _history(self, end, amplitude=0.0, slope=0.0, down=1300.0, seed=0):
        """Whole-car forces: each block of 250 iterations sits a random step off the mean."""
        import numpy as np

        it = np.arange(1, end + 1.0)
        steps = np.random.default_rng(seed).normal(0, 1, 40)[((it - 1) // 250).astype(int)]
        f = np.zeros((end, 3))
        f[:, 0] = 1700.0
        f[:, 2] = -(down + amplitude * steps + slope * it)
        return it, f

    def test_error_bar_trend_and_length(self):
        import numpy as np

        from cfd.average import judge

        quiet = judge(*self._history(2500, amplitude=20), 50.0)
        self.assertTrue(quiet["passes"])
        self.assertEqual((quiet["window"], quiet["blocks"]), ([1001, 2500], 6))
        noisy = judge(*self._history(2500, amplitude=200), 50.0)["downforce"]
        self.assertFalse(noisy["se_ok"] or noisy["passes"])
        trend = judge(*self._history(2500, amplitude=1, slope=0.03), 50.0)["downforce"]
        self.assertTrue(trend["se_ok"])
        self.assertFalse(trend["no_trend"] or trend["passes"])
        self.assertTrue(judge(*self._history(1999), 50.0)["too_short"])
        self.assertFalse(judge(*self._history(1999), 50.0)["passes"])
        # by hand: block means 1..6 N times 60, so SE = 60 * sqrt(3.5 / 6)
        it = np.arange(1, 2501.0)
        f = np.zeros((2500, 3))
        f[1000:, 2] = -60 * np.repeat(np.arange(1, 7), 250)
        d = judge(it, f, 50.0)["downforce"]
        self.assertAlmostEqual(d["mean_N"], 210.0)
        self.assertAlmostEqual(d["se_N"], 60 * (3.5 / 6) ** 0.5)
        self.assertAlmostEqual(d["ci95_m2"], 2.5706 * d["se_N"] / 1500, places=5)
        self.assertAlmostEqual(d["halves_change_N"], 180.0)
        self.assertAlmostEqual(d["halves_allowed_N"], 2.7764 * 60 * (2 / 3) ** 0.5, places=2)

    def test_the_limit_is_an_area_so_it_follows_the_speed(self):
        from cfd.average import judge

        it, f = self._history(2500, amplitude=40)
        self.assertTrue(judge(it, f, 50.0)["downforce"]["se_ok"])
        self.assertFalse(judge(it, f, 25.0)["downforce"]["se_ok"])     # the same newtons are 4 times the area

    def test_the_reported_forces_are_the_window_mean(self):
        from cfd.run_case import summarise_forces

        it, f = self._history(2500, amplitude=100)
        f[:1000, 2] = 1e6                                                # start-up, never averaged
        r = summarise_forces(it, f, 50.0)
        self.assertEqual((r["averaged_over"], r["scatter_over_last"], r["iterations"]), (1500, 500, 2500))
        self.assertAlmostEqual(r["downforce_N"], -f[1000:, 2].mean())
        self.assertEqual(summarise_forces(it[:900], f[:900], 50.0)["averaged_over"], 500)

    def _run(self, d, amplitude, max_iter, fail_at=None, avg_fields=False, restarts=False):
        """run_case with the solver, mesh and field files stood in for; returns (summary, phases run).
        restarts: the stand-in solver starts its field averages afresh at every continuation."""
        import types
        from unittest import mock

        import numpy as np

        from cfd import run_case as rc

        phases, avg = [], {}
        it, f = self._history(9000, amplitude=amplitude)

        def write(case, *a, end_iter, field_avg_start=None, **k):
            avg["start"] = field_avg_start
            (case / "system").mkdir(parents=True)
            (case / "system" / "controlDict").write_text(f"endTime         {end_iter};\nwriteInterval   {end_iter};\n")
            return {}

        def popen(cmd, cwd, **k):
            phase = cmd[2].split()[1:]
            phases.append(" ".join(phase))
            code = 0
            if phase[0] != "mesh":
                end = int((cwd / "system" / "controlDict").read_text().split()[1].rstrip(";"))
                start = 0 if phase[0] == "solve" else end - 500
                if phase[0] == "continue":
                    self.assertEqual(int(phase[1]), end)
                    code = 1 if end == fail_at else 0
                for name in ("forcesAll", "forcesBody", "forcesWheels"):
                    for file in ("force.dat", "moment.dat"):
                        p = cwd / "postProcessing" / name / str(start) / file
                        p.parent.mkdir(parents=True, exist_ok=True)
                        np.savetxt(p, np.column_stack([it, f / 2])[start:end])
                if avg["start"] is not None:
                    n = end - (start if restarts and start else avg["start"] - 1)
                    p = cwd / "processor0" / str(end) / "uniform" / "functionObjects" / "functionObjectProperties"
                    p.parent.mkdir(parents=True)
                    p.write_text(self._averages(n))
                p = cwd / "postProcessing" / "residuals" / str(start) / "solverInfo.dat"
                p.parent.mkdir(parents=True)
                p.write_text(f"# Time p_initial\n{end} {end / 1e6}\n")
                with open(cwd / "stages.txt", "a") as s:
                    s.write(f"{start} solve_start\n{end} solve_end\n")
            return types.SimpleNamespace(communicate=lambda: ("", None), returncode=code, pid=0)

        stand_ins = {"write_case": write, "geometry_hash": lambda c: "x", "n_cells": lambda c: 1_000_000,
                     "wheel_contact": lambda c: {"front_contact_ux": 50.0, "rear_contact_ux": 50.0},
                     "save_dataset": lambda case, out, *a: out.mkdir(parents=True), "verify_saved": lambda out: True}
        with mock.patch.multiple(rc, **stand_ins), \
                mock.patch.object(rc, "subprocess", mock.Mock(Popen=popen, run=mock.Mock(return_value=mock.Mock(stdout="")))):
            s = rc.run_case("c", {}, 0.32, Path(d) / "runs", Path(d) / "dataset", mesh_gate=False, max_iter=max_iter,
                            avg_fields=avg_fields)
        return s, phases

    @staticmethod
    def _averages(n):
        """The state OpenFOAM v2606 keeps for the averages, in its own layout (from a finished case)."""
        items = "".join(f"    {k}\n    {{\n        totalIter       {n};\n        totalTime       {n};\n    }}\n"
                        for k in ("p", "U", "pTotal", "wallShearStress"))
        return f"fieldAverage1\n{{\n{items}}}\n\nsurfacesOut\n{{\n    p\n    {{\n        file            \"x.vtk\";\n    }}\n}}\n"

    def test_a_case_that_passes_stops_at_the_normal_length(self):
        with tempfile.TemporaryDirectory() as d:
            s, phases = self._run(d, amplitude=20, max_iter=9000)
        self.assertEqual(phases, ["mesh", "solve"])
        self.assertTrue(s["average"]["passes"] and s["checks"]["converged_forces"])
        self.assertEqual((s["forces"]["all"]["iterations"], s["end_iter"], s["max_iter"]), (2500, 2500, 9000))

    def test_a_case_that_misses_runs_on_until_it_passes(self):
        from cfd.average import judge

        with tempfile.TemporaryDirectory() as d:
            s, phases = self._run(d, amplitude=100, max_iter=9000)
        end = s["forces"]["all"]["iterations"]
        self.assertTrue(2500 < end < 9000)
        self.assertEqual(phases, ["mesh", "solve"] + [f"continue {n}" for n in range(3000, end + 1, 500)])
        it, f = self._history(9000, amplitude=100)
        for n in range(2500, end, 500):
            self.assertFalse(judge(it[:n], f[:n], 50.0)["passes"])
        # every part of the summary covers the whole run, not only its last piece
        self.assertEqual(s["average"], judge(it[:end], f[:end], 50.0))
        self.assertAlmostEqual(s["forces"]["all"]["downforce_N"], s["average"]["downforce"]["mean_N"])
        self.assertAlmostEqual(s["balance"]["downforce_front_N"] + s["balance"]["downforce_rear_N"],
                               s["average"]["downforce"]["mean_N"])
        self.assertEqual((s["stage_s"]["solve_s"], s["solve_s_per_iter"]), (end, 1.0))
        self.assertEqual(s["residuals"]["p"], end / 1e6)                  # the last piece's, as before

    def test_the_cap_and_the_fixed_length(self):
        with tempfile.TemporaryDirectory() as d:
            s, phases = self._run(d, amplitude=2000, max_iter=9000)
        self.assertEqual((phases[-1], len(phases)), ("continue 9000", 15))
        self.assertFalse(s["average"]["passes"] or s["checks"]["converged_forces"])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self._run(d, amplitude=2000, max_iter=None)[1], ["mesh", "solve"])

    def test_a_continuation_that_crashes_is_a_failed_run(self):
        with tempfile.TemporaryDirectory() as d:
            s, phases = self._run(d, amplitude=2000, max_iter=9000, fail_at=3500)
            self.assertTrue((Path(d) / "dataset" / "c" / "failed.json").exists())
        self.assertEqual(phases[-1], "continue 3500")
        self.assertFalse(s["kept_files_verified"])

    def test_field_averages_cover_the_iterations_the_forces_do(self):
        for amplitude, longer in ((20, False), (100, True)):
            with tempfile.TemporaryDirectory() as d:
                s, phases = self._run(d, amplitude=amplitude, max_iter=9000, avg_fields=True)
            self.assertEqual(any(p.startswith("continue") for p in phases), longer)
            fa = s["field_average"]
            self.assertEqual(fa["window"], s["average"]["window"])
            self.assertEqual(set(fa["iterations"].values()), {s["forces"]["all"]["averaged_over"]})
            self.assertTrue(fa["complete"] and s["checks"]["field_average_complete"])
            self.assertEqual(s["field_avg_start"], 1001)
        with tempfile.TemporaryDirectory() as d:                          # off: as before
            s, _ = self._run(d, amplitude=20, max_iter=9000)
        self.assertIsNone(s["field_avg_start"])
        self.assertFalse("field_average" in s or "field_average_complete" in s["checks"])

    def test_field_averages_that_restarted_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            s, _ = self._run(d, amplitude=100, max_iter=9000, avg_fields=True, restarts=True)
        self.assertEqual(set(s["field_average"]["iterations"].values()), {500})
        self.assertFalse(s["field_average"]["complete"] or s["checks"]["field_average_complete"] or s["checks"]["all_pass"])

    def test_missing_field_averages_are_not_complete(self):
        from cfd.run_case import field_average

        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(field_average(Path(d), 1001, 2500)["complete"])
            p = Path(d) / "processor0/2500/uniform/functionObjects/functionObjectProperties"
            p.parent.mkdir(parents=True)
            p.write_text(self._averages(1500).replace("wallShearStress", "other"))
            self.assertFalse(field_average(Path(d), 1001, 2500)["complete"])
            p.unlink()                                                    # the openfoam.org line keeps its own file
            (Path(d) / "processor0/2500/uniform/fieldAverage1Properties").write_text(
                "".join(f"{k}\n{{\n    totalIter       1500;\n    totalTime       1500;\n}}\n\n" for k in ("p", "U", "pTotal", "wallShearStress")))
            fa = field_average(Path(d), 1001, 2500)
            self.assertEqual((fa["complete"], fa["iterations"]["wallShearStress"]), (True, 1500))
            self.assertFalse(field_average(Path(d), 1, 2500)["complete"])

    def test_other_field_windows_are_refused(self):
        from unittest import mock

        from cfd import case as C

        for start, max_iter in ((1500, 9000), (2500, None)):              # not the forces' window; nothing left to average
            with tempfile.TemporaryDirectory() as d, mock.patch.object(C, "FIELD_AVG_START", start), \
                    self.assertRaises(ValueError):
                self._run(d, amplitude=20, max_iter=max_iter)


@unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh / scipy not installed")
class TwoOpenFoamLines(unittest.TestCase):
    """D-106: one case, written and read for the openfoam.com line and for the openfoam.org line.
    No version of either line is fixed; a run records the one it used."""

    def _write(self, d, line, **k):
        from unittest import mock

        from cfd import case as C

        with mock.patch.object(C, "write_geometry", lambda case, params, parts=None: {n: None for n in C.SURF_LEVELS}):
            meta = C.write_case(Path(d) / line, {}, 0.32, line=line, **k)
        return Path(d) / line, meta

    def test_the_default_line_is_the_one_the_results_ran_on(self):
        from cfd import case as C

        self.assertEqual(C.LINE, "opencfd")
        with tempfile.TemporaryDirectory() as d:
            case, meta = self._write(d, "opencfd")
            self.assertEqual(meta["openfoam_line"], "opencfd")
            self.assertIn("application     simpleFoam;", (case / "system/controlDict").read_text())
            for f in ("constant/transportProperties", "constant/turbulenceProperties", "system/surfaceFeatureExtractDict"):
                self.assertTrue((case / f).exists(), f)
            with self.assertRaises(ValueError):
                C.write_case(Path(d) / "x", {}, 0.32, line="v12")

    def test_version_12_gets_its_own_words_and_the_same_setup(self):
        with tempfile.TemporaryDirectory() as d:
            a, _ = self._write(d, "opencfd")
            b, meta = self._write(d, "foundation")
            self.assertEqual(meta["openfoam_line"], "foundation")
            cd = (b / "system/controlDict").read_text()
            self.assertIn("application     foamRun;", cd)
            self.assertIn("solver          incompressibleFluid;", cd)
            for word in ("solverInfo", "mode total", "cuttingPlane", "bounds"):   # v2606's words only
                self.assertNotIn(word, cd)
            for word in ("type residuals;", "calcTotal yes;", "type cutPlane; planeType pointAndNormal;",
                         'libs ("libforces.so")'):
                self.assertIn(word, cd)
            for f in ("constant/physicalProperties", "constant/momentumTransport", "system/surfaceFeaturesDict"):
                self.assertTrue((b / f).exists(), f)
            for f in ("constant/transportProperties", "constant/turbulenceProperties", "system/surfaceFeatureExtractDict"):
                self.assertFalse((b / f).exists(), f)
            self.assertIn("caseDicts/mesh/generation/meshQualityDict", (b / "system/snappyHexMeshDict").read_text())
            run = (b / "Allrun").read_text()
            self.assertIn("potentialFoam -parallel -writePhi", run)
            self.assertIn("foamRun -parallel > log.foamRun 2>&1", run)
            self.assertIn("surfaceFeatures > log.surfaceFeatures", run)
            self.assertNotIn("simpleFoam", run)
            # the numerics, the mesh blocks and every boundary condition are word for word the same
            same = ["system/fvSchemes", "system/fvSolution", "system/blockMeshDict", "system/decomposeParDict"] + \
                   [f"0.orig/{n}" for n in ("U", "p", "k", "omega", "nut")]
            for f in same:
                self.assertEqual((a / f).read_bytes(), (b / f).read_bytes(), f)
            # the mesher's dictionary differs only in how a surface names its file (version 12 stops
            # without `file`: measured), in how a refinement box gives its level (`level N`: read by
            # versions 12, 13 and 14) and in where the quality defaults live
            from cfd import case as C

            snap = [(x / "system/snappyHexMeshDict").read_text().splitlines() for x in (a, b)]
            self.assertEqual(len(snap[0]), len(snap[1]))
            changed = [(x.strip(), y.strip()) for x, y in zip(*snap) if x != y]
            self.assertEqual(len(changed), len(C.SURF_LEVELS) + len(C.BOXES) + 1)
            for name, (x, y) in zip(C.SURF_LEVELS, changed):
                self.assertEqual(x, f"{name}.stl {{ type triSurfaceMesh; name {name}; }}")
                self.assertEqual(y, f'{name} {{ type triSurfaceMesh; file "{name}.stl"; }}')
            for (name, lv, _, _), (x, y) in zip(C.BOXES, changed[len(C.SURF_LEVELS):-1]):
                self.assertEqual(x, f"{name} {{ mode inside; levels ((1e15 {lv})); }}")
                self.assertEqual(y, f"{name} {{ mode inside; level {lv}; }}")
            self.assertIn("meshQualityDict", changed[-1][0])
            # the same objects under the same names, so the kept files have the same layout
            names = lambda text: re.findall(r"^    (\w+)\n    \{", text, flags=re.M)
            self.assertEqual(names((a / "system/controlDict").read_text()), names(cd))

    def test_field_averages_start_and_carry_on_in_each_lines_words(self):
        """The openfoam.org line reads startTime; with timeStart it would average from iteration 1 (read in 12, 13, 14)."""
        with tempfile.TemporaryDirectory() as d:
            for line, start in (("opencfd", "timeStart"), ("foundation", "startTime")):
                self.assertNotIn("Mean", (self._write(d, line)[0] / "system/controlDict").read_text().replace("prime2Mean", ""))
                cd = (self._write(d, line, field_avg_start=1001)[0] / "system/controlDict").read_text()
                block = cd[cd.index("    fieldAverage1"):cd.index("    surfacesOut")]
                self.assertIn(f"{start} 1001;", block)
                self.assertNotIn({"timeStart": "startTime", "startTime": "timeStart"}[start], block)
                self.assertIn("restartOnRestart false;", block)
                self.assertIn("fields (p wallShearStress yPlus pTotal U pMean wallShearStressMean pTotalMean UMean);", cd)

    def test_the_cut_planes_are_the_same_three(self):
        """v2606 cuts each plane to a box in the solver; version 12 cannot, so the reader crops to the same box."""
        from cfd import case as C

        with tempfile.TemporaryDirectory() as d:
            a, _ = self._write(d, "opencfd")
            text = (a / "system/controlDict").read_text()
            for name, (pt, nm, (lo, hi)) in C.PLANES.items():
                vec = lambda v: "(" + " ".join(str(x) for x in v) + ")"
                self.assertIn(f"{name} {{ type cuttingPlane; point {vec(pt)}; normal {vec(nm)};", text)
                self.assertIn(f"bounds {vec(lo)} {vec(hi)};", text)

    def test_continuing_a_version_12_case_moves_its_end(self):
        from cfd.run_case import set_end_time

        with tempfile.TemporaryDirectory() as d:
            b, _ = self._write(d, "foundation")
            set_end_time(b, 3000)
            cd = (b / "system/controlDict").read_text()
            self.assertIn("endTime         3000;", cd)
            self.assertIn("writeInterval   3000;", cd)
            self.assertIn("writeControl timeStep; writeInterval 1;", cd)     # the forces still write every iteration

    def test_the_version_12_script_runs_its_stages_in_order(self):
        """The real Allrun for version 12, with stand-ins for every program: no OpenFOAM is started."""
        import subprocess

        with tempfile.TemporaryDirectory() as d:
            case, _ = self._write(d, "foundation")
            (case / "0.orig").mkdir(exist_ok=True)
            (case / "processor0").mkdir()
            fake = Path(d) / "bin"
            fake.mkdir()
            for prog in ("blockMesh", "surfaceFeatures", "decomposePar", "mpirun"):
                (fake / prog).write_text(f'#!/bin/sh\necho {prog} "$@" >> calls.txt\n')
                (fake / prog).chmod(0o755)
            env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
            env["WM_PROJECT_VERSION"] = "12"
            subprocess.run(["./Allrun"], cwd=case, env=env, check=True)
            subprocess.run(["./Allrun", "continue", "3000"], cwd=case, env=env, check=True)
            self.assertEqual((case / "calls.txt").read_text().splitlines(), [
                "blockMesh", "surfaceFeatures", "decomposePar -noFields -force",
                "mpirun -np 6 snappyHexMesh -overwrite -parallel",
                "mpirun -np 6 splitMeshRegions -parallel -largestOnly -overwrite",    # stray cells out (measured need)
                "mpirun -np 6 checkMesh -parallel -constant",
                "mpirun -np 6 potentialFoam -parallel -writePhi", "mpirun -np 6 foamRun -parallel",
                "mpirun -np 6 foamRun -parallel"])
            self.assertEqual([ln.split()[1] for ln in (case / "stages.txt").read_text().splitlines()],
                             ["start", "mesh_start", "mesh_end", "solve_start", "solve_end", "solve_start", "solve_end"])
            for log in ("log.foamRun", "log.foamRun.3000", "log.surfaceFeatures", "log.potentialFoam"):
                self.assertTrue((case / log).exists(), log)
            self.assertTrue((case / "processor0" / "0").is_dir())          # the start fields were copied in
            (case / "calls.txt").unlink()
            env["WM_PROJECT_VERSION"] = "14"                               # its flags were renamed (read, not run)
            subprocess.run(["./Allrun", "mesh"], cwd=case, env=env, check=True)
            self.assertIn("mpirun -np 6 splitMeshRegions -parallel -disconnected -largest", (case / "calls.txt").read_text().splitlines())

    def _both_layouts(self, d, n=1200):
        """The same half-car force and moment history written in each line's file layout."""
        import numpy as np

        rng = np.random.default_rng(1)
        it = np.arange(1.0, n + 1)
        fp, fv, mp, mv = (rng.normal(0, 50, (n, 3)) for _ in range(4))
        a, b = Path(d) / "a", Path(d) / "b"
        for case in (a, b):
            (case / "postProcessing/forcesAll/0").mkdir(parents=True)
        np.savetxt(a / "postProcessing/forcesAll/0/force.dat", np.column_stack([it, fp + fv, fp, fv]), header="Time total pressure viscous")
        np.savetxt(a / "postProcessing/forcesAll/0/moment.dat", np.column_stack([it, mp + mv, mp, mv]), header="Time total pressure viscous")
        vec = lambda v: "(" + " ".join(repr(float(x)) for x in v) + ")"
        with open(b / "postProcessing/forcesAll/0/forces.dat", "w") as f:
            f.write("# Forces\n# CofR                : (1.8 0 0)\n# Time                \tforces(pressure viscous)\tmoments(pressure viscous)\n")
            f.write("0               \t((0 0 0) (9.8 -0.1 0.2)) ((0 0 0) (0.06 4.6 -5.2))\n")   # the row before iteration 1
            for i in range(n):
                f.write(f"{int(it[i])}              \t({vec(fp[i])} {vec(fv[i])}) ({vec(mp[i])} {vec(mv[i])})\n")
        return a, b

    def test_forces_and_balance_read_the_same_from_either_layout(self):
        import numpy as np

        from cfd import run_case as rc

        with tempfile.TemporaryDirectory() as d:
            a, b = self._both_layouts(d)
            (ia, fa), (ib, fb) = rc.forces(a, "forcesAll"), rc.forces(b, "forcesAll")
            np.testing.assert_array_equal(ia, ib)
            np.testing.assert_allclose(fa, fb, rtol=1e-12, atol=1e-9)
            ba, bb = rc.balance(a, n=500), rc.balance(b, n=500)
            for k in ba:
                self.assertAlmostEqual(ba[k], bb[k], places=6, msg=k)
            # a continuation writes a second folder; the later rows win, as for v2606
            (b / "postProcessing/forcesAll/1000").mkdir()
            (b / "postProcessing/forcesAll/1000/forces.dat").write_text(
                "# Time forces(pressure viscous) moments(pressure viscous)\n"
                "1001 ((1 2 3) (10 20 30)) ((0 0 0) (0 0 0))\n1002 ((1 2 3) (10 20 30)) ((0 0 0) (0 0 0))\n")
            it, f = rc.forces(b, "forcesAll")
            self.assertEqual(int(it[-1]), 1002)
            self.assertEqual(len(it), 1002)
            np.testing.assert_allclose(f[-1], [22.0, 44.0, 66.0])          # pressure + viscous, half car doubled
            # a porous part (19 columns) is not this case; say so instead of misreading it
            (b / "postProcessing/forcesAll/1000/forces.dat").write_text("1001 ((1 2 3) (1 2 3) (1 2 3)) ((0 0 0) (0 0 0) (0 0 0))\n")
            (b / "postProcessing/forcesAll/0/forces.dat").unlink()
            with self.assertRaises(ValueError):
                rc.forces(b, "forcesAll")

    def test_residuals_read_from_either_file(self):
        from cfd import run_case as rc

        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            for case in (a, b):
                (case / "postProcessing/residuals/0").mkdir(parents=True)
            (a / "postProcessing/residuals/0/solverInfo.dat").write_text(
                "# Solver information\n# Time U_solver Ux_initial Ux_final Ux_iters p_solver p_initial p_final p_iters\n"
                "2500 smoothSolver 1e-5 1e-7 2 GAMG 8e-3 4e-4 3\n")
            (b / "postProcessing/residuals/0/residuals.dat").write_text(
                "# Residuals\n# Time          \tUx\tUy\tUz\tp\tk\tomega\n2499\t1\t1\t1\t1\t1\t1\n2500\t1e-5\t2e-5\t3e-5\t8e-3\t1e-4\tN/A\n")
            ra, rb = rc.residuals(a), rc.residuals(b)
            self.assertEqual(ra["p"], rb["p"])
            self.assertEqual(ra["Ux"], rb["Ux"])
            self.assertEqual(rb["k"], 1e-4)
            self.assertNotIn("omega", rb)

    def test_a_version_12_plane_is_cropped_to_the_kept_box(self):
        import numpy as np

        from cfd import run_case as rc

        pts = np.array([[x, y, 0.0] for y in (0.0, 1.0) for x in (0.0, 1.0, 2.0, 3.0)])
        quads = [np.array([i, i + 1, i + 5, i + 4]) for i in range(3)]       # centres at x = 0.5, 1.5, 2.5
        m = {"points": pts, "faces": quads, "cell_data": {"p": np.array([1.0, 2.0, 3.0])},
             "point_data": {"U": np.arange(24.0).reshape(8, 3)}}
        c = rc._crop(m, (1.0, -1.0, -1.0), (3.0, 2.0, 1.0))
        self.assertEqual(len(c["faces"]), 2)
        np.testing.assert_array_equal(c["cell_data"]["p"], [2.0, 3.0])
        self.assertEqual(len(c["points"]), 6)
        for f_new, f_old in zip(c["faces"], quads[1:]):
            np.testing.assert_array_equal(c["points"][f_new], pts[f_old])
            np.testing.assert_array_equal(c["point_data"]["U"][f_new], m["point_data"]["U"][f_old])

    def test_each_line_is_launched_in_its_own_environment(self):
        from unittest import mock

        from cfd import run_case as rc

        self.assertEqual(rc.launch("opencfd", "./Allrun mesh"), ["openfoam", "-c", "./Allrun mesh"])
        with mock.patch.object(rc, "FOUNDATION_BASHRC", "/somewhere/etc/bashrc"):
            self.assertEqual(rc.launch("foundation", "./Allrun mesh"), ["bash", "-c", '. "/somewhere/etc/bashrc" && ./Allrun mesh'])
        with mock.patch.object(rc, "FOUNDATION_BASHRC", None):     # the caller's own environment
            self.assertEqual(rc.launch("foundation", "./Allrun mesh"), ["bash", "-c", "./Allrun mesh"])
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            rc.run_case("c", {}, 0.32, Path(d) / "runs", Path(d) / "dataset", line="esi")

    def test_the_version_that_ran_is_read_from_the_logs(self):
        """No version is fixed in the code: each line's banner says which one ran."""
        from cfd import run_case as rc

        with tempfile.TemporaryDirectory() as d:
            case = Path(d)
            self.assertEqual(rc.openfoam_version(case), {"version": None, "build": None})
            (case / "log.blockMesh").write_text(
                "/*---*\\\n  =========                 |\n  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox\n"
                "   \\\\    /   O peration     | Website:  https://openfoam.org\n    \\\\  /    A nd           | Version:  14\n"
                "\\*---*/\nBuild  : 14-9ab74f2c\nExec   : blockMesh\n")
            self.assertEqual(rc.openfoam_version(case), {"version": "14", "build": "14-9ab74f2c"})
            (case / "log.blockMesh").write_text(
                "| \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |\n"
                "|  \\\\    /   O peration     | Version:  2606                                  |\n"
                "Build  : _481094fdf3-20260618 OPENFOAM=2606 version=2606\nExec   : blockMesh\n")
            self.assertEqual(rc.openfoam_version(case), {"version": "2606", "build": "_481094fdf3-20260618"})

    def test_the_line_check_says_yes_or_no_per_stage(self):
        """cfd/line_check.py: one short case on whatever version is installed; the result names the version."""
        from cfd import line_check as lc

        good = {"allrun_returncode": 0, "cells": 400_000, "forces": {"all": {"iterations": 20, "drag_N": 1.0, "downforce_N": 2.0}},
                "residuals": {"p": 0.1}, "yplus": {"body": {}}, "wheel_contact": {"front_contact_ux": 50.0, "rear_contact_ux": 50.0},
                "kept_files_verified": True, "openfoam_version": "14", "openfoam_build": "14-x", "machine": "m", "finished_utc": "t"}
        calls = []

        def fake(case_id, params, h0, runs, data, **k):
            calls.append((case_id, h0, k))
            return dict(good)

        with tempfile.TemporaryDirectory() as d:
            args = ["--line", "foundation", "--runs", f"{d}/runs", "--data", f"{d}/data"]
            self.assertEqual(lc.main(args, run_case=fake), 0)
            out = json.loads((Path(d) / "data" / "line-check-foundation-14.json").read_text())
            self.assertTrue(out["runs"])
            self.assertEqual((out["openfoam_line"], out["openfoam_version"]), ("foundation", "14"))
            self.assertEqual(calls[0][0], "linecheck_foundation")
            self.assertEqual(calls[0][2]["line"], "foundation")
            self.assertFalse(calls[0][2]["mesh_gate"])
            good["forces"]["all"]["iterations"] = 7                       # the solver stopped early
            self.assertEqual(lc.main(args, run_case=fake), 1)
            out = json.loads((Path(d) / "data" / "line-check-foundation-14.json").read_text())
            self.assertFalse(out["runs"])
            self.assertFalse(out["stages"]["solver_ran_every_iteration"])
            self.assertTrue(out["stages"]["mesh_built"])

    def test_a_version_12_case_runs_through_the_same_steps(self):
        """run_case on the version 12 line, with the solver and the field files stood in for."""
        import types
        from unittest import mock

        import numpy as np

        from cfd import run_case as rc

        it, f = AverageRule._history(self, 2500, amplitude=20)
        seen = []

        def write(case, *a, end_iter, line, **k):
            (case / "system").mkdir(parents=True)
            (case / "system" / "controlDict").write_text(f"endTime         {end_iter};\nwriteInterval   {end_iter};\n")
            return {"openfoam_line": line}

        def popen(cmd, cwd, **k):
            seen.append(cmd)
            phase = cmd[2].split("./Allrun ")[1]
            if phase == "solve":
                for name in ("forcesAll", "forcesBody", "forcesWheels"):
                    p = cwd / "postProcessing" / name / "0" / "forces.dat"
                    p.parent.mkdir(parents=True)
                    vec = lambda v: "(" + " ".join(repr(float(x)) for x in v) + ")"
                    p.write_text("".join(f"{int(t)}\t({vec(row / 2)} (0 0 0)) ((0 0 0) (0 0 0))\n" for t, row in zip(it, f)))
                p = cwd / "postProcessing" / "residuals" / "0" / "residuals.dat"
                p.parent.mkdir(parents=True)
                p.write_text("# Time\tp\n2500\t0.004\n")
                (cwd / "stages.txt").write_text("0 solve_start\n2500 solve_end\n")
            return types.SimpleNamespace(communicate=lambda: ("", None), returncode=0, pid=0)

        kept = {}
        stand_ins = {"write_case": write, "geometry_hash": lambda c: "x", "n_cells": lambda c: 1_000_000,
                     "wheel_contact": lambda c: {"front_contact_ux": 50.0, "rear_contact_ux": 50.0},
                     "save_dataset": lambda case, out, summary, *a: (out.mkdir(parents=True), kept.update(summary)),
                     "verify_saved": lambda out: True}
        with tempfile.TemporaryDirectory() as d, mock.patch.multiple(rc, **stand_ins), \
                mock.patch.object(rc, "subprocess", mock.Mock(Popen=popen, run=mock.Mock(return_value=mock.Mock(stdout="")))):
            s = rc.run_case("c", {}, 0.32, Path(d) / "runs", Path(d) / "dataset", mesh_gate=False, line="foundation")
        self.assertEqual([c[0] for c in seen], ["bash", "bash"])
        self.assertTrue(seen[0][2].endswith("./Allrun mesh") and seen[1][2].endswith("./Allrun solve"))
        self.assertEqual(s["openfoam_line"], "foundation")
        self.assertEqual(kept["openfoam_line"], "foundation")           # save_dataset crops the planes by it
        self.assertIn("openfoam.org", s["openfoam"])
        self.assertIsNone(s["openfoam_version"])                        # no log here to read it from
        self.assertAlmostEqual(s["forces"]["all"]["drag_N"], 1700.0, places=6)
        self.assertTrue(s["checks"]["converged_p_residual"])
        self.assertTrue(s["average"]["passes"])


class BatchRunner(unittest.TestCase):
    """Resume without redoing finished cases; one log line per case; disk guard."""

    def setUp(self):
        # the tests must not depend on this machine's free disk: the guard is off unless a test
        # sets it (test_disk_guard_pauses_before_a_case)
        import batch

        self._was = batch.MIN_FREE_GB, batch.running_solver
        batch.MIN_FREE_GB = 0.0
        batch.running_solver = lambda: None       # nor on a solver that happens to run here

    def tearDown(self):
        import batch

        batch.MIN_FREE_GB, batch.running_solver = self._was

    def _fake_run_case(self, calls):
        def run(cid, params, h0, runs_root, data_root, end_iter, max_iter=None, avg_fields=False):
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
            self.assertEqual(batch.main(args + ["--max-cases", "2"], run_case=self._fake_run_case(calls), preflight=_PASS), 0)
            self.assertEqual(calls, ["c000", "c001"])
            # "restart": a fresh process sees two finished cases and does only the rest
            self.assertEqual(batch.main(args, run_case=self._fake_run_case(calls), preflight=_PASS), 0)
            self.assertEqual(calls, ["c000", "c001", "c002", "c003"])
            lines = [ln for ln in (Path(d) / "batch.log").read_text().splitlines() if not ln.startswith("#")]
            self.assertEqual(len(lines), 4)
            self.assertTrue(all(" ok " in ln for ln in lines))

    def _start(self, d, run, n=3):
        """Start the batch once on n planned cases; the text of batch.log so far."""
        from unittest import mock

        import batch

        args = ["--root", d, "--design", str(self._design(d, n)), "--h0", "0.32", "--iters", "10"]
        with mock.patch.object(batch, "notify", lambda msg: None):
            self.assertEqual(batch.main(args, run_case=run, preflight=_PASS), 0)
        log = Path(d) / "batch.log"
        return log.read_text() if log.exists() else ""

    def _failing(self, calls, bad):
        """A run_case whose cases named in `bad` (a set the test may change) fail as the real one does."""
        ok = self._fake_run_case(calls)

        def run(cid, params, h0, runs_root, data_root, **k):
            if cid not in bad:
                return ok(cid, params, h0, runs_root, data_root, **k)
            calls.append(cid)
            (Path(data_root) / cid).mkdir(parents=True, exist_ok=True)
            (Path(data_root) / cid / "failed.json").write_text(json.dumps({"try": calls.count(cid)}))
            return {"case_id": cid, "kept_files_verified": False}
        return run

    def test_a_failed_case_runs_once_more_at_the_next_start_and_no_oftener(self):
        with tempfile.TemporaryDirectory() as d:
            calls, bad, c1 = [], {"c001"}, Path(d) / "dataset" / "c001"
            run = self._failing(calls, bad)
            self._start(d, run)
            self.assertEqual(calls, ["c000", "c001", "c002"])                 # not again within the same start
            self.assertIn("running it once more", self._start(d, run))
            self.assertEqual(calls[3:], ["c001"])
            self.assertEqual([json.loads((c1 / f).read_text())["try"] for f in ("failed-1.json", "failed.json")], [1, 2])
            self._start(d, run)
            self.assertEqual(calls[4:], [])                                   # twice failed: left alone
        with tempfile.TemporaryDirectory() as d:
            calls, bad = [], {"c001"}
            run = self._failing(calls, bad)
            self._start(d, run)
            bad.clear()                                                       # it was the restart, not the case
            self._start(d, run)
            self._start(d, run)
            self.assertEqual(calls, ["c000", "c001", "c002", "c001"])
            self.assertFalse((Path(d) / "dataset" / "c001" / "failed.json").exists())

    def test_failures_in_a_row_pause_the_batch(self):
        with tempfile.TemporaryDirectory() as d:
            calls, bad = [], {"c001", "c002", "c004", "c005", "c006"}
            run = self._failing(calls, bad)
            log = self._start(d, run, n=9)
            self.assertEqual(calls, [f"c{i:03d}" for i in range(7)])          # two in a row do not pause; three do
            self.assertIn("3 cases failed in a row (last c006)", (Path(d) / "PAUSED").read_text())
            self.assertIn("PAUSED", log)
            bad.clear()                                                       # repaired
            (Path(d) / "PAUSED").unlink()
            self.assertIn("batch complete", self._start(d, run, n=9))
            self.assertEqual(calls[7:], ["c001", "c002", "c004", "c005", "c006", "c007", "c008"])

    def test_openfoam_that_cannot_start_pauses_and_costs_no_case(self):
        import subprocess

        calls = []
        ok = self._fake_run_case(calls)

        def missing(*a, **k):
            subprocess.Popen(["openfoam", "-c", "true"], env={"PATH": "/nowhere"}, executable=None)

        def other_file(*a, **k):
            open("/nowhere/at/all")

        with tempfile.TemporaryDirectory() as d:
            from unittest import mock

            with mock.patch.dict(os.environ, {"PATH": "/nowhere"}):
                self._start(d, missing)
            self.assertIn("cannot start OpenFOAM", (Path(d) / "PAUSED").read_text())
            self.assertEqual(list((Path(d) / "dataset").iterdir()), [])
            (Path(d) / "PAUSED").unlink()
            with self.assertRaises(FileNotFoundError):                        # any other missing file is still an error
                self._start(d, other_file)
            self._start(d, ok)
        self.assertEqual(calls, ["c000", "c001", "c002"])

    def test_the_lock_ends_with_its_process(self):
        import subprocess

        import batch

        with tempfile.TemporaryDirectory() as d:
            root, lock = Path(d), Path(d) / "batch.lock"
            for left in (f"{os.getpid()} own number\n", f"{os.getppid()} another live program\n", "", "not a number"):
                lock.write_text(left)                                         # left by a power cut
                calls = []
                self._start(d, self._fake_run_case(calls), n=1)
                self.assertFalse(lock.exists())
                self.assertEqual(calls, ["c000"])
                (root / "dataset" / "c000" / "summary.json").unlink()
            held = batch.acquire_lock(root)
            self.assertEqual(lock.read_text().split()[0], str(os.getpid()))
            calls = []
            self._start(d, self._fake_run_case(calls), n=1)                   # a second batch does nothing
            self.assertEqual(calls, [])
            self.assertTrue(lock.exists())
            batch.release_lock(root, held)
            child = subprocess.Popen([sys.executable, "-c", f"import sys, time; sys.path.insert(0, {str(RACECAR)!r}); import batch, pathlib; "
                                      f"l = batch.acquire_lock(pathlib.Path({d!r})); print('held', flush=True); time.sleep(60)"],
                                     stdout=subprocess.PIPE, text=True)
            self.assertEqual(child.stdout.readline(), "held\n")
            self.assertIsNone(batch.acquire_lock(root))
            child.kill()
            child.wait()
            child.stdout.close()
            self.assertTrue(lock.exists())                                    # the file is left, the lock is not
            again = batch.acquire_lock(root)
            self.assertIsNotNone(again)
            batch.release_lock(root, again)

    def test_the_batch_waits_for_a_solver_that_is_still_running(self):
        from unittest import mock

        import batch

        for stop in (False, True):
            with tempfile.TemporaryDirectory() as d:
                calls, waits, looks = [], [], iter(["7 simpleFoam"] * 3)

                def sleep(s):
                    self.assertEqual(calls, [])                               # nothing starts beside it
                    waits.append(s)
                    if stop:
                        (Path(d) / "STOP").touch()

                with mock.patch.object(batch, "running_solver", lambda: next(looks, None)), \
                        mock.patch.object(batch.time, "sleep", sleep):
                    log = self._start(d, self._fake_run_case(calls), n=2)
            self.assertEqual(waits, [batch.WAIT_S] * (1 if stop else 2))
            self.assertEqual(calls, [] if stop else ["c000", "c001"])
            self.assertEqual(log.count("waiting before c000: another OpenFOAM program is running (7 simpleFoam)"), 1)
            self.assertEqual("STOP file found" in log, stop)

    @unittest.skipUnless(sys.platform == "darwin", "how a process is named differs between systems")
    def test_a_running_solver_is_found_by_its_exact_name(self):
        import subprocess
        import time

        import batch

        def seen(argv0, *args, program):
            p = subprocess.Popen([argv0, *args], executable=program, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                time.sleep(0.3)
                self.assertIsNone(p.poll())
                return any(ln.startswith(f"{p.pid} ") for ln in subprocess.run(
                    ["pgrep", "-lx", "|".join(batch.FOAM)], capture_output=True, text=True).stdout.splitlines())
            finally:
                p.kill()
                p.wait()

        with tempfile.NamedTemporaryFile(suffix="log.simpleFoam") as log:
            self.assertFalse(seen("tail", "-f", log.name, program="/usr/bin/tail"))   # reading a log is not solving
        for name in ("simpleFoam", "surfaceFeatureExtract"):
            self.assertTrue(seen(name, "30", program="/bin/sleep"), name)

    def test_the_batch_knows_every_program_a_case_starts(self):
        import batch

        src = (RACECAR / "cfd" / "case.py").read_text()
        started = set(re.findall(r'^(?:mpirun -np \S+ )?(\w+)\b.*> "?log\.', src, flags=re.M))
        self.assertEqual(started, set(batch.FOAM))

    def _beat(self, d, run, *extra, n=3):
        """Start the batch once; (exit code or exception, the last heartbeat it left)."""
        from unittest import mock

        import batch

        with mock.patch.object(batch, "notify", lambda msg: None):
            try:
                end = batch.main(["--root", d, "--design", str(self._design(d, n)), "--h0", "0.32", "--iters", "10", *extra],
                                 run_case=run, preflight=_PASS)
            except ValueError as e:
                end = e
        return end, json.loads((Path(d) / "heartbeat.json").read_text())

    def test_the_heartbeat_says_how_the_batch_ended(self):
        ok, bad = self._fake_run_case([]), self._failing([], {"c001", "c002", "c003"})

        def crash(*a, **k):
            raise ValueError(f"{d}/runs/c000 and /Users/someone/secret.txt are odd")

        with tempfile.TemporaryDirectory() as d:
            end, b = self._beat(d, ok)
            self.assertEqual((end, b["state"], b["cases_finished"], b["cases_failed"], b["cases_planned"]), (0, "finished", 3, 0, 3))
            self.assertIsNone(b["last_error"])
            self.assertRegex(b["written"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d{4}$")          # with its time zone
        with tempfile.TemporaryDirectory() as d:
            _, b = self._beat(d, bad, n=5)
            self.assertEqual((b["state"], b["case"], b["cases_finished"], b["cases_failed"]), ("paused", "c003", 1, 3))
            self.assertIn("3 cases failed in a row", b["last_error"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "STOP").touch()
            self.assertEqual(self._beat(d, ok)[1]["state"], "stopped")
        with tempfile.TemporaryDirectory() as d:
            end, b = self._beat(d, crash)
            self.assertIsInstance(end, ValueError)                             # the crash itself is not hidden
            self.assertEqual((b["state"], b["last_error"]), ("crashed", "ValueError: <root>/runs/c000 and <path> are odd"))

    def test_the_heartbeat_follows_the_running_case_and_is_sent(self):
        from unittest import mock

        import heartbeat

        seen, ok = [], self._fake_run_case([])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(heartbeat, "EVERY_S", 0.05):
            def run(cid, params, h0, runs_root, data_root, **k):
                case = Path(runs_root) / cid
                case.mkdir(parents=True)
                (case / "stages.txt").write_text("1 mesh_start\n2 solve_start\n")
                (case / "log.simpleFoam").write_text("Time = 2500\n")
                os.utime(case / "log.simpleFoam", (1, 1))
                (case / "log.simpleFoam.3000").write_text("x" * 70000 + "\nTime = 2616\n\nExecutionTime = 9 s\nTime = 2617\nsmooth")
                for _ in range(200):
                    b = json.loads((Path(d) / "sent.json").read_text() or "{}") if (Path(d) / "sent.json").exists() else {}
                    if b.get("case") == cid and b["iteration"]:
                        break
                    heartbeat.time.sleep(0.02)
                seen.append((b["state"], b["case"], b["stage"], b["iteration"], b["cases_finished"]))
                return ok(cid, params, h0, runs_root, data_root, **k)

            send = f'cp "$HEARTBEAT" "{d}/sent.tmp" && mv "{d}/sent.tmp" "{d}/sent.json"'
            _, last = self._beat(d, run, "--heartbeat-cmd", send, n=2)
            self.assertEqual(seen, [("running", "c000", "solve_start", 2617, 0), ("running", "c001", "solve_start", 2617, 1)])
            self.assertEqual(json.loads((Path(d) / "sent.json").read_text()), last)   # the last word is sent too
            self.assertNotIn(str(Path.home()), json.dumps(last))

    def test_a_heartbeat_that_cannot_be_sent_never_stops_the_batch(self):
        from unittest import mock

        import heartbeat

        for cmd, limit in (("exit 7", 60), ("sleep 30", 0.2)):
            with tempfile.TemporaryDirectory() as d, mock.patch.object(heartbeat, "CMD_TIMEOUT_S", limit):
                end, b = self._beat(d, self._fake_run_case([]), "--heartbeat-cmd", cmd)
                self.assertEqual((end, b["state"], b["cases_finished"]), (0, "finished", 3))
                self.assertTrue(b["last_send_error"].startswith("exit code 7" if limit == 60 else "no answer"))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(heartbeat.Heartbeat, "write", side_effect=OSError("disk full")):
            import batch

            self.assertEqual(batch.main(["--root", d, "--design", str(self._design(d, 1)), "--h0", "0.32", "--iters", "10"],
                                        run_case=self._fake_run_case([]), preflight=_PASS), 0)

    def test_a_case_that_misses_at_the_cap_is_marked_and_the_batch_goes_on(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            calls, caps = [], []

            def run(cid, *a, **k):
                caps.append(k["max_iter"])
                s = self._fake_run_case(calls)(cid, *a, **k)
                ok = cid != "c001"
                s["average"] = {"rule": "D-105", "passes": ok, "last_iteration": 2500 if ok else 9000}
                s["checks"] = {"converged_forces": ok, "all_pass": ok}
                return s

            args = ["--root", d, "--design", str(self._design(d, 3)), "--h0", "0.32", "--iters", "2500"]
            batch.main(args, run_case=run, preflight=_PASS)
            batch.main(args, run_case=run, preflight=_PASS)               # a restart does not redo the marked case
            self.assertEqual((calls, caps), (["c000", "c001", "c002"], [9000] * 3))
            why = {c: batch.excluded(Path(d) / "dataset", c) for c in (*calls, "c999")}
            self.assertEqual(why, {"c000": None, "c001": "average misses D-105 after 9000 iterations",
                                   "c002": None, "c999": None})
            log = (Path(d) / "batch.log").read_text()
            self.assertRegex(log, r"c001 .* excluded .*converged_forces")
            self.assertIn("excluded from the training data: c001", log)

    def test_field_averages_are_an_option_of_the_batch(self):
        import batch

        asked = []

        def run(*a, **k):
            asked.append(k["avg_fields"])
            return self._fake_run_case([])(*a, **k)

        for extra in ([], ["--avg-fields"]):
            with tempfile.TemporaryDirectory() as d:
                batch.main(["--root", d, "--design", str(self._design(d, 1)), "--h0", "0.32", "--iters", "2500", *extra],
                           run_case=run, preflight=_PASS)
        self.assertEqual(asked, [False, True])

    def _averaging(self, asked, cut=()):
        """A run_case that records, as the real one does, where a case's field averages start, and adds
        (case, avg_fields) to `asked`. A case named in `cut` (a set the test may change) is cut off as by a
        power cut: nothing of it is saved."""
        ok = self._fake_run_case([])

        def run(cid, params, h0, runs_root, data_root, avg_fields=False, **k):
            asked.append((cid, avg_fields))
            if cid in cut:
                raise KeyboardInterrupt
            s = ok(cid, params, h0, runs_root, data_root, **k)
            s["field_avg_start"] = 1001 if avg_fields else None
            (Path(data_root) / cid / "summary.json").write_text(json.dumps(s))
            return s
        return run

    def _at_login(self, d, run):
        """Start the batch as the start-at-login file does, on the plan in folder d, which is also its root."""
        import plistlib
        from unittest import mock

        import batch

        args = plistlib.loads((RACECAR / "launchd" / "com.uqais.racecar-batch.plist").read_bytes())["ProgramArguments"]
        self.assertEqual(args[1:], ["/Users/vishnu/racecar/uqais/studies/racecar/batch.py", "--root", "/Users/vishnu/racecar"],
                         "a restart knows the root only; what else it needs must be in batch-config.json")
        with mock.patch.object(batch, "HERE", Path(d)), mock.patch.object(batch, "notify", lambda msg: None):
            return batch.main(["--root", d], run_case=run, preflight=_PASS)

    def test_a_restart_keeps_the_averaged_fields(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "batch-config.json"
            cfg.write_text(json.dumps({"h0": 0.32, "iters": 10, "note": "kept"}))
            asked = []
            run = self._averaging(asked)
            # started by hand with averaged fields; one case finishes, then the machine restarts
            batch.main(["--root", d, "--design", str(self._design(d, 3)), "--avg-fields", "--max-cases", "1"],
                       run_case=run, preflight=_PASS)
            self.assertEqual(json.loads(cfg.read_text()), {"h0": 0.32, "iters": 10, "note": "kept", "avg_fields": True})
            self.assertEqual(self._at_login(d, run), 0)
            self.assertEqual(self._at_login(d, run), 0)                    # and once more: nothing left to run
            self.assertEqual(asked, [("c000", True), ("c001", True), ("c002", True)])
            self.assertFalse((Path(d) / "PAUSED").exists())
            self.assertEqual((Path(d) / "batch.log").read_text().count("saved to batch-config.json"), 1)
            self.assertEqual(list(Path(d).glob("*.tmp")), [])

    def test_a_restart_keeps_every_setting_the_start_named(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "batch-config.json"
            cfg.write_text(json.dumps({"h0": 0.32, "iters": 2500}))                  # what the folder held before
            ran = []

            def run(cid, params, h0, runs_root, data_root, end_iter, max_iter=None, avg_fields=False):
                ran.append((cid, h0, end_iter, max_iter, avg_fields))
                return self._averaging([])(cid, params, h0, runs_root, data_root, end_iter=end_iter, avg_fields=avg_fields)

            sent = Path(d) / "sent"
            batch.main(["--root", d, "--design", str(self._design(d, 3)), "--h0", "0.25", "--iters", "3000", "--max-iters",
                        "6000", "--avg-fields", "--heartbeat-cmd", f"echo x >> '{sent}'", "--max-cases", "1"],
                       run_case=run, preflight=_PASS)
            before = len(sent.read_text().splitlines())
            self.assertEqual(json.loads(cfg.read_text()), {"h0": 0.25, "iters": 3000, "max_iters": 6000, "avg_fields": True,
                                                           "heartbeat_cmd": f"echo x >> '{sent}'"})
            self.assertEqual(self._at_login(d, run), 0)
            self.assertEqual(ran, [(c, 0.25, 3000, 6000, True) for c in ("c000", "c001", "c002")])
            self.assertGreater(len(sent.read_text().splitlines()), before, "the restart sends its sign of life too")
            self.assertNotIn("max_cases", json.loads(cfg.read_text()))                # one start's limit, not the batch's

    def test_a_restart_before_any_case_finished_keeps_them_too(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "batch-config.json").write_text(json.dumps({"h0": 0.32, "iters": 10}))
            asked, cut = [], {"c000"}
            run = self._averaging(asked, cut)
            with self.assertRaises(KeyboardInterrupt):                      # the power goes during the first case
                batch.main(["--root", d, "--design", str(self._design(d, 2)), "--avg-fields"], run_case=run, preflight=_PASS)
            cut.clear()
            self.assertEqual(self._at_login(d, run), 0)
            self.assertEqual(asked, [("c000", True), ("c000", True), ("c001", True)])

    def test_averaged_fields_can_be_set_in_the_file_and_switched_off(self):
        import batch

        for in_file, flag, want, after in ((True, [], True, True), (True, ["--no-avg-fields"], False, False),
                                           (False, [], False, False), (None, [], False, None),
                                           (None, ["--no-avg-fields"], False, False)):
            with tempfile.TemporaryDirectory() as d:
                cfg = Path(d) / "batch-config.json"
                cfg.write_text(json.dumps({"h0": 0.32, "iters": 10, **({} if in_file is None else {"avg_fields": in_file})}))
                asked = []
                batch.main(["--root", d, "--design", str(self._design(d, 1)), *flag], run_case=self._averaging(asked), preflight=_PASS)
                self.assertEqual(asked, [("c000", want)], (in_file, flag))
                self.assertEqual(json.loads(cfg.read_text()).get("avg_fields"), after, (in_file, flag))
        with tempfile.TemporaryDirectory() as d:                            # "yes" is not a yes: say so, run nothing
            (Path(d) / "batch-config.json").write_text(json.dumps({"h0": 0.32, "iters": 10, "avg_fields": "false"}))
            asked = []
            self.assertEqual(batch.main(["--root", d, "--design", str(self._design(d, 1))], run_case=self._averaging(asked),
                                        preflight=_PASS), 2)
            self.assertEqual(asked, [])

    def test_a_start_that_names_no_setting_writes_no_file(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(batch.save_settings(Path(d) / "batch-config.json", {}, {"avg_fields": None}), {})
            self.assertEqual(list(Path(d).iterdir()), [])
            self.assertEqual(batch.save_settings(Path(d) / "batch-config.json", {"avg_fields": True}, {"avg_fields": True}), {})
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_the_batch_does_not_mix_cases_with_and_without_averaged_fields(self):
        import batch

        for first, then, why in (([], ["--avg-fields"], "c000 has no averaged fields"),
                                 (["--avg-fields"], ["--no-avg-fields"], "c000 has averaged fields")):
            with tempfile.TemporaryDirectory() as d:
                args = ["--root", d, "--design", str(self._design(d, 2)), "--h0", "0.32", "--iters", "10"]
                asked = []
                run = self._averaging(asked)
                batch.main(args + first + ["--max-cases", "1"], run_case=run, preflight=_PASS)
                self.assertEqual(len(asked), 1)
                self._start_with(args + then, run)
                self.assertEqual(len(asked), 1, "no case may run")
                self.assertIn(why, (Path(d) / "PAUSED").read_text())
                (Path(d) / "PAUSED").unlink()
                self._start_with(args + first if first else args + ["--no-avg-fields"], run)   # the way it began: goes on
                self.assertEqual([c for c, _ in asked], ["c000", "c001"])
                self.assertFalse((Path(d) / "PAUSED").exists())

    def _start_with(self, args, run):
        from unittest import mock

        import batch

        with mock.patch.object(batch, "notify", lambda msg: None):
            self.assertEqual(batch.main(args, run_case=run, preflight=_PASS), 0)

    def test_a_case_from_before_the_option_counts_as_one_without_averages(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "c000").mkdir()
            (root / "c000" / "summary.json").write_text(json.dumps({"kept_files_verified": True}))
            rows = [{"case_id": "c000"}, {"case_id": "c001"}]            # c001 has not run
            self.assertIsNone(batch.fields_problem(rows, root, False))
            self.assertIn("c000 has no averaged fields", batch.fields_problem(rows, root, True))

    def test_disk_guard_pauses_before_a_case(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d, 2)
            calls = []
            old = batch.MIN_FREE_GB
            batch.MIN_FREE_GB = 1e9  # any real disk is "too full"
            try:
                batch.main(["--root", d, "--design", str(design), "--h0", "0.32", "--iters", "10"],
                           run_case=self._fake_run_case(calls), preflight=_PASS)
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

            batch.main(["--root", d, "--design", str(design), "--h0", "0.32", "--iters", "10"], run_case=bad,
                       preflight=_PASS)
            self.assertEqual(calls, ["c000"])
            self.assertTrue((Path(d) / "PAUSED").exists())

    # as cfd/run_case.py sanity() names them
    OTHER_CHECKS = ("finished_all_iterations", "converged_forces", "converged_p_residual", "downforce_points_down",
                    "CDA_in_band", "wheel_contact_ok")

    def _first_case(self, d, failing, exception, car=None):
        """Run a 3-case batch whose cases fail the named checks; return the cases that ran."""
        import batch
        from carscript import dims

        calls = []

        def run(*a, **k):
            s = self._fake_run_case(calls)(*a, **k)
            s["checks"] = {c: c not in failing for c in (*self.OTHER_CHECKS, "CLA_in_band", "L_over_D_in_band")}
            s["checks"]["all_pass"] = not failing
            return {**s, **(car or dims.shape_id())}

        batch.main(["--root", d, "--design", str(self._design(d, 3)), "--exception", str(exception),
                    "--h0", "0.32", "--iters", "10"], run_case=run, preflight=_PASS)
        return calls

    def _exception(self, d, **changes):
        p = Path(d) / "exception.json"
        p.write_text(json.dumps({**json.loads((RACECAR / "base-car-exception.json").read_text()), "active": True, **changes}))
        return p

    BAND_MISSES = ("CLA_in_band", "L_over_D_in_band")

    def test_base_car_exception_lets_the_batch_pass_the_two_band_checks(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self._first_case(d, self.BAND_MISSES, self._exception(d)), ["c000", "c001", "c002"])
            self.assertFalse((Path(d) / "PAUSED").exists())
            # the misses stay on record, in the case and in the log
            s = json.loads((Path(d) / "dataset" / "c000" / "summary.json").read_text())
            self.assertEqual([k for k, v in s["checks"].items() if not v], [*self.BAND_MISSES, "all_pass"])
            log = (Path(d) / "batch.log").read_text()
            self.assertEqual(log.count("checks-failed"), 3)
            self.assertIn("accepted by exception.json (2026-12-22)", log)

    def test_base_car_exception_excuses_no_other_check(self):
        for check in self.OTHER_CHECKS:
            for failing in ((check,), (check, *self.BAND_MISSES)):
                with self.subTest(failing=failing), tempfile.TemporaryDirectory() as d:
                    self.assertEqual(self._first_case(d, failing, self._exception(d)), ["c000"])
                    self.assertIn(f"({check})", (Path(d) / "PAUSED").read_text())
        import batch

        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            batch.read_exception(self._exception(d, accepted_checks=["CLA_in_band", "converged_forces"]))

    def test_without_the_exception_a_band_miss_pauses_as_before(self):
        from carscript import dims

        older = {**dims.shape_id(), "shape_revision": "C"}
        flag_off = {**dims.shape_id(), "geometry_flags": {**dims.shape_id()["geometry_flags"], "d104": False}}
        for name, changes, car in (("switched off", {"active": False}, None), ("absent", None, None),
                                   ("another revision", {}, older), ("another flag", {}, flag_off)):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                exc = Path(d) / "none.json" if changes is None else self._exception(d, **changes)
                self.assertEqual(self._first_case(d, self.BAND_MISSES, exc, car), ["c000"])
                self.assertIn("CLA_in_band, L_over_D_in_band", (Path(d) / "PAUSED").read_text())

    def test_committed_exception_is_for_the_car_the_script_builds(self):
        from carscript import dims

        e = json.loads((RACECAR / "base-car-exception.json").read_text())
        self.assertEqual(e["car"], dims.shape_id())
        self.assertEqual(e["accepted_checks"], list(self.BAND_MISSES))
        self.assertEqual(e["date"], "2026-12-22")

    def _reserve(self, d, pools=(("in", 3), ("out", 1))):
        p = Path(d) / "reserve.csv"
        with open(p, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["use_order", "case_id", "pool", "front_ride_height", "rear_ride_height",
                        "fw_flap_angle", "rw_flap_angle", "diffuser_exit_height"])
            for pool, n in pools:
                for i in range(n):
                    w.writerow([i, f"{'r' if pool == 'in' else 'q'}{i:03d}", pool, 41, 96, 23, 36, 216])
        return p

    def test_rejected_cases_are_replaced_from_the_reserve_and_resume_follows_them(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d, 4)
            reserve = self._reserve(d)
            calls = []
            seen = []

            def pf(params, h0):  # reject the planned case c001 (by its parameters) at stage 1
                seen.append(params["fw_flap_angle"])
                return {"reject": ["R2 test"] if len(seen) == 2 else [], "warn": [], "values": {}}

            def mesh_rejects_c002(cid, *a, **k):
                if cid == "c002":
                    calls.append(cid)
                    return {"case_id": cid, "rejected_at": "mesh", "kept_files_verified": False,
                            "preflight_mesh": {"reject": ["S5 test"], "warn": [], "values": {}}}
                return self._fake_run_case(calls)(cid, *a, **k)

            args = ["--root", d, "--design", str(design), "--reserve", str(reserve), "--h0", "0.32",
                    "--iters", "10"]
            self.assertEqual(batch.main(args, run_case=mesh_rejects_c002, preflight=pf), 0)
            # c001 rejected before any CFD -> r000 runs in its slot; c002 rejected at the mesh -> r001
            self.assertEqual(calls, ["c000", "r000", "c002", "r001", "c003"])
            rj = json.loads((Path(d) / "dataset" / "c001" / "rejected.json").read_text())
            self.assertEqual((rj["replaced_by"], rj["rejected_at"], rj["split"]), ("r000", "geometry", "train"))
            s = json.loads((Path(d) / "dataset" / "r000" / "summary.json").read_text())
            self.assertEqual((s["split"], s["plan_case"]), ("train", "c001"))
            log = (Path(d) / "batch.log").read_text()
            self.assertIn("rejected-geometry", log)
            self.assertIn("rejected-mesh", log)
            # a restart redoes nothing and uses no further reserve case
            calls.clear()
            self.assertEqual(batch.main(args, run_case=mesh_rejects_c002, preflight=_PASS), 0)
            self.assertEqual(calls, [])

    def test_rejections_in_a_row_pause_the_batch(self):
        import batch

        with tempfile.TemporaryDirectory() as d:
            design = self._design(d, 4)
            reserve = self._reserve(d, (("in", 5),))
            calls = []
            reject_all = lambda p, h0: {"reject": ["P2 test"], "warn": [], "values": {}}  # noqa: E731
            batch.main(["--root", d, "--design", str(design), "--reserve", str(reserve), "--h0", "0.32",
                        "--iters", "10"], run_case=self._fake_run_case(calls), preflight=reject_all)
            self.assertEqual(calls, [])
            self.assertIn("in a row", (Path(d) / "PAUSED").read_text())


class ReferenceCar(unittest.TestCase):
    """Every default path builds the reference car: revision D with D-103 and D-104, as run h05l."""

    H05L = {"shape_revision": "D", "geometry_flags": {"fw391": True, "d104": True, "d104_track": True}}

    def test_the_default_shape_is_h05l(self):
        from carscript import dims

        self.assertEqual(dims.shape_id(), self.H05L)

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_batch_and_mesh_study_build_h05l(self):
        """Both through the real run_case and write_case. Only the OpenFOAM call is replaced: it fails at once,
        so the case leaves failed.json, which names the shape and the hash of the STL files written."""
        from unittest import mock

        import batch
        from carscript import dims
        from cfd import case, mesh_study, run_case

        no_openfoam = mock.Mock(return_value=mock.Mock(returncode=1, communicate=lambda: ("no OpenFOAM here", None)))
        nominal = [dims.NOMINAL[n] for n in dims.PARAMS]
        old, free = dims.SHAPE_REVISION, batch.MIN_FREE_GB
        with tempfile.TemporaryDirectory() as d, mock.patch.object(run_case, "subprocess", mock.Mock(Popen=no_openfoam)), \
                mock.patch.object(run_case.MemSampler, "run", lambda self: None), \
                mock.patch.object(batch, "notify", lambda msg: None), \
                mock.patch.object(batch, "running_solver", lambda: None), \
                mock.patch.object(run_case, "boot_time", lambda: None):
            root = Path(d)
            with open(root / "design.csv", "w", newline="") as f:
                csv.writer(f).writerows([["run_order", "case_id", "split", *dims.PARAMS], [0, "c000", "train", *nominal]])
            try:
                batch.MIN_FREE_GB = 0.0
                batch.main(["--root", d, "--design", str(root / "design.csv"), "--h0", "0.32", "--iters", "10"], preflight=_PASS)
                mesh_study.main(["--iters", "10", "--levels", "L1", "--runs", str(root / "runs"), "--data", str(root / "mesh")])
                hashes = {}
                for rev in ("C", "D"):
                    dims.SHAPE_REVISION = rev
                    case.write_geometry(root / rev, dims.NOMINAL)
                    hashes[rev] = run_case.geometry_hash(root / rev)
            finally:
                dims.SHAPE_REVISION, batch.MIN_FREE_GB = old, free
            self.assertNotEqual(hashes["C"], hashes["D"])
            for built in ("dataset/c000", "mesh/mesh_L1"):
                s = json.loads((root / built / "failed.json").read_text())
                self.assertEqual({k: s[k] for k in self.H05L}, self.H05L, built)
                self.assertEqual(s["geometry_sha256"], hashes["D"], built)
                self.assertEqual(s["freestream_speed"], 50.0, built)
            self.assertEqual(json.loads((root / "mesh" / "mesh-study.json").read_text())["shape"], self.H05L)

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_mesh_study_does_not_reuse_another_cars_levels(self):
        from cfd.mesh_study import load_results

        level = {"L0": {"status": "ok", "drag_N": 1.0}}
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "mesh-study.json"
            self.assertEqual(load_results(out, self.H05L), {"shape": self.H05L})
            out.write_text(json.dumps({"shape": self.H05L, **level}))
            self.assertIn("L0", load_results(out, self.H05L))          # the same car: resumes
            for old in (level, {"shape": {**self.H05L, "shape_revision": "C"}, **level}):
                out.write_text(json.dumps(old))
                self.assertEqual(load_results(out, self.H05L), {"shape": self.H05L})
                self.assertFalse(out.exists())
                (aside,) = Path(d).glob("mesh-study.before-*.json")    # kept, not deleted
                self.assertEqual(json.loads(aside.read_text()), old)
                aside.unlink()

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_old_cases_are_read_as_the_car_they_were_built_as(self):
        from carscript import dims
        from cfd.parts_breakdown import use_case_shape

        old, old_flags = dims.SHAPE_REVISION, {k: dims.DIMS[k] for k in dims.GEOMETRY_FLAGS}
        on, off = (True, True, True), (False, False, False)
        try:
            with tempfile.TemporaryDirectory() as d:
                for meta, rev, want in ((self.H05L, None, ("D", on)), ({}, None, ("C", off)),
                                        ({"shape_revision": "D"}, None, ("D", off)), ({}, "D", ("D", off)),
                                        ({**self.H05L, "shape_revision": "C"}, None, ("C", on)), (self.H05L, None, ("D", on))):
                    (Path(d) / "summary.json").write_text(json.dumps(meta))
                    self.assertEqual(use_case_shape(d, rev), want, (meta, rev))
        finally:
            dims.SHAPE_REVISION = old
            dims.DIMS.update(old_flags)


class FreeStreamSpeed(unittest.TestCase):
    """run_case --speed: everything that follows the speed does, and a case is read at its own speed."""

    @staticmethod
    def _files(d):
        return {str(p.relative_to(d)): p.read_bytes() for p in sorted(Path(d).rglob("*")) if p.is_file()}

    def _write(self, d, name, **kw):
        """write_case with the STL step left out: the shape does not depend on the speed."""
        from unittest import mock

        from cfd import case

        with mock.patch.object(case, "write_geometry", lambda *a: {}):
            case.write_case(Path(d) / name, None, 0.32, **kw)
        return self._files(Path(d) / name)

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_only_the_fields_that_follow_the_speed_change(self):
        with tempfile.TemporaryDirectory() as d:
            default, at50, at25 = self._write(d, "a"), self._write(d, "b", speed=50), self._write(d, "c", speed=25)
            self.assertEqual(default, at50)
            self.assertEqual({k for k in at50 if at50[k] != at25[k]}, {"0.orig/U", "0.orig/k", "0.orig/omega"})

            def numbers(files, name, key):
                return [float(v) for v in re.findall(key, files["0.orig/" + name].decode())]

            u, k, om = r"\((\S+) 0 0\)", r"uniform (0\.\S+?);", r"uniform (\d\S+?);"
            self.assertEqual({v for v in numbers(at50, "U", u) if v}, {50.0})
            self.assertEqual({v for v in numbers(at25, "U", u) if v}, {25.0})
            self.assertEqual(at25["0.orig/U"].count(b"(25.0 0 0)"), 4)      # inside, inlet, outlet, ground
            for files, speed in ((at50, 50.0), (at25, 25.0)):
                wheels = re.findall(r"origin \(\S+ 0 (\S+)\); axis \(0 -1 0\); omega (\S+);", files["0.orig/U"].decode())
                self.assertEqual(len(wheels), 2)
                for z, w in wheels:                                         # the contact patch moves with the ground
                    self.assertAlmostEqual(float(z) * float(w), speed, places=4)
            for a, b in zip(numbers(at50, "k", k), numbers(at25, "k", k)):
                self.assertAlmostEqual(a / b, 4.0, places=3)                # k follows the speed squared
            self.assertEqual(numbers(at50, "k", k)[0], 0.09375)             # as every case before --speed
            for a, b in zip(numbers(at50, "omega", om), numbers(at25, "omega", om)):
                self.assertAlmostEqual(a / b, 2.0, places=3)

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_coefficients_and_checks_use_the_cases_own_speed(self):
        import numpy as np

        from cfd.average import judge
        from cfd.run_case import sanity, summarise_forces

        it, out = np.arange(1, 2501.0), {}
        for speed in (50.0, 25.0):
            q = 0.5 * 1.2 * speed**2
            f = np.tile([1.15 * q, 0.0, -2.0 * q], (len(it), 1))            # the same car: force follows speed squared
            r = summarise_forces(it, f, speed)
            self.assertAlmostEqual(r["CLA_m2"], 2.0)
            self.assertAlmostEqual(r["CDA_m2"], 1.15)
            s = {"forces": {"all": r}, "average": judge(it, f, speed), "residuals": {"p": 1e-3}, "freestream_speed": speed,
                 "wheel_contact": {"front_contact_ux": 0.98 * speed, "rear_contact_ux": 0.98 * speed}}
            self.assertTrue(sanity(s, 1000)["all_pass"])
            s["freestream_speed"] = 75.0 - speed                            # the other speed: the wheels do not match
            self.assertFalse(sanity(s, 1000)["wheel_contact_ok"])
            out[speed] = r["downforce_N"]
        self.assertAlmostEqual(out[50.0] / out[25.0], 4.0)

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_a_written_case_carries_its_field_averages_on(self):
        from cfd.run_case import set_end_time

        with tempfile.TemporaryDirectory() as d:
            plain = self._write(d, "plain")
            files = self._write(d, "avg", field_avg_start=1001)
            self.assertEqual([k for k in plain if plain[k] != files[k]], ["system/controlDict"])
            self.assertNotIn(b"Mean", plain["system/controlDict"])
            set_end_time(Path(d) / "avg", 3000)
            text = (Path(d) / "avg" / "system" / "controlDict").read_text()
        self.assertRegex(text, r"type fieldAverage;.*timeStart 1001; writeControl writeTime;\s+restartOnRestart false;")
        self.assertIn("pMean wallShearStressMean", text)
        # averaged after the wall shear stress is computed, and before the surfaces are saved
        order = [text.index(k) for k in ("wallShearStress1", "totalPressure1", "fieldAverage1", "surfacesOut")]
        self.assertEqual(order, sorted(order))

    @unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh not installed")
    def test_a_written_case_can_be_continued(self):
        """The continue phase of the real Allrun, with a stand-in for mpirun: no OpenFOAM is started."""
        import subprocess

        from cfd.run_case import drop_fields, set_end_time

        with tempfile.TemporaryDirectory() as d:
            before = self._write(d, "a")["system/controlDict"].decode()
            case = Path(d) / "a"
            set_end_time(case, 3000)
            after = (case / "system" / "controlDict").read_text()
            changed = [(a.split(), b.split()) for a, b in zip(before.splitlines(), after.splitlines()) if a != b]
            self.assertEqual(changed, [(["endTime", "2500;"], ["endTime", "3000;"]),
                                       (["writeInterval", "2500;"], ["writeInterval", "3000;"])])
            for t in ("0", "2500"):
                (case / "processor0" / t).mkdir(parents=True)
            (case / "processor0" / "0" / "kept").touch()
            fake = Path(d) / "bin"
            fake.mkdir()
            (fake / "mpirun").write_text("#!/bin/sh\necho ran \"$@\"\nmkdir processor0/3000\n")
            (fake / "mpirun").chmod(0o755)
            env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
            subprocess.run(["./Allrun", "continue", "3000"], cwd=case, env=env, check=True)
            self.assertEqual((case / "log.simpleFoam.3000").read_text(), "ran -np 6 simpleFoam -parallel\n")
            self.assertEqual([ln.split()[1] for ln in (case / "stages.txt").read_text().splitlines()],
                             ["solve_start", "solve_end"])
            self.assertTrue((case / "processor0" / "0" / "kept").exists())   # the start fields are left alone
            drop_fields(case, 3000)                                          # nothing later: nothing deleted
            self.assertTrue((case / "processor0" / "3000").exists())
            drop_fields(case, 2500)
            self.assertEqual(sorted(p.name for p in (case / "processor0").iterdir()), ["0", "3000"])

    def test_a_case_is_read_at_the_speed_it_ran(self):
        from cfd.speed import U_INF, case_speed

        self.assertEqual(U_INF, 50.0)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(case_speed(d), 50.0)
            (Path(d) / "0.orig").mkdir()
            (Path(d) / "0.orig" / "U").write_text("internalField uniform (20.0 0 0);\n")
            self.assertEqual(case_speed(d), 20.0)                           # a kept scratch folder
            for meta, want in (({}, 50.0), ({"freestream_speed": 25.0}, 25.0)):
                (Path(d) / "summary.json").write_text(json.dumps(meta))
                self.assertEqual(case_speed(d), want)

    @unittest.skipUnless(HAVE_GEOM, "needs numpy")
    def test_breakdown_coefficients_use_the_recorded_speed(self):
        import numpy as np

        from cfd.breakdown import breakdown

        with tempfile.TemporaryDirectory() as d:
            np.savez(Path(d) / "surface.npz", points=np.array([[0, 0, 1], [0, 1, 1], [1, 1, 1], [1, 0, 1]], float),
                     face_sizes=np.array([4]), face_conn=np.array([0, 1, 2, 3]), p=np.array([100.0]),
                     wallShearStress=np.zeros((1, 3)))
            old = breakdown(d)["total"]
            (Path(d) / "summary.json").write_text(json.dumps({"freestream_speed": 25.0}))
            slow = breakdown(d)["total"]
        self.assertEqual(slow["downforce_N"], old["downforce_N"])
        self.assertAlmostEqual(slow["CLA_m2"], 4 * old["CLA_m2"])

    def test_the_speed_is_the_declared_hidden_variable_and_no_input(self):
        from carscript.dims import PARAMS
        from cfd.speed import U_INF

        doc = json.loads((RACECAR.parent / "domains" / "racecar.json").read_text())
        (h,) = doc["hidden"]
        self.assertEqual((h["name"], h["training_value"], h["region_values"]), ("freestream_speed", U_INF, [25]))
        self.assertIn('"freestream_speed": float(speed)', (RACECAR / "cfd" / "run_case.py").read_text())
        self.assertNotIn("freestream_speed", PARAMS)
        self.assertIn("Labeled default", doc["notes"]["hidden"])

    def test_the_batch_refuses_to_mix_speeds(self):
        import batch

        row = {"case_id": "c000", "front_ride_height": "40"}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertIsNone(batch.speed_problem([row], root))
            self.assertIn("speed column", batch.speed_problem([{**row, "freestream_speed": "25"}], root))
            (root / "c000").mkdir()
            for meta, bad in (({}, False), ({"freestream_speed": 50.0}, False), ({"freestream_speed": 25.0}, True)):
                (root / "c000" / "summary.json").write_text(json.dumps({"kept_files_verified": True, **meta}))
                self.assertEqual(batch.speed_problem([row], root) is not None, bad, meta)

    def test_the_batch_pauses_before_any_case_when_speeds_mix(self):
        import batch

        helper = BatchRunner("test_resume_skips_finished_cases_and_logs_one_line_each")
        with tempfile.TemporaryDirectory() as d:
            slow = Path(d) / "dataset" / "c002"
            slow.mkdir(parents=True)
            (slow / "summary.json").write_text(json.dumps({"kept_files_verified": True, "freestream_speed": 25.0}))
            calls = []
            batch.main(["--root", d, "--design", str(helper._design(d)), "--h0", "0.32", "--iters", "10"],
                       run_case=helper._fake_run_case(calls), preflight=_PASS)
            self.assertEqual(calls, [])
            self.assertIn("c002 ran at 25 m/s, not 50", (Path(d) / "PAUSED").read_text())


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


@unittest.skipUnless(HAVE_GEOM, "needs numpy")
class TestWallShearSign(unittest.TestCase):
    """OpenFOAM's wallShearStress is the stress on the fluid: for air flowing in +x over a
    wall, it points in -x. Skin friction must then add drag (+x force on the body)."""

    def test_friction_adds_drag(self):
        import numpy as np
        from cfd.breakdown import breakdown
        from cfd.case import RHO
        # one 1 m x 1 m face on the top of a body (z = 1), OpenFOAM normal into the solid (-z)
        pts = np.array([[0, 0, 1], [0, 1, 1], [1, 1, 1], [1, 0, 1]], float)
        with tempfile.TemporaryDirectory() as td:
            np.savez(Path(td) / "surface.npz", points=pts, face_sizes=np.array([4]),
                     face_conn=np.array([0, 1, 2, 3]), p=np.array([0.0]),
                     wallShearStress=np.array([[-2.0, 0.0, 0.0]]))
            out = breakdown(td)
        self.assertAlmostEqual(out["total"]["drag_N"], 2.0 * RHO * 2.0, places=6)


@unittest.skipUnless(HAVE_GEOM, "needs numpy")
class TestFloorFences(unittest.TestCase):
    """Step 2C: RV-FLOOR-FENCE built from App. 1 §7, and the fence variants kept inside it."""

    def test_rv_floor_fence_matches_the_text_at_sample_points(self):
        from carscript import rv_floor as rv
        from carscript.geometry import box
        v = rv.rv_floor_fence()

        def inside(x, y, z):
            return (v ^ box(x - 1, x + 1, y - 1, y + 1, z - 1, z + 1)).volume() > 7.9
        self.assertTrue(inside(1000, 400, 100))       # behind the front arc §7.1f
        self.assertFalse(inside(600, 400, 100))       # ahead of §7.1f
        self.assertFalse(inside(500, 560, 50))        # in the lobe, but ahead of the §7.4 line
        self.assertFalse(inside(700, 450, 20))        # below the §5.8 plane (§7.6)
        self.assertFalse(inside(1750, 400, 100))      # behind XF=1700 (§7.1b)

    def test_fence_variants_stay_legal(self):
        from carscript import donor_floor as D
        for key, p in D.VARIANTS.items():
            fences, info = D.donor_fences(p)
            if fences is None:
                continue
            for f in info["fences"]:
                self.assertLessEqual(f["max_angle_to_X_deg"], 50.0, key)        # Art. 3.5.2 a ii
            self.assertLess(info["fence_removed_by_RV_FLOOR_FENCE_litres"], 0.05, key)

    def test_wing_variants_stay_in_rv_fw_profiles(self):
        from cfd import floor_alone as F
        from carscript import geometry as g, preflight as P, dims as D
        before = dict(D.DIMS)
        for w in F.WING_VARIANTS:
            with F.wing_dims(w):
                ok, n = P.fw_profiles_ok(g.front_wing(22.0, profiles_only=True))
                ok_b, n_b = P.fw_endplate_ok(g.front_wing(22.0), g.front_wing(22.0, profiles_only=True))
            self.assertTrue(ok, f"{w}: {n} points outside RV-FW-PROFILES")
            self.assertTrue(ok_b, f"{w}: {n_b} points outside RV-FW-EP / RV-FW-TIP")
        self.assertEqual(D.DIMS, before)

    def test_front_wing_sweep_is_built(self):
        # D-99: the main plane's leading edge follows the A1-21.10 line at every span station,
        # and the flap sits behind it, not on top of it
        import math as _m
        import numpy as np
        from carscript import geometry as g
        from carscript.dims import dim
        with _OldWing():
            w = g.front_wing(22.0, profiles_only=True).rotate([90, 0, 0])
        for y in (0.0, 200.0, 500.0, 640.0, 800.0, 890.0):
            pieces = sorted(np.asarray(p)[:, 0].min() for p in w.slice(y).to_polygons())
            self.assertAlmostEqual(pieces[0], dim("fw_le_x_at_y0") + dim("fw_sweep") * y, delta=1.0, msg=y)
        sec = sorted((np.asarray(p)[:, 0].min(), np.asarray(p)[:, 0].max()) for p in w.slice(0.0).to_polygons())
        main_te = dim("fw_le_x_at_y0") + dim("fw_main_chord") * _m.cos(_m.radians(dim("fw_main_angle_deg")))
        self.assertGreater(sec[1][0], main_te - 30.0)   # flap leading edge at the slot, not mid-chord

    def test_r2_sees_faces_between_vertices(self):
        # D-99: the wing as built before D-99 has vertices only at the element ends and passed R2;
        # its centre part leaves RV-FW-PROFILES between them
        from carscript import geometry as g, preflight as P, dims as D
        old = D.DIMS["fw_sweep_exact"]
        with _OldWing():
            try:
                D.DIMS["fw_sweep_exact"] = (False, "D-99")
                ok, n = P.fw_profiles_ok(g.front_wing(22.0, profiles_only=True))
            finally:
                D.DIMS["fw_sweep_exact"] = old
            self.assertFalse(ok)
            self.assertTrue(P.fw_profiles_ok(g.front_wing(22.0, profiles_only=True))[0])

    def test_flap_range_legal_with_margin(self):
        # D-102: every planned flap angle lies in the narrowed range, the range's top passes R2
        # with the stated 1.0 deg margin, and the next degree up fails it
        from carscript import geometry as g, preflight as P, dims as D
        lo, hi = D.PARAMS["fw_flap_angle"]["train"]
        self.assertEqual((lo, hi), (12.0, 22.0))
        for name in ("design.csv", "reserve.csv"):
            for row in csv.DictReader(open(RACECAR / name)):
                self.assertTrue(lo <= float(row["fw_flap_angle"]) <= hi, (name, row["case_id"]))
        self.assertTrue(P.fw_profiles_ok(g.front_wing(hi, profiles_only=True))[0])
        self.assertTrue(P.fw_profiles_ok(g.front_wing(lo, profiles_only=True))[0])
        self.assertFalse(P.fw_profiles_ok(g.front_wing(hi + 1.5, profiles_only=True))[0])

    def test_front_wing_meets_art_3_9_1(self):
        # D-103: the lofted wing passes R2, R2b and every clause R2c checks at both ends of the flap
        # range; the wing used up to h05d_wfix fails R2c (3.9.1 h, i, j, k, l)
        from carscript import geometry as g, preflight as P, dims as D
        from carscript.art391 import fw_sections_ok
        old = D.DIMS["fw391"]
        try:
            D.DIMS["fw391"] = (True, "D-103")
            for a in (12.0, 22.0):
                prof = g.front_wing(a, profiles_only=True)
                self.assertEqual(P.fw_profiles_ok(prof), (True, 0), a)
                self.assertEqual(P.fw_endplate_ok(g.front_wing(a), prof), (True, 0), a)
                self.assertEqual(fw_sections_ok(a), (True, {}), a)
            self.assertFalse(P.fw_profiles_ok(g.front_wing(23.5, profiles_only=True))[0])
            D.DIMS["fw391"] = (False, "D-103")
            ok, n = fw_sections_ok(22.0)
        finally:
            D.DIMS["fw391"] = old
        self.assertFalse(ok)
        self.assertTrue({"h", "i", "j", "k", "l"} <= set(n), n)

    def test_d104_whole_car_fixes(self):
        # D-104 with D-103 on revision D: Art. 3.14.1 g, 3.6.4 a, 3.10.2 b / A1-33.1, 10.10.1, R3 on the
        # donor floor, and H0.3 on the nominal car
        import numpy as np
        from matplotlib.path import Path as MplPath
        from carscript import geometry as g, dims as D, preflight as P
        from carscript.check import check_one
        keys = ("fw391", "d104", "d104_track")
        old = {k: D.DIMS[k] for k in keys}
        rev = D.SHAPE_REVISION
        try:
            D.SHAPE_REVISION = "D"
            for k in keys:
                D.DIMS[k] = (True, "test")
            for key in ("susp_front", "susp_rear"):
                for _, _, _, c, t in D.dim(key):
                    self.assertLessEqual(c / max(t, math.ceil(c / D.dim("susp_aspect_d104"))), 3.5)
            x, y, z, al, ac, az, face = D.dim("mirror_d104")
            slope = math.tan(math.radians(90 - face))
            body = g.Manifold.sphere(1.0, 48).scale([ac, al, az]).rotate([0, 0, -(90 - face)]).translate([x, y, z])
            v = np.asarray(body.to_mesh().vert_properties)[:, :3]
            z0 = D.dim("mirror_box_z0_d104")
            self.assertTrue((np.abs(v[:, 0] - (x + (v[:, 1] - y) * slope)) <= 37.5).all())
            self.assertTrue(((v[:, 1] >= y - 80) & (v[:, 1] <= y + 80) & (v[:, 2] >= z0) & (v[:, 2] <= z0 + 80)).all())
            hw, px0, pa, pb, pz0, pz1 = D.dim("rw_pylon_d104")
            self.assertLessEqual(2 * hw, 25.0)
            rv = MplPath([(-50, 250), (-50, 580), (50, 860), (300, 860), (300, 725), (160, 250)])
            self.assertTrue(rv.contains_points([(px0, pz0), (pa, pz0), (pb, pz1), (px0, pz1)]).all())
            for front, w, rim, lim in ((True, "tyre_width_front", 335.3, 635.0), (False, "tyre_width_rear", 429.3, 548.0)):
                self.assertLess(g.tyre_outer_y(front) - D.dim(w) / 2 - rim / 2, lim)
            self.assertTrue(P.diffuser_ok(215.0)[0])
            r = check_one(dict(D.NOMINAL))
            self.assertTrue(r["pass"], r["fails"])
        finally:
            D.SHAPE_REVISION = rev
            for k in keys:
                D.DIMS[k] = old[k]
            P._DONOR_R3 = None

    def test_front_endplate_in_rv_fw_ep_and_tip(self):
        # D-100: the endplate lies in RV-FW-EP / RV-FW-TIP; the box used before D-100 does not
        from carscript import geometry as g, preflight as P, dims as D
        self.assertEqual(P.fw_endplate_ok(g.front_wing(22.0), g.front_wing(22.0, profiles_only=True)), (True, 0))
        old = D.DIMS["fw_endplate_legal"]
        with _OldWing():
            self.assertEqual(P.fw_endplate_ok(g.front_wing(22.0), g.front_wing(22.0, profiles_only=True)), (True, 0))
            try:
                D.DIMS["fw_endplate_legal"] = (None, "D-100")
                ok, n = P.fw_endplate_ok(g.front_wing(22.0), g.front_wing(22.0, profiles_only=True))
            finally:
                D.DIMS["fw_endplate_legal"] = old
        self.assertFalse(ok)

    def test_side_gap_variants_keep_art_3_5_1(self):
        from carscript import donor_floor as D, rv_floor as rv
        base = D.legality(D.donor_floor(D.DONOR_T17)[0] ^ rv.rv_floor_body())
        for key, p in D.VARIANTS.items():
            if not p.get("side_gap"):
                continue
            out = D.legality(D.donor_floor(p)[0] ^ rv.rv_floor_body())
            self.assertLess(out["a_volume_outside_RV_litres"], 1e-6, key)
            self.assertEqual(out["b_uncovered_from_below_mm2"], 0.0, key)
            self.assertEqual(out["c_RS_FLOOR_REAR_uncovered_from_side_mm2"], 0.0, key)
            self.assertLessEqual(out["d_RS_FLOOR_MID_not_on_Z0_mm2"], base["d_RS_FLOOR_MID_not_on_Z0_mm2"] + 0.5, key)

    def test_revision_d_arm_incidence_inside_art_3_14_1_h(self):
        """D-81: each fairing is turned about its load line to its listed incidence, which lies inside
        Art. 3.14.1 h (front 0..10 nose down, rear -10..10), at every corner of the ride heights."""
        import math
        import numpy as np
        from carscript import geometry as g
        from carscript.dims import dim, NOMINAL, PARAMS
        for table in ("susp_incidence_d", "susp_incidence_e"):    # D-81 and D-92 (revision E)
            self._arm_incidence_table(dim(table))

    def _arm_incidence_table(self, inc):
        import math
        import numpy as np
        from carscript import geometry as g
        from carscript.dims import dim, NOMINAL, PARAMS
        lo_hi = {"susp_front": (0.0, 10.0), "susp_rear": (-10.0, 10.0)}
        for hf in (PARAMS["front_ride_height"]["train"][0], NOMINAL["front_ride_height"], PARAMS["front_ride_height"]["train"][1]):
            for hr in (PARAMS["rear_ride_height"]["train"][0], NOMINAL["rear_ride_height"], PARAMS["rear_ride_height"]["train"][1]):
                alpha = math.degrees(math.atan2(hr - hf, dim("wheelbase")))
                for key, xc, width in (("susp_front", 0.0, dim("tyre_width_front")),
                                       ("susp_rear", dim("wheelbase"), dim("tyre_width_rear"))):
                    zc = dim("tyre_diameter") / 2 - dim("tyre_squash")
                    yc = dim("tyre_outer_y") - width / 2
                    for name, pin, pout, chord, thick in dim(key):
                        a = g._body_to_ground(pin, alpha, hf)
                        b = np.array([xc + pout[0], yc + pout[1], zc + pout[2]], float)
                        target = inc[f"{key}.{name}"]
                        lo, hi = lo_hi[key]
                        self.assertTrue(lo <= target <= hi, name)
                        t, u, v = g._member_frame(a, b, g._phi_for_incidence(a, b, target, alpha))
                        self.assertAlmostEqual(g.member_incidence(u, alpha), target, places=6)
                        self.assertAlmostEqual(float(np.dot(u, t)), 0.0, places=9)   # still normal to the load line

    def test_revision_d_floor_is_the_donor_floor_and_legal(self):
        from carscript import donor_floor as D, rv_floor as rv
        f = D.donor_floor(dict(D.DONOR_T17, tail_cut=False))[0]
        base = D.donor_floor(D.DONOR_T17)[0]
        self.assertLess(abs(f.volume() - base.volume()), 10.0)        # mm³: the same solid
        out = D.legality(f ^ rv.rv_floor_body())
        self.assertLess(out["a_volume_outside_RV_litres"], 1e-6)
        self.assertEqual(out["b_uncovered_from_below_mm2"], 0.0)
        self.assertEqual(out["c_RS_FLOOR_REAR_uncovered_from_side_mm2"], 0.0)

    def test_revision_f_is_b1_on_d_and_legal(self):
        """D-94: revision F is revision D plus B1 only (revision E dropped); the sidepod nose is
        lower than D-64 and no wider, the top rises steadily to XF 2000, and the car passes."""
        import numpy as np

        import carscript.dims as dims
        from carscript.check import check_one, corner_sets
        from carscript.geometry import build_car

        old = dims.SHAPE_REVISION
        try:
            dims.SHAPE_REVISION = "F"
            self.assertTrue(dims.has("D") and dims.has("F"))
            self.assertFalse(dims.has("E"))          # the dropped arms are not carried
            body = build_car(dims.NOMINAL, half=True)["body"]
            corners = list(corner_sets())
            for p in (dims.NOMINAL, corners[0], corners[-1]):
                r = check_one(p, body.volume())
                self.assertTrue(r["pass"], (p, r["fails"]))
            # the loft as built: section tops, bottoms and widths every 20 mm, F against D
            from carscript.geometry import sidepods
            def sections(rev):
                dims.SHAPE_REVISION = rev
                m = sidepods()
                out = []
                for x in np.arange(1110.0, 3550.0, 20.0):
                    v = np.asarray(m.trim_by_plane([1, 0, 0], x).trim_by_plane([-1, 0, 0], -(x + 1.0))
                                   .to_mesh().vert_properties)[:, :3]
                    v = v[v[:, 1] > 0]
                    out.append((v[:, 2].max(), v[:, 2].min(), v[:, 1].min(), v[:, 1].max()))
                return np.array(out)
            d, f = sections("D"), sections("F")
            dims.SHAPE_REVISION = "F"
            xs = np.arange(1110.0, 3550.0, 20.0)
            self.assertTrue(np.all(f[:, 0] <= d[:, 0] + 1.0))                     # top: lower or equal
            self.assertTrue(np.all(np.abs(f[:, 2:] - d[:, 2:]) < 1.0))              # widths unchanged
            self.assertTrue(np.all(np.abs(f[xs >= 2000] - d[xs >= 2000]) < 1.0))    # XF 2000 on unchanged
            self.assertTrue(np.all(np.diff(f[xs <= 1990, 0]) > 0))                 # the top rises steadily
        finally:
            dims.SHAPE_REVISION = old

    def test_wheel_benchmark_is_the_published_a2(self):
        """Wheel layer (D-88): the A2 from its published dimensions; the step footprint matches
        L-W3 Table 6.1 (44 x 129 mm at 0.0028 D), which checks the derived 40 mm shoulder."""
        from cfd import wheel_benchmark as wb
        s, zc = wb.wheel_solid(wb.VARIANTS["w1"]["sink"])
        x0, y0, z0, x1, y1, z1 = s.bounding_box()
        self.assertAlmostEqual(x1 - x0, 0.416, places=4)
        self.assertAlmostEqual(y1 - y0, 0.191, places=4)
        self.assertAlmostEqual(-z0, 0.008 * 416 / 720, places=4)          # the car's sink, scaled
        s2, _ = wb.wheel_solid(0.0, 0.0028 * wb.D)
        fx0, fy0, fx1, fy1 = s2.trim_by_plane([0, 0, -1], -0.0005).project().bounds()
        self.assertAlmostEqual(fx1 - fx0, 0.0439, delta=0.002)
        self.assertAlmostEqual(fy1 - fy0, 0.1293, delta=0.002)
        self.assertEqual(len(wb.THETA_CHECK), len(wb.CP_MEASURED))


@unittest.skipUnless(HAVE_GEOM, "manifold3d / trimesh / scipy not installed")
class FieldMap(unittest.TestCase):
    """D-108: the map from any case's surface to the reference car (studies/racecar/field-map.md)."""

    MOVED = {"front_ride_height": 18.0, "rear_ride_height": 125.0, "fw_flap_angle": 12.5,
             "rw_flap_angle": 48.0, "diffuser_exit_height": 215.0}

    @classmethod
    def setUpClass(cls):
        import numpy as np
        from cfd import field_map as fm

        cls.np, cls.fm = np, fm
        cls.ref = fm.Shape(max_edge=0.02)
        cls.case = fm.Shape(cls.MOVED, max_edge=0.02)

    def _surface_points(self, shape, n=20000, seed=0):
        """Random points on the shape's built surface, with the piece each lies on."""
        np = self.np
        rng = np.random.default_rng(seed)
        tri, own = shape.surface.tri0, shape.surface.owner0
        area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        i = rng.choice(len(tri), n, p=area / area.sum())
        w = rng.dirichlet([1, 1, 1], n)
        return (tri[i] * w[:, :, None]).sum(1), own[i].astype(int)

    def test_nearest_point_is_exact(self):
        np, fm = self.np, self.fm
        rng = np.random.default_rng(1)
        tri = rng.random((300, 3, 3)) * [1.0, 1.0, 0.2]
        tri[:, 1:] = tri[:, :1] + 0.15 * (tri[:, 1:] - 0.5)
        soup = fm.Soup(tri, np.arange(300), 0.03)
        p = rng.random((400, 3)) * [1.0, 1.0, 0.2]
        d, own, near, _ = soup.nearest(p)
        brute = np.array([[np.linalg.norm(fm._closest_on_triangle(q[None], t[None, 0], t[None, 1], t[None, 2]) - q)
                           for t in tri] for q in p])
        np.testing.assert_allclose(d, brute.min(1), atol=1e-12)
        np.testing.assert_allclose(np.linalg.norm(near - p, axis=1), d, atol=1e-12)
        self.assertTrue((brute[np.arange(400), own] <= brute.min(1) + 1e-12).all())

    def test_the_split_out_flaps_are_the_scripts_flaps(self):
        from carscript import geometry as g

        fm = self.fm
        for angle in (12.0, 22.0):
            flap = fm.front_flap_solid(angle)
            self.assertGreater(flap.volume(), 1e5)
            self.assertLess((flap - g.front_wing(angle)).volume(), 1e-3 * flap.volume())
        for angle in (20.0, 50.0):
            flap = fm.rear_flap_solid(angle)
            self.assertLess((flap - g.rear_wing(angle)).volume(), 1e-6 * flap.volume())
            self.assertLess((g.rear_wing(angle) - g.rear_wing(35.0) - flap).volume(), 1e-6 * flap.volume())

    def test_every_piece_is_found_on_the_built_surface(self):
        np = self.np
        for shape in (self.ref, self.case):
            self.assertEqual(sorted(np.unique(shape.surface.owner0).tolist()), list(range(len(shape.labels))))
            self.assertEqual(len(shape.labels), 5 + 12)

    def test_member_frames_are_the_scripts(self):
        """Each built member, in its own frame, is its section pushed along the load line."""
        np, fm = self.np, self.fm
        from carscript import geometry as g

        car = g.build_car(self.MOVED, half=True, detail=True)
        frames = fm.member_frames(dict(self.MOVED), self.case.alpha_deg, car["_nudge"])
        for (name, a, u, v, t, length), (name2, solid) in zip(frames, car["_members"]):
            self.assertEqual(name, name2)
            s = (fm._triangles(solid).reshape(-1, 3) * 1e3 - a) @ np.column_stack([u, v, t])
            self.assertLess(np.abs(s[:, 1]).max(), 26.0)                    # half the thickest fairing (50 mm)
            self.assertGreater(s[:, 2].min(), -40.0 - 1e-3)                 # the burial (D-60)
            self.assertLess(s[:, 2].max(), length + 1e-3)

    def test_the_reference_car_maps_to_itself(self):
        np, fm = self.np, self.fm
        p, lab = self._surface_points(self.ref)
        np.testing.assert_allclose(fm.carry(p, lab, self.ref, self.ref), p, atol=1e-12)

    def test_there_and_back(self):
        np, fm = self.np, self.fm
        p, lab = self._surface_points(self.case)
        there = fm.carry(p, lab, self.case, self.ref)
        np.testing.assert_allclose(fm.carry(there, lab, self.ref, self.case), p, atol=1e-12)
        self.assertGreater(np.abs(there - p).max(), 0.01)                   # and it did move something

    def test_carried_points_land_on_the_other_surface(self):
        """All four shape parameters changed: points of every piece land on the case's own built
        surface, except near the lines where pieces meet."""
        np, fm = self.np, self.fm
        p, lab = self._surface_points(self.ref, 40000)
        d = self.case.locate(fm.carry(p, lab, self.ref, self.case))[0]
        on = d <= fm.ON_SURFACE
        self.assertGreater(on.mean(), 0.98)
        for piece in (fm.BODY, fm.FRONT_WING, fm.FRONT_FLAP, fm.REAR_FLAP, fm.FIXED):
            self.assertGreater(on[lab == piece].mean(), 0.95, self.ref.labels[piece])
        self.assertGreater(on[lab >= fm.MEMBER0].mean(), 0.80)
        self.assertLess(np.quantile(d[on], 0.99), 1e-5)                      # on means on, not merely near

    def test_vectors_turn_with_their_piece(self):
        """The reference surface's own normals, carried as vectors, are the case's normals there."""
        np, fm = self.np, self.fm
        p, lab = self._surface_points(self.ref, 20000, seed=3)
        n_ref = self.ref.locate(p)[3]
        d, _, _, n_case = self.case.locate(fm.carry(p, lab, self.ref, self.case))
        carried = fm.carry_vectors(n_ref, p, lab, self.ref, self.case)
        np.testing.assert_allclose(np.linalg.norm(carried, axis=1), 1.0, atol=1e-9)
        ok = d <= 1e-6
        cos = (carried[ok] * n_case[ok]).sum(1)
        self.assertGreater(np.mean(cos > 0.999), 0.97)                       # edges aside, where the normal jumps

    def test_values_keep_to_their_side_of_a_thin_part(self):
        """A value that is +1 on faces looking up and -1 on faces looking down survives the trip to
        the reference car and back; picked by distance alone it does not."""
        np, fm = self.np, self.fm
        ref = fm.grid_faces(self.ref, 0.02, seed=0)
        case = fm.grid_faces(self.case, 0.02, seed=1)
        link = fm.Link(ref, case)
        cp = fm.two_sides(case)
        lost = {}
        for sides in (True, False):
            link.match(sides)
            again = link.to_case(link.to_reference(cp))
            self.assertFalse(np.isnan(again).any())
            lost[sides] = abs(2 * ((again - cp) * case.area_vec[:, 2]).sum())
        self.assertLess(lost[True], 0.25 * lost[False])
        self.assertGreater(link.open.mean(), 0.95)
        self.assertEqual(link.vectors_to_reference(case.area_vec).shape, (len(ref.centres), 3))

    def test_a_surface_whose_area_vectors_point_inward_is_matched_the_same(self):
        np, fm = self.np, self.fm
        out = fm.grid_faces(self.case, 0.03, seed=2)
        inward = fm.Faces(self.case, out.centres, -out.area_vec)
        np.testing.assert_allclose(inward.normal, out.normal)

    def test_the_check_shapes_are_the_ones_written_down(self):
        shapes = self.fm.check_shapes()
        self.assertEqual(len(shapes), 1 + 40 + 24)
        self.assertEqual([n for n, _ in shapes[1:4]], ["c215", "c099", "c179"])


HAVE_SKLEARN = HAVE_GEOM and importlib.util.find_spec("sklearn") is not None


@unittest.skipUnless(HAVE_SKLEARN, "manifold3d / trimesh / scipy / scikit-learn not installed")
class FieldModelMaths(unittest.TestCase):
    """D-110: the reduced field model (studies/racecar/field-model.md). The parts that need no car."""

    @classmethod
    def setUpClass(cls):
        import numpy as np
        from cfd import field_model as M

        cls.np, cls.M = np, M

    def test_face_geometry_is_the_breakdowns(self):
        np = self.np
        from cfd.breakdown import face_geometry

        rng = np.random.default_rng(0)
        sizes = rng.integers(3, 7, 200).astype(np.int32)
        points = rng.random((sizes.sum(), 3))
        conn = rng.permutation(sizes.sum()).astype(np.int32)
        av, cen = self.M.face_geometry(points, sizes, conn)
        av0, cen0 = face_geometry(points, sizes, conn)
        np.testing.assert_allclose(av, av0, atol=1e-14)
        np.testing.assert_allclose(cen, cen0, atol=1e-14)

    def test_a_rejected_case_gives_its_place_to_the_reserve_case_that_ran(self):
        M = self.M
        first = [c for c, _, _ in M.plan(3)]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "dataset"
            for cid, files in ((first[0], {"summary.json": {"kept_files_verified": True, "h0_m": 0.32}}),
                               (first[1], {"rejected.json": {"replaced_by": "r000"}}),
                               ("r000", {"summary.json": {"kept_files_verified": True, "h0_m": 0.25}}),
                               (first[2], {"summary.json": {"kept_files_verified": True, "excluded": "average misses D-105"}})):
                (d / cid).mkdir(parents=True)
                for name, body in files.items():
                    (d / cid / name).write_text(json.dumps(body))
            got = M.finished_cases(tmp, 3)
            self.assertEqual([c for c, _ in got], [first[0], "r000"])            # the excluded case stays out
            self.assertEqual(got[1][1], M.plan(3)[1][1])                         # the reserve case takes the split
            self.assertEqual(M.one_mesh(tmp, [c for c, _ in got]), [0.25, 0.32])
            with self.assertRaises(SystemExit):
                M.run(tmp, Path(tmp) / "out", first=3)                            # too few cases, and two mesh sizes

    def test_the_held_out_cases_stay_closed_unless_asked_for(self):
        """test_in and test_out are the study's build and bound pool: a run on real cases must not read
        their answers by default. Made-up cases are scored."""
        from unittest import mock

        np, M = self.np, self.M
        plan = M.plan(12)
        self.assertTrue(any(s != "train" for _, s, _ in plan))
        for made, opened, want in ((False, False, set()), (False, True, {"test"}), (True, False, {"test"})):
            seen = set()

            def score(job):
                seen.add("train" if job[2].startswith("training") else "test")
                raise KeyboardInterrupt                               # one look is enough

            with tempfile.TemporaryDirectory() as tmp:
                for cid, _, _ in plan:
                    (Path(tmp) / "dataset" / cid).mkdir(parents=True)
                    (Path(tmp) / "dataset" / cid / "summary.json").write_text(json.dumps(
                        {"kept_files_verified": True, "h0_m": 0.32, **({"made_up": "yes"} if made else {})}))
                ref = mock.Mock(centres=np.zeros((4, 3)), area=np.ones(4))
                rng = np.random.default_rng(0)
                train = [(c, p) for c, s, p in plan if s == "train"]
                infos = [{"case_id": c, "params": p, "CDA_m2": rng.random(), "CLA_m2": rng.random(), "fields": "mean",
                          "faces": 4, "covered_share": 0.0} for c, p in train]
                snap = rng.random((len(train), 16)).astype(np.float32)
                with mock.patch.object(M, "reference_faces", return_value=ref), mock.patch.object(M, "map_cases", return_value=[]), \
                        mock.patch.object(M, "load_rows", return_value=(snap, infos)), mock.patch.object(M, "_score_one", score), \
                        mock.patch.object(M, "peak_mb", return_value=0.0):
                    try:
                        M.run(tmp, Path(tmp) / "out", first=12, open_held_out=opened, cv=False)
                    except (KeyboardInterrupt, FileNotFoundError):
                        pass
            self.assertEqual(seen, want)

    def test_patterns_are_orthonormal_and_rebuild_the_table(self):
        np, M = self.np, self.M
        rng = np.random.default_rng(1)
        snap = rng.normal(size=(12, 300)).astype(np.float32)
        w = rng.random(300) + 0.5
        mean, lam, weights, vec = M.pod(snap, (0, 300), w)
        self.assertEqual(len(lam), 11)                                   # the mean takes one direction
        modes = M.patterns(snap, (0, 300), mean, lam, vec, np.arange(11)).astype(float)
        np.testing.assert_allclose((modes * w) @ modes.T, np.eye(11), atol=1e-5)
        np.testing.assert_allclose(mean + weights @ modes, snap, atol=1e-4)

    def test_leave_one_out_in_closed_form_is_leave_one_out(self):
        np, M = self.np, self.M
        from sklearn.gaussian_process import GaussianProcessRegressor

        rng = np.random.default_rng(2)
        x = rng.uniform(-1, 1, (25, 5))
        y = np.sin(2 * x[:, 0]) + 0.5 * x[:, 1] ** 2 + 0.05 * rng.normal(size=25)
        gp = GaussianProcessRegressor(M._kernel(5), normalize_y=True, random_state=0).fit(x, y)
        miss = []
        for i in range(25):
            k = np.arange(25) != i
            # the kernel's settings held, and y scaled as in the full fit: what the closed form assumes
            ys = (y - y.mean()) / y.std()
            one = GaussianProcessRegressor(gp.kernel_, optimizer=None).fit(x[k], ys[k])
            miss.append(ys[i] - one.predict(x[i:i + 1])[0])
        self.assertAlmostEqual(M.loo_ratio(gp), float(np.mean(np.square(miss)) / (25 / 24) ** 2), places=6)
        self.assertLess(M.loo_ratio(gp), 0.5)

    def test_cross_validation_tells_a_weight_that_follows_the_parameters_from_noise(self):
        np, M = self.np, self.M
        rng = np.random.default_rng(4)
        x = rng.uniform(-1, 1, (120, 5))
        self.assertLess(M.cv_ratio(x, np.sin(2 * x[:, 0]) + x[:, 1] * x[:, 3]), 0.05)
        self.assertGreaterEqual(M.cv_ratio(x, rng.normal(size=120)), 1.0)     # nothing to learn: no better than the mean

    def test_a_pattern_that_follows_the_parameters_is_kept_and_noise_is_dropped(self):
        np, M = self.np, self.M
        rng = np.random.default_rng(3)
        n_ref, n = 50, 80
        area = rng.random(n_ref) + 0.5
        params = [{k: rng.uniform(*M.PARAMS[k]["train"]) for k in M.NAMES} for _ in range(n + 5)]
        u = np.array([M.unit(p) for p in params])
        shapes = rng.normal(size=(3, 4 * n_ref))
        table = (1.0 + np.outer(np.sin(2 * u[:, 0]), shapes[0]) + np.outer(u[:, 1] * u[:, 3], shapes[1])
                 + 0.3 * np.outer(rng.normal(size=n + 5), shapes[2])).astype(np.float32)      # the third follows nothing
        force = np.column_stack([u[:, 0], u[:, 1] ** 2])
        model = M.FieldModel().fit(table[:n], params[:n], area, force[:n])
        s = model.summary()
        for block in ("cp", "cf"):                  # the two that follow the parameters carry the most and are kept;
            self.assertEqual(s[block]["kept"][:2], [0, 1])     # the third is mostly noise and may pass by chance
            self.assertLessEqual(s[block]["patterns_kept"], 3)
        clean = 1.0 + np.outer(np.sin(2 * u[:, 0]), shapes[0]) + np.outer(u[:, 1] * u[:, 3], shapes[1])
        for i in range(n, n + 5):
            cp, cf = model.predict(params[i])
            self.assertEqual((cp.shape, cf.shape), ((n_ref,), (n_ref, 3)))
            got = np.concatenate([cp, cf.ravel()])
            self.assertLess(np.abs(got - clean[i]).max(), 0.5 * np.abs(clean[i] - table[:n].mean(0)).max())
        with tempfile.TemporaryDirectory() as tmp:
            model.info = {"reference": "x"}
            model.save(Path(tmp) / "model.npz")
            again = M.FieldModel.load(Path(tmp) / "model.npz")
            np.testing.assert_allclose(again.predict(params[n])[0], model.predict(params[n])[0], rtol=1e-9, atol=1e-9)
            self.assertAlmostEqual(again.predict_forces_alone(params[n])["CDA_m2"], model.predict_forces_alone(params[n])["CDA_m2"], places=9)


@unittest.skipUnless(HAVE_SKLEARN, "manifold3d / trimesh / scipy / scikit-learn not installed")
class FieldModelFiles(unittest.TestCase):
    """D-110: made-up cases in the batch's file format, read back and carried through the map."""

    MOVED = FieldMap.MOVED

    @classmethod
    def setUpClass(cls):
        import numpy as np
        from cfd import field_map as fm
        from cfd import field_model as M

        cls.np, cls.fm, cls.M = np, fm, M
        cls.ref_shape, cls.shape = fm.Shape(max_edge=0.02), fm.Shape(cls.MOVED, max_edge=0.02)
        cls.ref = fm.grid_faces(cls.ref_shape, 0.03, seed=0)
        cls.faces = fm.grid_faces(cls.shape, 0.03, seed=1)
        cls.cp, cls.cf = M.made_up_fields(cls.faces, cls.MOVED)

    def test_a_written_case_reads_back_as_it_was_made(self):
        np, M = self.np, self.M
        with tempfile.TemporaryDirectory() as tmp:
            s = M.write_case(Path(tmp) / "x", "x", self.faces, self.cp, self.cf, self.MOVED)
            case = M.read_case(Path(tmp) / "x", shape=self.shape)
            self.assertTrue(case.mean)
            np.testing.assert_allclose(case.faces.centres, self.faces.centres, atol=2e-6)       # 32-bit points
            np.testing.assert_allclose(case.area_vec, -self.faces.area_vec, atol=1e-7)          # saved into the solid
            np.testing.assert_allclose(case.faces.normal, self.faces.normal, atol=1e-3)         # and matched from outside
            np.testing.assert_allclose(case.cp, self.cp, atol=1e-5)
            np.testing.assert_allclose(case.cf, self.cf, atol=1e-7)
            cda, cla = M.forces(case.area_vec, case.cp, case.cf)
            self.assertAlmostEqual(cda, s["forces"]["all"]["CDA_m2"], places=4)
            self.assertAlmostEqual(cla, s["forces"]["all"]["CLA_m2"], places=4)
            # a case that kept the last iteration only is refused unless asked for
            z = dict(np.load(Path(tmp) / "x" / "surface.npz"))
            del z["pMean"], z["wallShearStressMean"]
            np.savez(Path(tmp) / "x" / "surface.npz", **z)
            with self.assertRaises(M.NotAveraged):
                M.read_case(Path(tmp) / "x", shape=self.shape)
            self.assertFalse(M.read_case(Path(tmp) / "x", shape=self.shape, allow_last=True).mean)

    def test_the_made_up_fields_change_with_every_parameter_that_moves_the_surface(self):
        np, M = self.np, self.M
        base = M.made_up_fields(self.faces, self.MOVED)[0]
        for name in M.NAMES:
            other = M.made_up_fields(self.faces, dict(self.MOVED, **{name: self.MOVED[name] * 1.1}))[0]
            if name == "diffuser_exit_height":      # it does not change the shape in revision D, nor the field
                np.testing.assert_array_equal(other, base)
            else:
                self.assertGreater(np.abs(other - base).max(), 1e-3)

    def test_one_way_link_is_the_first_half_of_the_full_link(self):
        np, fm = self.np, self.fm
        full, half = fm.Link(self.ref, self.faces), fm.Link(self.ref, self.faces, back=False)
        np.testing.assert_array_equal(half.from_case, full.from_case)
        np.testing.assert_array_equal(half.open, full.open)
        np.testing.assert_array_equal(half.to_reference(self.cp), full.to_reference(self.cp))

    def test_vectors_come_back_turned_with_their_piece(self):
        np, fm = self.np, self.fm
        same = fm.Link(self.ref, self.ref)
        v = self.M.made_up_fields(self.ref, dict(self.fm.NOMINAL))[1]
        again = same.vectors_to_case(same.vectors_to_reference(v))      # a few faces at edges read a neighbour
        self.assertLess(np.mean(np.abs(again - v).max(1) > 1e-12), 1e-3)
        link = fm.Link(self.ref, self.faces)
        back = link.vectors_to_case(self.ref.normal)          # the reference car's normals, on the moved car
        cos = (back * self.faces.normal).sum(1)[link.matched]
        self.assertGreater(np.mean(cos > 0.9), 0.9)                                     # coarse faces: edges aside
        body = link.matched & (self.faces.labels == fm.BODY)
        turned = link.vectors_to_case(np.tile([1.0, 0.0, 0.0], (len(self.ref.centres), 1)))[body]
        a = self.shape.alpha - self.ref_shape.alpha        # the body's pitch against the reference car
        np.testing.assert_allclose(turned, np.tile([np.cos(a), 0.0, np.sin(a)], (len(turned), 1)), atol=1e-12)

    def test_forces_follow_the_breakdowns_signs(self):
        """A uniform pressure coefficient on a closed half car presses on the cut faces only; friction
        against the flow drags the car back."""
        np, M = self.np, self.M
        av = -self.faces.normal * self.faces.area[:, None]
        cda, _ = M.forces(av, np.zeros(len(av)), self.cf)
        self.assertGreater(cda, 0.0)


@unittest.skipUnless(HAVE_SKLEARN and os.environ.get("RACECAR_SLOW_TESTS"), "set RACECAR_SLOW_TESTS=1 (about 10 minutes)")
class FieldModelEndToEnd(unittest.TestCase):
    def test_eight_made_up_cases_from_files_to_scores(self):
        from cfd import field_model as M

        with tempfile.TemporaryDirectory() as tmp:
            made = M.make_up(Path(tmp), first=8, h=0.05)
            self.assertEqual(len(made), 8)
            r = M.run(Path(tmp), Path(tmp) / "out", first=8, h=0.05)
            self.assertEqual(r["training_cases"] + r["held_out_cases"], 8)
            self.assertEqual(r["fields_used"], ["mean"])
            for name in ("the map alone", f"{r['training_cases']} training cases"):
                self.assertIn(name, r["scores"])
            self.assertTrue((Path(tmp) / "out" / "model.npz").exists())
            p = M.predict(Path(tmp) / "out", {"rear_ride_height": 100.0}, h=0.05)
            self.assertTrue(math.isfinite(p["CDA_m2"]) and math.isfinite(p["CLA_m2"]))
