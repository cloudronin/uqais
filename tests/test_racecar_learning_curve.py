"""Work package H: the learning curve of the drag and downforce model (studies/racecar/cfd/learning_curve.py).

Every case here is made up, in the layout the batch keeps (dataset/<case>/summary.json). The file
collector needs numpy at most; the curve needs scikit-learn and matplotlib and is skipped without them.
"""

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

RACECAR = Path(__file__).resolve().parents[1] / "studies" / "racecar"
sys.path.insert(0, str(RACECAR))

HAVE_FIT = all(importlib.util.find_spec(m) for m in ("numpy", "sklearn", "matplotlib"))
HAVE_GEOM = all(importlib.util.find_spec(m) for m in ("manifold3d", "trimesh", "scipy", "numpy"))


def _root(first, **kw):
    from cfd import learning_curve as L
    d = tempfile.TemporaryDirectory()
    L.make_up(d.name, first, **kw)
    return d


def _edit(root, cid, **changes):
    p = Path(root) / "dataset" / cid / "summary.json"
    s = json.loads(p.read_text())
    s.update(changes)
    p.write_text(json.dumps(s))


def _train(n):
    from cfd import learning_curve as L
    return [r["case_id"] for r in L.plan() if r["split"] == "train"][:n]


class Collect(unittest.TestCase):
    def test_lists_every_planned_case_and_numbers_for_training_cases_only(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            d = L.collect(root)
            self.assertEqual(d["planned"], 280)
            self.assertEqual(d["planned_training"], 192)
            done = [c for c in d["cases"] if c["state"] == "finished"]
            self.assertEqual(len(done), 40)
            for c in d["cases"]:
                self.assertEqual("CLA_m2" in c, c["split"] == "train" and c["state"] == "finished", c["case_id"])
            self.assertEqual([c["run_order"] for c in d["cases"]], list(range(280)))

    def test_a_held_out_cases_forces_never_reach_the_file(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            held = next(r["case_id"] for r in L.plan()[:40] if r["split"] != "train")
            _edit(root, held, forces={"all": {"CLA_m2": 7.654321, "CDA_m2": 8.765432}})
            text = json.dumps(L.collect(root))
            self.assertNotIn("7.654321", text)
            self.assertNotIn("8.765432", text)
            self.assertIn(held, text)                      # its state is listed

    def test_the_file_holds_no_path(self):
        from cfd import learning_curve as L
        with _root(10) as root:
            out = Path(root) / "sync" / "cases.json"
            L.main(["collect", root, str(out)])
            text = out.read_text()
            self.assertNotIn(str(root), text)
            self.assertNotIn("/Users/", text)
            self.assertEqual(L.load(out)["cases"], L.collect(root)["cases"])
            self.assertFalse(out.with_name("cases.json.tmp").exists())

    def test_excluded_failed_and_unverified_cases_carry_their_state(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            a, b, c = _train(3)
            _edit(root, a, excluded="average misses D-105 after 9000 iterations")
            _edit(root, b, kept_files_verified=False)
            (Path(root) / "dataset" / b / "failed.json").write_text("{}")
            _edit(root, c, kept_files_verified=False)
            state = {x["case_id"]: x["state"] for x in L.collect(root)["cases"]}
            self.assertEqual((state[a], state[b], state[c]), ("excluded", "failed", "not run"))

    def test_a_reserve_case_takes_the_rejected_cases_place_with_its_own_parameters(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            cid = _train(1)[0]
            data = Path(root) / "dataset"
            s = json.loads((data / cid / "summary.json").read_text())
            (data / cid / "summary.json").unlink()
            (data / cid / "rejected.json").write_text(json.dumps({"replaced_by": "r000"}))
            s["case_id"], s["params"] = "r000", {**s["params"], "front_ride_height": 40.74}
            (data / "r000").mkdir()
            (data / "r000" / "summary.json").write_text(json.dumps(s))
            rec = next(c for c in L.collect(root)["cases"] if c["plan_case"] == cid)
            self.assertEqual((rec["case_id"], rec["state"], rec["split"]), ("r000", "finished", "train"))
            self.assertEqual(rec["params"]["front_ride_height"], 40.74)

    def test_a_rejected_case_with_no_replacement_is_said_so(self):
        from cfd import learning_curve as L
        with _root(10) as root:
            cid = _train(1)[0]
            data = Path(root) / "dataset"
            (data / cid / "summary.json").unlink()
            (data / cid / "rejected.json").write_text(json.dumps({"replaced_by": None}))
            rec = next(c for c in L.collect(root)["cases"] if c["plan_case"] == cid)
            self.assertEqual(rec["state"], "rejected, no replacement")

    def test_made_up_refuses_a_folder_with_a_real_case(self):
        from cfd import learning_curve as L
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "dataset" / "c215").mkdir(parents=True)
            (Path(root) / "dataset" / "c215" / "summary.json").write_text(json.dumps({"case_id": "c215", "kept_files_verified": True}))
            with self.assertRaises(SystemExit):
                L.make_up(root, 5)
            self.assertEqual(len(list((Path(root) / "dataset").iterdir())), 1)


class SameAsTheRepository(unittest.TestCase):
    """The model and its constants are the repository's own; these fail if either side drifts."""

    def test_kernel_folds_and_density_match_their_sources(self):
        from cfd import learning_curve as L
        mine, theirs = (RACECAR / "cfd" / "learning_curve.py").read_text(), (RACECAR / "cfd" / "field_model.py").read_text()
        line = "return ConstantKernel() * Matern(length_scale=np.ones(d), nu=2.5) + WhiteKernel()"
        self.assertIn(line, mine)
        self.assertIn(line, theirs)
        self.assertEqual(L.CV_FOLDS, int(re.search(r"^CV_FOLDS = (\d+)", theirs, flags=re.M).group(1)))
        self.assertIn("normalize_y=True, random_state=0", mine)
        self.assertIn("GaussianProcessRegressor(_kernel(x.shape[1]), normalize_y=True, random_state=0)", theirs)
        self.assertEqual(L.RHO, float(re.search(r"^RHO = ([0-9.]+)", (RACECAR / "cfd" / "case.py").read_text(), flags=re.M).group(1)))

    def test_the_keys_read_are_the_keys_the_batch_writes(self):
        """No real case has been read, so the reader is tied to the writer's own source text."""
        writer, batch = (RACECAR / "cfd" / "run_case.py").read_text(), (RACECAR / "batch.py").read_text()
        for key in ('"params": params', '"freestream_speed": float(speed)', '"h0_m": h0', '"CLA_m2": float(down.mean() / q)',
                    '"CDA_m2": float(drag.mean() / q)', 'summary["average"] = average.judge(', 'summary["kept_files_verified"] = verified'):
            self.assertIn(key, writer, key)
        self.assertIn('s["excluded"] = exclusion(s)', batch)
        self.assertIn('(data_root / cid / "rejected.json").write_text(', batch)
        self.assertIn('record.update({"replaced_by":', batch)
        self.assertIn('"last_iteration": int(it[-1])', (RACECAR / "cfd" / "average.py").read_text())

    @unittest.skipUnless(importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy"), "needs numpy and scipy")
    def test_the_error_bar_read_is_the_average_rules_own(self):
        import numpy as np
        from cfd import average
        from cfd import learning_curve as L
        q = 0.5 * L.RHO * 50.0**2
        rule = average.mean_and_error(3000.0 + np.random.default_rng(0).normal(0, 60, 1500), q)
        with _root(10) as root:
            cid = _train(1)[0]
            _edit(root, cid, average={"rule": "D-105", "passes": True, "last_iteration": 2500, "downforce": rule, "drag": rule})
            rec = next(c for c in L.collect(root)["cases"] if c["case_id"] == cid)
            self.assertEqual((rec["se_CLA_m2"], rec["se_CDA_m2"], rec["iterations"]), (rule["se_m2"], rule["se_m2"], 2500))

    def test_the_tier_is_read_from_the_domain_file(self):
        from cfd import learning_curve as L
        d = json.loads(L.DOMAIN.read_text())
        self.assertEqual(L.tier(), (d["tiers"][d["primary_tier"]], d["primary_tier"]))

    def test_sources_are_logged(self):
        text = (RACECAR / "sources.md").read_text()
        for sid in set(re.findall(r"\b[DL]-1[0-9]{1,2}\b", (RACECAR / "cfd" / "learning_curve.py").read_text())):
            self.assertRegex(text, rf"(?m)^\| {sid} \|", sid)

    @unittest.skipUnless(HAVE_GEOM and HAVE_FIT, "needs the geometry packages and scikit-learn")
    def test_scaling_and_finished_cases_agree_with_the_field_model(self):
        from cfd import field_model as M
        from cfd import learning_curve as L
        params = {n: float(v) for n, v in L.plan()[7].items() if n in L.NAMES}
        self.assertEqual(L.unit(params), M.unit(params).tolist())
        self.assertEqual(repr(L._kernel(5)), repr(M._kernel(5)))
        with _root(40) as root:
            _edit(root, _train(1)[0], excluded="average misses D-105 after 9000 iterations")
            mine = [(c["case_id"], c["split"]) for c in L.collect(root)["cases"] if c["state"] == "finished"]
            self.assertEqual(mine, M.finished_cases(root))


@unittest.skipUnless(HAVE_FIT, "needs numpy, scikit-learn and matplotlib")
class Curve(unittest.TestCase):
    def test_too_few_cases_says_so_and_fits_nothing(self):
        from cfd import learning_curve as L
        with _root(5) as root, tempfile.TemporaryDirectory() as out:      # 4 of the first 5 planned cases are training cases
            rep, text = L.run(root, out)
            n = sum(r["split"] == "train" for r in L.plan()[:5])
            self.assertLess(n, L.CV_FOLDS)
            self.assertEqual(rep["training_usable"], n)
            self.assertTrue(rep["status"].startswith(f"too few cases: {n} training cases finished"))
            self.assertEqual(rep["sizes"], [])
            self.assertIn("No curve yet", text)
            self.assertFalse((Path(out) / "learning-curve.png").exists())
            self.assertTrue((Path(out) / "learning-curve.txt").exists())

    def test_an_empty_folder_is_too_few_not_a_crash(self):
        from cfd import learning_curve as L
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            rep, text = L.run(root, out)
            self.assertEqual(rep["training_usable"], 0)
            self.assertIn("too few cases: 0 training cases finished", rep["status"])

    def test_the_error_falls_toward_the_noise_when_there_is_something_to_learn(self):
        from cfd import learning_curve as L
        with _root(135) as root, tempfile.TemporaryDirectory() as out:
            rep, text = L.run(root, out)
            self.assertEqual(rep["status"], "ok")
            self.assertEqual([r["cases"] for r in rep["sizes"]], [30, 60, 90, rep["training_usable"]])
            self.assertEqual([r["marked"] for r in rep["sizes"]], [True, False, False, False])
            first, last = rep["sizes"][0]["downforce"], rep["sizes"][-1]["downforce"]
            self.assertLess(last["model_error_m2"], first["model_error_m2"])
            self.assertLess(last["model_error_m2"], 0.2 * last["mean_only_error_m2"])
            self.assertGreaterEqual(last["model_error_m2"], 0.8 * last["noise_m2"])     # never far under the noise put in
            self.assertAlmostEqual(last["noise_m2"], 0.012)
            self.assertEqual(last["share_within_tier"], 1.0)
            self.assertNotIn("share_within_tier", rep["sizes"][-1]["drag"])              # drag has no tier
            self.assertEqual(rep["projection_downforce"]["at_cases"], 192)
            self.assertIn("MADE-UP CASES", text)
            self.assertIn("A projection, not a result", text)
            self.assertGreater((Path(out) / "learning-curve.png").stat().st_size, 10000)
            self.assertEqual(json.loads((Path(out) / "learning-curve.json").read_text())["sizes"], rep["sizes"])

    def test_noise_alone_is_not_learned(self):
        from cfd import learning_curve as L
        import random
        with _root(90) as root, tempfile.TemporaryDirectory() as out:
            rng = random.Random(1)
            for cid in _train(70):
                p = Path(root) / "dataset" / cid / "summary.json"
                if p.exists():
                    _edit(root, cid, forces={"all": {"CLA_m2": 2.0 + rng.gauss(0, 0.1), "CDA_m2": 1.1 + rng.gauss(0, 0.02)}})
            rep, _ = L.run(root, out)
            for r in rep["sizes"]:
                self.assertGreater(r["downforce"]["model_error_m2"], 0.8 * r["downforce"]["mean_only_error_m2"])
                self.assertGreater(r["downforce"]["model_error_m2"], 4 * r["downforce"]["noise_m2"])

    def test_a_point_on_the_curve_does_not_move_when_more_cases_land(self):
        from cfd import learning_curve as L
        with _root(95) as early, _root(135) as late:
            a, b = L.curve(L.collect(early)), L.curve(L.collect(late))
            self.assertEqual(a["sizes"][:2], b["sizes"][:2])             # the reads at 30 and 60

    def test_excluded_cases_stay_out_and_are_counted(self):
        from cfd import learning_curve as L
        with _root(60) as root:
            gone = _train(2)
            for cid in gone:
                _edit(root, cid, excluded="average misses D-105 after 9000 iterations",
                      forces={"all": {"CLA_m2": 99.0, "CDA_m2": 99.0}})
            rep = L.curve(L.collect(root))
            self.assertEqual(rep["training_excluded"], gone)
            self.assertLess(rep["sizes"][-1]["downforce"]["largest_error_m2"], 1.0)      # the 99 m² answers were not used
            self.assertIn("2 excluded left out", L.summary(rep))

    def test_mixed_mesh_sizes_stop_it(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            _edit(root, _train(1)[0], h0_m=0.32)
            rep = L.curve(L.collect(root))
            self.assertTrue(rep["status"].startswith("stopped: the finished cases mix mesh sizes [0.25, 0.32]"))
            self.assertEqual(rep["sizes"], [])

    def test_made_up_and_real_cases_together_stop_it(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            p = Path(root) / "dataset" / _train(1)[0] / "summary.json"
            s = json.loads(p.read_text())
            del s["made_up"]
            p.write_text(json.dumps(s))
            self.assertIn("made-up and real cases are mixed", L.curve(L.collect(root))["status"])

    def test_a_case_with_no_error_bar_gives_unknown_noise_not_a_crash(self):
        from cfd import learning_curve as L
        with _root(40) as root:
            _edit(root, _train(1)[0], average={"rule": "made up", "passes": True})
            rep = L.curve(L.collect(root))
            self.assertIsNone(rep["sizes"][-1]["downforce"]["noise_m2"])
            self.assertIn("unknown", L.summary(rep))

    def test_the_projection_is_never_printed_under_the_noise(self):
        from cfd import learning_curve as L
        with _root(135) as root:
            rep = L.curve(L.collect(root))
            rep["projection_downforce"]["error_m2"] = 0.001
            self.assertIn("at the CFD noise, 0.012 m²", L.summary(rep))

    def test_send_writes_the_curve_only_when_the_cases_changed(self):
        from cfd import learning_curve as L
        with _root(60) as root, tempfile.TemporaryDirectory() as to:
            self.assertIn("the curve written", L.send(root, to))
            self.assertEqual(sorted(p.name for p in Path(to).iterdir()),
                             ["cases.json", "learning-curve.json", "learning-curve.png", "learning-curve.txt"])
            stamp = (Path(to) / "learning-curve.png").stat().st_mtime_ns
            self.assertIn("up to date", L.send(root, to))
            self.assertEqual((Path(to) / "learning-curve.png").stat().st_mtime_ns, stamp)
            L.make_up(root, 70)
            self.assertIn("the curve written", L.send(root, to))
            self.assertGreater((Path(to) / "learning-curve.png").stat().st_mtime_ns, stamp)

    def test_send_without_the_fitting_packages_writes_the_cases_alone(self):
        from unittest import mock
        from cfd import learning_curve as L
        import importlib.util as U
        real = U.find_spec
        with _root(60) as root, tempfile.TemporaryDirectory() as to, \
                mock.patch.object(U, "find_spec", lambda m, *a: None if m == "sklearn" else real(m, *a)):
            self.assertIn("no curve on this machine (sklearn not installed)", L.send(root, to))
            self.assertEqual([p.name for p in Path(to).iterdir()], ["cases.json"])

    def test_sizes(self):
        from cfd import learning_curve as L
        self.assertEqual(L.sizes_for(21), [21])
        self.assertEqual(L.sizes_for(30), [30])
        self.assertEqual(L.sizes_for(95), [30, 60, 90, 95])
        self.assertIsNone(L.projection([30, 60], [0.1, 0.05], 192))


if __name__ == "__main__":
    unittest.main()
