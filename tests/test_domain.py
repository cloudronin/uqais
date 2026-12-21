"""Per-source domain settings: the quantity of interest, its unit, thresholds per risk tier, hidden variables.

Made-up cases, temporary domain folders, and the committed domain files. No kept-back answer is read: the
DrivAerML checks compare predictions only, from cases.csv, which holds no kept-back answer.
"""
import contextlib
import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uqais import baselines, cases, domain, methods, score, search, splits, variants

try:
    from tests.test_search import HEAD, ON_TIME, frozen_root, record
except ImportError:
    from test_search import HEAD, ON_TIME, frozen_root, record


def made_up(n, part, prefix, extra=None):
    return [{"case_id": f"{prefix}{i}", "source": "made-up", "part": part, "x": i / n, "qoi_predicted": 1.0,
             "qoi_reference": 1.0 + 0.01 * (i % 3), **(extra or {})} for i in range(n)]


class Files(unittest.TestCase):
    def test_every_source_has_a_valid_domain_file(self):
        for source in splits.rules()["sources"]:
            self.assertEqual(domain.problems(json.loads(domain.path(source).read_text())), [], source)
            self.assertEqual(domain.load(source)["source"], source)

    def test_todays_values_are_the_defaults(self):
        race = domain.load("racecar")
        self.assertEqual((race["quantity"], race["unit"]), ("downforce area", "m^2"))
        self.assertEqual(domain.hidden("racecar"), ["freestream_speed"])
        self.assertEqual(race["tiers"], {"red": 0.05, "yellow": 0.10, "green": 0.20})
        drag = domain.load("drivaerml")
        self.assertEqual((drag["unit"], drag["raw_unit"], drag["scale"]), ("drag counts", "Cd", 1000))
        self.assertEqual(domain.tiers("drivaerml"), {"red": 5, "yellow": 10, "green": 20})
        self.assertIn("0.001 Cd", drag["notes"]["unit"])
        self.assertEqual(domain.primary("drivaerml"), ("yellow", 10))
        self.assertEqual(domain.primary("racecar"), ("yellow", 0.10))
        for source in ("drivaerml", "racecar"):
            self.assertIn("Labeled default", domain.load(source)["notes"]["primary_tier"])
        self.assertEqual(domain.load("pipe")["unit"], "Nu")
        self.assertEqual(domain.out_of_range("drivaerml")[:2], ("guard_isolation_score", 0.008298))
        self.assertEqual(domain.out_of_range("pipe")[:2], ("guard_closure_fired", 1))
        self.assertEqual(domain.spread("pipe"), "guard_predicted_std")
        for source in ("coldplate", "superwing", "carbench"):
            self.assertIsNone(domain.load(source)["quantity"])

    def test_no_thresholds_means_pass_them(self):
        for source in ("pipe", "coldplate"):
            with self.assertRaises(domain.DomainError):
                domain.tiers(source)
        with self.assertRaises(domain.DomainError):
            domain.load("no-such-source")

    def test_the_files_sit_outside_the_split(self):
        manifest = (splits.splits_dir() / "MANIFEST.sha256").read_text()
        self.assertNotIn("domains", manifest)
        self.assertNotEqual(domain.DIR.parent, splits.splits_dir())


class Problems(unittest.TestCase):
    good = {"source": "car", "quantity": "lift", "unit": "N", "raw_unit": "N", "scale": 1,
            "tiers": {"low": 5, "high": 1}, "primary_tier": "high",
            "hidden": [{"name": "speed", "unit": "m/s"}], "guards": {"out_of_range": None, "spread": None}}

    def test_a_good_file(self):
        self.assertEqual(domain.problems(self.good), [])
        self.assertEqual(domain.problems(dict(self.good, primary_tier=None)), [])

    def test_bad_files(self):
        bad = [dict(self.good, tiers={"low": 0}), dict(self.good, tiers={"low": -1}),
               dict(self.good, primary_tier="middle"), dict(self.good, scale=0),
               dict(self.good, quantity=None), dict(self.good, unit=""),
               dict(self.good, hidden=[{"name": "qoi_reference"}]), dict(self.good, hidden=[{"name": "abs_error"}]),
               dict(self.good, hidden=[{"name": "speed"}, {"name": "speed"}]), dict(self.good, colour="red"),
               dict(self.good, guards={"out_of_range": {"column": "speed", "at_or_above": 1, "from": "x"}}),
               dict(self.good, guards={"out_of_range": {"column": "g"}}),
               dict(self.good, tiers={}, primary_tier="high")]
        for doc in bad:
            self.assertTrue(domain.problems(doc), doc)

    def test_a_new_vehicle_is_a_new_file(self):
        with TemporaryDirectory() as tmp:
            Path(tmp, "car.json").write_text(json.dumps(self.good))
            self.assertEqual(domain.tiers("car", tmp), {"low": 5, "high": 1})
            self.assertEqual(domain.primary("car", tmp), ("high", 1))
            self.assertEqual(domain.hidden("car", tmp), ["speed"])
            Path(tmp, "other.json").write_text(json.dumps(self.good))
            with self.assertRaises(domain.DomainError):
                domain.load("other", tmp)


class Express(unittest.TestCase):
    def test_scale_and_hidden(self):
        doc = {"scale": 1000, "hidden": [{"name": "speed"}], "guards": {"spread": "guard_std"}}
        row = domain.express(doc, {"case_id": "a", "qoi_predicted": 0.25, "qoi_reference": 0.3, "guard_std": 0.002,
                                   "speed": 40, "x": 0.25})
        self.assertEqual(row, {"case_id": "a", "qoi_predicted": 250.0, "qoi_reference": 300.0, "guard_std": 2.0,
                               "hidden_speed": 40, "x": 0.25})
        seen, hidden = domain.split_hidden(row)
        self.assertNotIn("hidden_speed", seen)
        self.assertEqual(hidden, {"case_id": "a", "hidden_speed": 40})

    def test_drivaerml_predictions_are_in_drag_counts(self):
        raw = {}
        with open(splits.ROOT / "studies/drivaerml/fullrun-results/per_car.csv") as f:
            for r in csv.DictReader(f):
                raw[r["run"]] = float(r["cd_predicted"])
        with TemporaryDirectory() as tmp:
            cases.write("drivaerml", tmp)
            table = cases.read(Path(tmp) / "cases.csv")
            self.assertFalse((Path(tmp) / "hidden.csv").exists())
        self.assertEqual(len(table), 145)
        for c in table:
            self.assertAlmostEqual(c["qoi_predicted"], raw[c["case_id"]] * 1000, places=9)

    def test_drivaerml_variant_is_in_drag_counts(self):
        r = variants.recipe("drivaerml", subset=250, seed=2)
        train = variants.plan(r)["train"]
        pool, _ = variants._drivaerml_pool()
        stratum, kept = variants.parent_split("drivaerml")
        rows = [{"run": i, "cd_predicted": 0.300, "cd_reference": 0.312, "isolation_score": 0.008,
                 "outside_parameter_box": 0} for i in sorted(set(pool) | set(stratum), key=splits.natural)
                if i not in kept and i not in train]
        with TemporaryDirectory() as tmp:
            info = variants.make(r, tmp, results=rows)
            table = cases.read(Path(tmp) / "cases.csv")
        self.assertEqual(info["unit"], "drag counts")
        self.assertAlmostEqual(info["error_on_build_and_bound"]["max_abs"], 12.0, places=6)
        self.assertTrue(all(abs(c["qoi_predicted"] - 300.0) < 1e-9 for c in table))


class Hidden(unittest.TestCase):
    def test_features_never_pick_a_hidden_variable(self):
        build = made_up(10, "build", "u", {"hidden_speed": 40.0})
        self.assertEqual(baselines.features(build), ["qoi_predicted", "x"])

    def test_methods_refuse_a_hidden_variable(self):
        build, bound = made_up(40, "build", "u"), made_up(40, "bound", "b")
        kept = [{k: v for k, v in c.items() if not splits.is_answer(k)} for c in made_up(10, "kept_back", "k")]
        kept[3]["hidden_speed"] = 40.0
        with TemporaryDirectory() as tmp:
            with self.assertRaises(domain.DomainError):
                methods.write_predictions(methods.OneEntryTable(), build, bound, kept, Path(tmp) / "p.jsonl", "made-up")
            self.assertFalse((Path(tmp) / "p.jsonl").exists())

    def test_the_search_refuses_a_hidden_variable(self):
        kept = made_up(10, "kept_back", "k")
        s = search.Surrogate("a", "made-up", made_up(40, "build", "u", {"hidden_speed": 1.0}), made_up(40, "bound", "b"),
                             [{k: v for k, v in c.items() if not splits.is_answer(k)} for c in kept], kept)
        with self.assertRaises(domain.DomainError):
            search.evaluate(lambda _: methods.OneEntryTable(), search.DevPool.of([s]), {"made-up": {"t": 0.1}})


class Readers(unittest.TestCase):
    def test_search_takes_each_parents_tiers(self):
        kept = made_up(10, "kept_back", "k")
        s = search.Surrogate("a", "drivaerml", made_up(40, "build", "u"), made_up(40, "bound", "b"),
                             [{k: v for k, v in c.items() if not splits.is_answer(k)} for c in kept], kept)
        pool = search.DevPool.of([s])
        self.assertEqual(search.pool_thresholds(pool), {"drivaerml": {"red": 5, "yellow": 10, "green": 20}})
        res = search.evaluate(lambda _: methods.OneEntryTable(), pool)
        self.assertEqual(set(res["surrogates"][0]["share_served"]), {"red", "yellow", "green"})
        with self.assertRaises(domain.DomainError):
            search.pool_thresholds(search.DevPool.of([search.Surrogate("p", "pipe", [], [], [], [])]))

    def test_random_search_takes_the_tiers(self):
        self.assertEqual(methods.make("random-search", "drivaerml").thresholds, [5.0, 10.0, 20.0])
        with self.assertRaises(domain.DomainError):
            methods.make("random-search", "pipe")

    def test_luminary_rebuild_reads_its_guard(self):
        m = methods.make("luminary-rebuild", "drivaerml")
        self.assertEqual((m.column, m.threshold, m.spread), ("guard_isolation_score", 0.008298, None))
        self.assertEqual(methods.make("luminary-rebuild", "pipe").spread, "guard_predicted_std")
        with self.assertRaises(ValueError):
            methods.make("luminary-rebuild", "racecar")

    def test_scorer_needs_thresholds_where_none_are_declared(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            score.main(["pipe", "no-such-predictions.jsonl", "no-such-answers.csv"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("no thresholds declared", err.getvalue())
        with TemporaryDirectory() as tmp:
            unnamed = dict(json.loads(domain.path("drivaerml").read_text()), primary_tier=None)
            (Path(tmp) / "drivaerml.json").write_text(json.dumps(unnamed))
            err = io.StringIO()
            with mock.patch.object(domain, "DIR", Path(tmp)), contextlib.redirect_stderr(err), \
                    self.assertRaises(SystemExit) as caught:
                score.main(["drivaerml", "no-such-predictions.jsonl", "no-such-answers.csv"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("no primary tier", err.getvalue())


class Freeze(unittest.TestCase):
    """The freeze record against the holdout's domain file, read at the freeze commit (patched here)."""

    def setUp(self):
        quiet = contextlib.redirect_stderr(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def write(self, record, racecar):
        from uqais import freeze

        real = splits._git_show

        def show(commit, rel):
            if rel == "studies/domains/racecar.json":
                return None if racecar is None else json.dumps(racecar).encode()
            return real(commit, rel)

        with TemporaryDirectory() as tmp, mock.patch.object(splits, "_git_show", show):
            root = frozen_root(tmp)
            return freeze.write(record, HEAD, root, today=ON_TIME)

    def test_units_and_t_must_match(self):
        race = json.loads(domain.path("racecar").read_text())
        doc = self.write(record(), race)
        self.assertEqual((doc["domain"]["unit"], doc["domain"]["hidden"]), ("m^2", ["freestream_speed"]))
        self.assertEqual(len(doc["domain"]["sha256"]), 64)
        for bad in (dict(record(), T={"value": 0.1, "unit": "ft^2"}),
                    dict(record(), signed_use=dict(record()["signed_use"], unit="N"))):
            with self.assertRaises(splits.SplitError):
                self.write(bad, race)
        signed = dict(race, tiers={"screening": 0.2}, primary_tier="screening")
        with self.assertRaises(splits.SplitError):
            self.write(record(), signed)
        self.assertEqual(self.write(dict(record(), T={"value": 0.2, "unit": "m^2"}), signed)["T"]["value"], 0.2)
        with self.assertRaises(splits.SplitError):
            self.write(record(), None)
        with self.assertRaises(splits.SplitError):
            self.write(record(), dict(race, quantity=None, unit=None))


if __name__ == "__main__":
    unittest.main()
