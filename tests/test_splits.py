"""The shared split: no case in two parts, no training case anywhere, every file re-derives from its rule,
the manifest pin holds, kept-back answers are gated, and the race car check shapes stay locked."""
import hashlib
import io
import json
import random
import shutil
import subprocess
import sys
import unittest
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import splits as S

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT/"studies"/"splits"
RULES = json.loads((DIR/"rules.json").read_text())


def written():
    """Every source whose split file is committed, as {source: (path, document)}."""
    out = {}
    for source, entry in RULES["sources"].items():
        path = (DIR/entry["file"]).resolve()
        if path.exists():
            out[source] = (path, json.loads(path.read_text()))
    return out


def doc(test, source):
    docs = written()
    if source not in docs:
        test.skipTest(f"{source} split not written yet")
    return docs[source][1]


def copy_splits(tmp):
    """A copy of studies/splits (and the race car split files beside it) to change freely."""
    root = Path(tmp)/"splits"
    shutil.copytree(DIR, root)
    racecar = ROOT/"studies"/"racecar"
    for name in ("racecar.json", "racecar-holdout.json"):
        if (racecar/name).exists():
            (Path(tmp)/"racecar").mkdir(exist_ok=True)
            shutil.copy(racecar/name, Path(tmp)/"racecar"/name)
    return root


class SplitFiles(unittest.TestCase):
    def test_check_passes(self):
        out = io.StringIO()
        self.assertEqual(S.check(DIR, out=out), [], out.getvalue())

    def test_no_case_in_two_parts(self):
        for source, (_, d) in written().items():
            for a, b in combinations(S.PARTS, 2):
                both = set(d["parts"][a]) & set(d["parts"][b])
                self.assertFalse(both, f"{source}: {sorted(both)[:3]} in {a} and {b}")

    def test_no_training_case_in_any_part(self):
        for source, (_, d) in written().items():
            train = S.expand(d["excluded_training"]) + S.expand(d.get("excluded_other") or {})
            listed = {i for p in S.PARTS for i in d["parts"][p]} | {i for ids in d["universe"]["ids"].values()
                                                                     for i in ids}
            self.assertFalse(set(train) & listed, source)
            if S.expand(d["excluded_training"]):
                self.assertEqual(S.ids_sha256(S.expand(d["excluded_training"])), d["excluded_training_ids_sha256"])

    def test_rederive_matches_committed(self):
        for source, (path, d) in written().items():
            self.assertEqual(S.dumps(S.rederive(d)), path.read_text(), source)
            cli = subprocess.run([sys.executable, "-m", "uqais.splits", "derive", source], capture_output=True,
                                 text=True, check=True)
            self.assertEqual(cli.stdout, path.read_text(), source)

    def test_universe_matches_pinned_sources(self):
        reached = []
        for source, (_, d) in written().items():
            if d["status"] != "materialized":
                continue
            got = S.pinned_universe(d)
            if got is None:
                continue
            members, train = got
            self.assertEqual({k: sorted(v, key=S.natural) for k, v in members.items()}, d["universe"]["ids"], source)
            self.assertEqual(sorted(train), sorted(S.expand(d["excluded_training"])), source)
            reached.append(source)
        self.assertIn("coldplate", reached)

    def test_manifest_and_pin(self):
        self.assertEqual((DIR/"MANIFEST.sha256").read_text(), S.manifest_text(DIR))
        self.assertEqual(hashlib.sha256((DIR/"MANIFEST.sha256").read_bytes()).hexdigest(), S.SPLITS_V1_SHA256)
        self.assertNotIn("touched.jsonl", S.manifest_text(DIR))
        self.assertNotIn("MANIFEST.sha256", S.manifest_text(DIR))

    def test_rules_match_the_code(self):
        self.assertEqual(RULES["version"], S.VERSION)
        self.assertEqual(RULES["salt"], S.SALT)
        self.assertEqual(RULES["min_cases_per_bounded_route"], S.MIN_ROUTE_CASES)
        self.assertEqual(RULES["per_case_fractions"], {"build": 0.35, "bound": 0.40, "kept_back": 0.25})
        self.assertLess(0.9**S.MIN_ROUTE_CASES, 0.05)
        self.assertGreaterEqual(0.9**(S.MIN_ROUTE_CASES - 1), 0.05)

    def test_a_moved_case_fails_the_check(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            path = root/"coldplate.json"
            d = json.loads(path.read_text())
            d["parts"]["build"].append(d["parts"]["kept_back"].pop())
            path.write_text(S.dumps(d))
            problems = S.check(root, out=io.StringIO())
            self.assertTrue(any("differ from what the rule gives" in p for p in problems), problems)
            self.assertTrue(any("MANIFEST" in p for p in problems), problems)


class Rules(unittest.TestCase):
    def test_per_case_rule_is_stable(self):
        rnd = random.Random(7)
        ids = [f"case_{rnd.randrange(10**9)}" for _ in range(3000)]
        before = {i: S.part_of("demo", i) for i in ids}
        more = ids + [f"extra_{k}" for k in range(500)]
        fewer = ids[::2]
        for population in (more, fewer):
            parts = S.per_case("demo", {"all": population})
            where = {i: p for p in S.PARTS for i in parts[p]}
            for i in population:
                if i in before:
                    self.assertEqual(where[i], before[i])
        share = {p: sum(1 for v in before.values() if v == p) / len(ids) for p in S.PARTS}
        for p, want in (("build", 0.35), ("bound", 0.40), ("kept_back", 0.25)):
            self.assertAlmostEqual(share[p], want, delta=0.03)

    def test_materialize_keeps_every_listed_case_in_place(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            d = json.loads((root/"coldplate.json").read_text())
            d.update(status="rule_only", parts={}, counts={})
            d["universe"]["ids"] = {}
            (root/"coldplate.json").write_text(S.dumps(S.rederive(d)))
            first = [f"sim_{i:04d}" for i in range(1601, 1801)]
            S.materialize("coldplate", {"all": first}, "test", root)
            small = json.loads((root/"coldplate.json").read_text())
            committed = json.loads((DIR/"coldplate.json").read_text())
            where = {i: p for p in S.PARTS for i in committed["parts"][p]}
            for p in S.PARTS:
                for i in small["parts"][p]:
                    self.assertEqual(where[i], p)
            with self.assertRaises(S.SplitError):
                S.materialize("coldplate", {"all": first}, "again", root)

    def test_materialize_command(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            ids = Path(tmp)/"ids.txt"
            ids.write_text("A-1\nA-2\nA-3\n")
            env = {**__import__("os").environ, "UQAIS_SPLITS_DIR": str(root)}
            run = subprocess.run([sys.executable, "-m", "uqais.splits", "materialize", "carbench", "--stratum",
                                  f"all={ids}", "--listed-from", "test"], capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stderr)
            d = json.loads((root/"carbench.json").read_text())
            self.assertEqual(d["status"], "materialized")
            self.assertEqual(sorted(i for p in S.PARTS for i in d["parts"][p]), ["A-1", "A-2", "A-3"])
            self.assertEqual((root/"MANIFEST.sha256").read_text(), S.manifest_text(root))

    def test_racecar_files_carry_their_licence(self):
        for source in ("racecar",):
            path = (DIR/RULES["sources"][source]["file"]).resolve()
            if not path.exists():
                self.skipTest("racecar split not written yet")
            self.assertEqual(path.parent, ROOT/"studies"/"racecar")
            self.assertIn("CC-BY-NC-4.0", Path(f"{path}.license").read_text())

    def test_fixed_lists_cut_by_hash_order(self):
        members = {"a": [f"x{i}" for i in range(10)], "b": [f"y{i}" for i in range(6)]}
        quotas = {"a": {"build": 3, "bound": 4, "kept_back": 3}, "b": {"build": 2, "bound": 4, "kept_back": 0}}
        parts = S.fixed_lists("demo", members, quotas)
        order = sorted(members["a"], key=lambda i: S.key("demo", i))
        self.assertEqual(sorted(order[:3]), sorted(set(parts["build"]) & set(members["a"])))
        self.assertEqual([len(parts[p]) for p in S.PARTS], [5, 8, 3])
        with self.assertRaises(S.SplitError):
            S.fixed_lists("demo", members, {"a": quotas["a"], "b": {"build": 1, "bound": 1, "kept_back": 1}})

    def test_seed_is_derived(self):
        want = int(hashlib.sha256(b"uqais-racecar-holdout-v1").hexdigest()[:8], 16)
        self.assertEqual(S.holdout_seed(), want)
        self.assertEqual(RULES["racecar_check_shapes"]["seed_value"], want)
        holdout = (DIR/RULES["racecar_holdout"]["file"]).resolve()
        if holdout.exists():
            self.assertEqual(json.loads(holdout.read_text())["seed"], want)

    def test_sobol_gives_the_same_points_on_the_pinned_scipy(self):
        import scipy

        if scipy.__version__ != RULES["scipy"]:
            self.skipTest(f"scipy {scipy.__version__} is not the pinned {RULES['scipy']}")
        check = RULES["sobol_check"]
        self.assertEqual(S.sobol_fingerprint(S.holdout_seed(), check["d"], check["n"]), check["sha256"])


class Quotas(unittest.TestCase):
    def test_quotas_drivaerml(self):
        d = doc(self, "drivaerml")
        self.assertEqual(d["counts"]["total"], {"build": 50, "bound": 60, "kept_back": 35})
        self.assertEqual(d["counts"]["in_range"], {"build": 17, "bound": 20, "kept_back": 11})
        self.assertEqual(d["counts"]["out_of_range"], {"build": 33, "bound": 40, "kept_back": 24})

    def test_quotas_pipe(self):
        d = doc(self, "pipe")
        self.assertEqual(d["counts"]["total"], {"build": 15, "bound": 20, "kept_back": 10})
        strata = [s for s in d["counts"] if s != "total"]
        self.assertEqual(len(strata), 5)
        for s in strata:
            self.assertEqual(d["counts"][s], {"build": 3, "bound": 4, "kept_back": 2}, s)
        self.assertLess(d["counts"]["total"]["bound"], S.MIN_ROUTE_CASES)

    def test_quotas_racecar(self):
        d = doc(self, "racecar")
        self.assertGreaterEqual(d["counts"]["total"]["bound"], 87)
        self.assertEqual(d["counts"]["total"], {"build": 45, "bound": 91, "kept_back": 0})

    def test_per_case_sources_follow_the_rule(self):
        for source, (_, d) in written().items():
            if d["rule"] != "per_case_hash":
                continue
            for p in S.PARTS:
                for i in d["parts"][p]:
                    self.assertEqual(S.part_of(source, i, d["salt"]), p)


class Gates(unittest.TestCase):
    def test_kept_back_answers_gated(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            d = json.loads((root/"coldplate.json").read_text())
            table = [{"case_id": i, "heat_flux_1": 1.0, "qoi_predicted": 300.0, "qoi_reference": 301.0,
                      "abs_error": 1.0, "nu_measured": 5.0, "max_temperature_error_K": 1.0}
                     for p in S.PARTS for i in d["parts"][p]]
            kept = S.load("coldplate", "kept_back", table, root)
            self.assertEqual(len(kept), len(d["parts"]["kept_back"]))
            for row in kept:
                self.assertEqual(set(row), {"case_id", "stratum", "part", "heat_flux_1", "qoi_predicted"})
            build = S.load("coldplate", "build", table, root)
            self.assertIn("qoi_reference", build[0])

            preds = Path(tmp)/"predictions.jsonl"
            decisions = [{"case_id": i, "route": "r1", "to_solver": False, "bound": 2.0} for i in d["parts"]["kept_back"]]
            preds.write_text("".join(json.dumps(r) + "\n" for r in decisions[:-1]))
            with self.assertRaises(S.IncompletePredictions):
                S.score("coldplate", preds, table, root=root, out=io.StringIO())
            broken = decisions[:-1] + [{"case_id": decisions[-1]["case_id"], "route": "r1", "bound": 2.0}]
            preds.write_text("".join(json.dumps(r) + "\n" for r in broken))
            with self.assertRaises(S.IncompletePredictions):
                S.score("coldplate", preds, table, root=root, out=io.StringIO())
            preds.write_text("".join(json.dumps(r) + "\n" for r in decisions))
            out = Path(tmp)/"result.json"
            result = S.score("coldplate", preds, table, out, root=root, out=io.StringIO())
            self.assertEqual(result["predictions_sha256"], hashlib.sha256(preds.read_bytes()).hexdigest())
            self.assertEqual(result["within_bound"], len(decisions))
            self.assertEqual(json.loads(out.read_text())["predictions_sha256"], result["predictions_sha256"])

    def test_score_refuses_a_moved_split(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            (root/"README.md").write_text((root/"README.md").read_text() + "\nedited\n")
            with self.assertRaises(S.SplitError):
                S.require_pinned(root, out=io.StringIO())

    def test_touch_log(self):
        with TemporaryDirectory() as tmp:
            root = copy_splits(tmp)
            before = (root/"touched.jsonl").read_text()
            rec = S.log_touch("coldplate", ["build", "bound", "kept_back"], count=400,
                              purpose="aggregate R2 and RMSE", root=root)
            text = (root/"touched.jsonl").read_text()
            self.assertTrue(text.startswith(before))
            self.assertEqual(json.loads(text.splitlines()[-1]), rec)
            self.assertEqual(rec["manifest_sha256"], S.SPLITS_V1_SHA256)
            self.assertEqual(S.check(root, out=io.StringIO()), [])
            for bad in ({"part": "test", "count": 1}, {"part": "build"}, {"part": "build", "count": 1, "case_ids": ["a"]}):
                with self.assertRaises(S.SplitError):
                    S.log_touch("coldplate", purpose="x", root=root, **bad)
            with self.assertRaises(S.SplitError):
                S.log_touch("coldplate", "build", count=1, purpose=" ", root=root)

    def test_holdout_generator_gated(self):
        settings = {"seed": S.holdout_seed(), "scipy": RULES["scipy"], "params": ["a", "b"],
                    "strata": [{"name": "inside", "box": {"a": [0, 1], "b": [10, 20]}},
                               {"name": "edge", "box": {"a": [0, 1], "b": [10, 20]},
                                "edge": {"rotation": ["a"], "bands": {"a": [[-0.1, 0.1], [0.9, 1.1]]}}}]}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(S.HoldoutLocked):
                S.generate_holdout(settings, 4, root)
            for freeze in ({"freeze_commit": "a" * 40, "date": "2027-01-29"},
                           {"freeze_commit": "not-a-commit", "date": "2027-01-30"},
                           {"freeze_commit": "a" * 40}):
                (root/"freeze.json").write_text(json.dumps(freeze))
                with self.assertRaises(S.HoldoutLocked):
                    S.generate_holdout(settings, 4, root)
            (root/"freeze.json").write_text(json.dumps({"freeze_commit": "a" * 40, "date": "2027-01-30"}))
            import scipy

            if scipy.__version__ != RULES["scipy"]:
                with self.assertRaises(S.SplitError):
                    S.generate_holdout(settings, 4, root)
                return
            first = S.generate_holdout(settings, 4, root)
            self.assertEqual(first, S.generate_holdout(settings, 4, root))
            self.assertEqual(first["inside"], S.generate_holdout(settings, 8, root)["inside"][:4])
            for p in first["edge"]:
                self.assertTrue(-0.1 <= p["a"] <= 0.1 or 0.9 <= p["a"] <= 1.1, p)
            with self.assertRaises(S.SplitError):
                S.generate_holdout({**settings, "seed": settings["seed"] + 1}, 4, root)
            with self.assertRaises(S.SplitError):
                S.generate_holdout(settings, S.HOLDOUT_STREAM_LENGTH + 1, root)

    def test_racecar_settings_follow_the_training_ranges(self):
        import sys

        sys.path.insert(0, str(ROOT/"studies"/"racecar"))
        from carscript.dims import PARAMS

        h = json.loads((DIR/RULES["racecar_holdout"]["file"]).resolve().read_text())
        self.assertEqual(S.holdout_settings_problems(h), [])
        self.assertEqual(h["train"], {m: list(p["train"]) for m, p in PARAMS.items()})
        self.assertEqual(h["oor"], {m: list(p["oor"]) for m, p in PARAMS.items() if p["oor"]})
        inside, edge, outside = h["strata"]
        for m, (lo, hi) in h["train"].items():
            r = hi - lo
            self.assertEqual(inside["box"][m], [lo + 0.1 * r, hi - 0.1 * r])
            self.assertEqual(edge["edge"]["bands"][m], [[lo, lo + 0.1 * r], [hi - 0.1 * r, hi]])
            for band in edge["edge"]["bands"][m]:
                self.assertTrue(lo <= band[0] <= band[1] <= hi, f"{m}: the edge goes past a training limit")
        self.assertEqual(outside["box"]["front_ride_height"], [15.0, 25.0])
        broken = json.loads(json.dumps(h))
        broken["strata"][1]["edge"]["bands"]["fw_flap_angle"][1][1] = 23.0
        self.assertTrue(S.holdout_settings_problems(broken))

    def test_edge_pool_cases(self):
        h = json.loads((DIR/RULES["racecar_holdout"]["file"]).resolve().read_text())
        self.assertNotIn(h["edge_pool"]["seed"], {h["seed"] + k for k in range(3)})
        racecar = json.loads((DIR/RULES["sources"]["racecar"]["file"]).resolve().read_text())
        self.assertEqual(S.expand(h["edge_pool"]), racecar["universe"]["ids"]["edge"])
        import scipy

        if scipy.__version__ != h["scipy"]:
            with self.assertRaises(S.SplitError):
                S.generate_edge_pool(h, 48)
            return
        pool = S.generate_edge_pool(h)
        self.assertEqual(len(pool), S.HOLDOUT_STREAM_LENGTH)
        self.assertEqual([p["case_id"] for p in pool[:48]], racecar["universe"]["ids"]["edge"])
        self.assertTrue(all(p["case_id"] is None for p in pool[48:]))
        edge = h["strata"][1]
        for p in pool:
            m = edge["edge"]["rotation"][p["stream_index"] % len(edge["edge"]["rotation"])]
            self.assertTrue(any(a <= p[m] <= b for a, b in edge["edge"]["bands"][m]), p)
            for k in h["params"]:
                if k != m:
                    self.assertTrue(edge["box"][k][0] <= p[k] <= edge["box"][k][1], p)

    def test_no_shapes_before_the_freeze(self):
        self.assertFalse((DIR/"freeze.json").exists())
        holdout = (DIR/RULES["racecar_holdout"]["file"]).resolve()
        if holdout.exists():
            self.assertNotIn("shapes", json.loads(holdout.read_text()))


if __name__ == "__main__":
    unittest.main()
