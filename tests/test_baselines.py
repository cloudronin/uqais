"""The remaining baselines (R7): tree-based learner, learned error predictor, Luminary rebuild, random
search control.

Made-up answers only. The runs on real sources stop at the predictions file: they never score a real
kept-back case, which belongs to the scoring sessions.
"""
import contextlib
import importlib.util
import io
import json
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import baselines, cases, methods, route_bound, splits


def made_up(n, part, seed, prefix):
    """x in [0, 0.4) with error about 0.01, or in [0.6, 1) with error 0.1 to 0.2. The gap keeps a bound case
    from landing on the wrong side of a cut learned on build cases. s is a second, useless feature."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        u = (i + rng.random()) / n
        x = 0.8 * u if u < 0.5 else 0.2 + 0.8 * u
        e = 0.01 * (0.5 + rng.random()) if x <= 0.5 else 0.1 * (1 + rng.random())
        out.append({"case_id": f"{prefix}{i}", "source": "made-up", "part": part, "stratum": "s",
                    "x": x, "s": rng.random(), "qoi_predicted": 1.0, "qoi_reference": 1.0 + e})
    return out


def inputs(cases_):
    return [{k: v for k, v in c.items() if not splits.is_answer(k)} for c in cases_]


class Features(unittest.TestCase):
    def test_numeric_inputs_only(self):
        rows = [{"case_id": "a", "source": "x", "part": "build", "stratum": "s", "f": 1.0, "g": "text",
                 "qoi_predicted": 2.0, "qoi_reference": 3.0, "abs_error": 1.0, "h": 1},
                {"case_id": "b", "source": "x", "part": "build", "stratum": "s", "f": 2.0, "g": "text",
                 "qoi_predicted": 2.5, "qoi_reference": 3.0, "abs_error": 0.5}]
        self.assertEqual(baselines.features(rows), ["f", "qoi_predicted"])

    def test_min_route(self):
        self.assertEqual(baselines.min_route("tolerance"), splits.MIN_ROUTE_CASES)
        self.assertEqual(baselines.min_route("conformal"), 9)
        self.assertEqual(baselines.default_min_leaf(50, 60), 25)
        self.assertEqual(baselines.default_min_leaf(15, 20), 22)


class TreeLearner(unittest.TestCase):
    build, bound, kept = made_up(60, "build", 1, "u"), made_up(60, "bound", 2, "b"), made_up(200, "kept_back", 3, "k")

    def test_finds_the_split_and_bounds_each_side(self):
        t = baselines.TreeLearner(max_depth=1)
        learned = t.fit(self.build, self.bound)
        self.assertEqual(learned["tree"]["feature"], "x")
        self.assertAlmostEqual(learned["tree"]["threshold"], 0.5, delta=0.1)
        routes = learned["routes"]
        self.assertEqual(len(routes), 2)
        self.assertTrue(all(r["status"] == "bounded" for r in routes.values()))
        low, high = sorted(r["bound"] for r in routes.values())
        self.assertLess(low, 0.02)
        self.assertGreater(high, 0.1)
        decisions = t.decide(inputs(self.kept))
        self.assertFalse(any(d["to_solver"] for d in decisions))
        inside = sum(abs(c["qoi_reference"] - c["qoi_predicted"]) <= d["bound"] for c, d in zip(self.kept, decisions))
        self.assertGreaterEqual(inside / len(self.kept), 0.85)

    def test_too_few_bound_cases_means_unbounded(self):
        t = baselines.TreeLearner()
        learned = t.fit(self.build[:15], self.bound[:20])
        self.assertEqual(learned["tree"], {"route": "all"})
        self.assertEqual(learned["routes"]["all"]["status"], "unbounded")
        self.assertTrue(all(d["to_solver"] and d["bound"] is None for d in t.decide(inputs(self.kept))))

    def test_bound_answers_do_not_move_the_routes(self):
        a = baselines.TreeLearner().fit(self.build, self.bound)["tree"]
        shifted = [{**c, "qoi_reference": c["qoi_reference"] + 5} for c in self.bound]
        self.assertEqual(baselines.TreeLearner().fit(self.build, shifted)["tree"], a)

    def test_bounds_are_learned_on_bound_cases_only(self):
        with self.assertRaises(ValueError):
            baselines.TreeLearner().fit(self.build, self.build)


class ErrorPredictor(unittest.TestCase):
    @staticmethod
    def scaled(n, part, seed, prefix):
        """Error proportional to s: a predictor that learns s should beat one flat bar."""
        rng = random.Random(seed)
        return [{"case_id": f"{prefix}{i}", "part": part, "s": s, "qoi_predicted": 0.0,
                 "qoi_reference": 0.1 * s * rng.random()} for i in range(n) for s in [0.1 + 2 * rng.random()]]

    def test_bound_scales_with_the_predicted_error_and_covers(self):
        build, bound, fresh = self.scaled(80, "build", 1, "u"), self.scaled(60, "bound", 2, "b"), self.scaled(2000, "kept_back", 3, "k")
        p = baselines.ErrorPredictor()
        learned = p.fit(build, bound)
        self.assertEqual(learned["q"]["status"], "bounded")
        self.assertGreater(learned["model"]["coef"][learned["model"]["features"].index("s")], 0)
        decisions = p.decide(inputs(fresh))
        lo = min(fresh, key=lambda c: c["s"])["case_id"]
        hi = max(fresh, key=lambda c: c["s"])["case_id"]
        by_id = {d["case_id"]: d for d in decisions}
        self.assertLess(by_id[lo]["bound"], by_id[hi]["bound"])
        inside = sum(abs(c["qoi_reference"]) <= by_id[c["case_id"]]["bound"] for c in fresh) / len(fresh)
        self.assertGreaterEqual(inside, 0.88)

    def test_model_is_fitted_on_build_only(self):
        build, bound = self.scaled(80, "build", 1, "u"), self.scaled(60, "bound", 2, "b")
        a = baselines.ErrorPredictor().fit(build, bound)["model"]
        b = baselines.ErrorPredictor().fit(build, [{**c, "qoi_reference": 9.0} for c in bound])["model"]
        self.assertEqual(a, b)

    def test_under_29_bound_cases_is_unbounded(self):
        p = baselines.ErrorPredictor()
        p.fit(self.scaled(40, "build", 1, "u"), self.scaled(28, "bound", 2, "b"))
        self.assertTrue(all(d["to_solver"] and d["bound"] is None for d in p.decide([{"case_id": "k", "s": 1.0}])))

    def test_decide_before_fit_fails(self):
        with self.assertRaises(RuntimeError):
            baselines.ErrorPredictor().decide([{"case_id": "a"}])


class LuminaryRebuild(unittest.TestCase):
    @staticmethod
    def cars(n, part, seed, prefix):
        rng = random.Random(seed)
        out = []
        for i in range(n):
            iso = 0.0078 + 0.001 * rng.random()
            e = 0.002 * rng.random() * (5 if iso >= 0.008298 else 1)
            out.append({"case_id": f"{prefix}{i}", "part": part, "guard_isolation_score": iso,
                        "outside_parameter_box": 0, "qoi_predicted": 0.3, "qoi_reference": 0.3 + e})
        return out

    def test_flags_go_to_the_solver_and_the_bar_is_calibrated_in_range(self):
        build, bound = self.cars(80, "build", 1, "u"), self.cars(120, "bound", 2, "b")
        lum = baselines.LuminaryRebuild("drivaerml")
        learned = lum.fit(build, bound)
        in_range_bound = [c for c in bound if c["guard_isolation_score"] < 0.008298]
        self.assertEqual(learned["error_bar"]["q"]["n"], len(in_range_bound))
        self.assertEqual(learned["flagged"]["bound"], len(bound) - len(in_range_bound))
        kept = inputs(self.cars(50, "kept_back", 3, "k"))
        for c, d in zip(kept, lum.decide(kept)):
            if c["guard_isolation_score"] >= 0.008298:
                self.assertEqual((d["route"], d["to_solver"], d["bound"]), ("out-of-range", True, None))
            else:
                self.assertEqual(d["route"], "in-range")

    def test_flagged_bound_cases_do_not_move_the_bar(self):
        build, bound = self.cars(80, "build", 1, "u"), self.cars(120, "bound", 2, "b")
        a = baselines.LuminaryRebuild("drivaerml").fit(build, bound)["error_bar"]["q"]
        moved = [{**c, "qoi_reference": 9.0} if c["guard_isolation_score"] >= 0.008298 else c for c in bound]
        self.assertEqual(baselines.LuminaryRebuild("drivaerml").fit(build, moved)["error_bar"]["q"], a)

    def test_uses_the_models_own_spread_where_declared(self):
        lum = baselines.LuminaryRebuild("pipe")
        self.assertEqual((lum.column, lum.threshold, lum.spread), ("guard_closure_fired", 1, "guard_predicted_std"))
        lum = baselines.LuminaryRebuild("made-up", out_of_range=("g", 0.5), spread="sd")
        bound = [{"case_id": f"b{i}", "part": "bound", "g": 0.0, "sd": 1.0 + i, "qoi_predicted": 0.0,
                  "qoi_reference": 0.5 * (1.0 + i)} for i in range(30)]
        learned = lum.fit([], bound)
        self.assertAlmostEqual(learned["error_bar"]["q"]["bound"], 0.5)
        self.assertAlmostEqual(lum.decide([{"case_id": "k", "g": 0.0, "sd": 4.0}])[0]["bound"], 2.0)

    def test_undeclared_source_needs_a_rule(self):
        with self.assertRaises(ValueError):
            baselines.LuminaryRebuild("coldplate")


class RandomSearch(unittest.TestCase):
    build, bound = made_up(60, "build", 1, "u"), made_up(60, "bound", 2, "b")
    T = {"red": 0.02, "yellow": 0.05}

    def test_seed_is_derived_logged_and_fixed(self):
        a = baselines.RandomSearch("drivaerml", self.T, budget=50)
        la = a.fit(self.build, self.bound)
        self.assertEqual(la["seed"], baselines.RandomSearch.derive_seed("drivaerml"))
        self.assertNotEqual(la["seed"], baselines.RandomSearch.derive_seed("pipe"))
        lb = baselines.RandomSearch("drivaerml", self.T, budget=50).fit(self.build, self.bound)
        self.assertEqual(la, lb)

    def test_finds_a_useful_split_within_budget(self):
        rs = baselines.RandomSearch("made-up", self.T, budget=200, max_depth=1)
        learned = rs.fit(self.build, self.bound)
        self.assertEqual(learned["budget"], 200)
        self.assertEqual(learned["tree"]["feature"], "x")
        self.assertGreater(learned["best_fitness"], 0.3)

    def test_picked_on_build_only(self):
        a = baselines.RandomSearch("made-up", self.T, budget=50).fit(self.build, self.bound)
        b = baselines.RandomSearch("made-up", self.T, budget=50).fit(
            self.build, [{**c, "qoi_reference": 7.0} for c in self.bound])
        self.assertEqual((a["tree"], a["best_fitness"]), (b["tree"], b["best_fitness"]))

    def test_needs_thresholds(self):
        with self.assertRaises(ValueError):
            baselines.RandomSearch("made-up", {})


class OnTheSharedSplit(unittest.TestCase):
    """Each baseline on a real source's shared split, up to the predictions file. No score."""

    def run_all(self, source):
        T = ["red=0.0005", "yellow=0.0010", "green=0.0020"] if source == "drivaerml" else ["t=1.0"]
        with TemporaryDirectory() as tmp:
            out = {}
            for name in methods.METHODS:
                argv = [name, source, tmp] + [f"--threshold={t}" for t in T]
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(methods.main(argv), 0)
                preds = Path(tmp)/f"{name}.jsonl"
                decisions = [json.loads(line) for line in preds.read_text().splitlines()]
                info = json.loads(Path(str(preds) + ".run.json").read_text())
                kept = splits.load_doc(source)["parts"]["kept_back"]
                self.assertEqual(sorted(d["case_id"] for d in decisions), sorted(kept))
                for d in decisions:
                    self.assertEqual(set(d), set(splits.DECISION_FIELDS) | {"case_id"})
                    self.assertEqual(d["to_solver"], d["bound"] is None)
                out[name] = (info, decisions)
        return out

    def test_drivaerml(self):
        out = self.run_all("drivaerml")
        doc = splits.load_doc("drivaerml")
        stratum = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
        info, decisions = out["luminary-rebuild"]
        self.assertEqual(info["learned"]["flagged"], {"build": 33, "bound": 40})
        self.assertEqual(info["learned"]["error_bar"]["q"]["n"], 20)
        for d in decisions:
            if stratum[d["case_id"]] == "out_of_range":
                self.assertEqual(d["route"], "out-of-range")
        self.assertEqual(out["random-search"][0]["seed"], baselines.RandomSearch.derive_seed("drivaerml"))

    @unittest.skipUnless(importlib.util.find_spec("physmap"), "physmap is not installed")
    def test_pipe_cannot_carry_a_bound(self):
        for name, (info, decisions) in self.run_all("pipe").items():
            self.assertTrue(all(d["to_solver"] for d in decisions), name)


if __name__ == "__main__":
    unittest.main()
