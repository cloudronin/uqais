"""Fabricated data only. No study dataset loaders or model training on real cases."""
import csv
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from uqais.replay.external import Router
from uqais.replay.ledger import Ledger, route
from uqais.replay.pack import digest, load, parse
from uqais.replay.plugins import runner, study
from uqais.replay.report import run, settings
from uqais.replay.sweep import prepare, deliver

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/"examples/replay"
CONFIG = EX/"reference.toml"


class Replay(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        inputs, self.truth, _, _ = load(EX/"packs", "toy", "linear", "all")
        self.rows, self.seeds = prepare(inputs, 0)
        self.plugin = Router(EX/"example_router.py", digest((EX/"example_router.py").read_bytes()), 30)

    def test_settings(self):
        for old, new in [(b"[25, 50, 75]", b"[101]"), (b"[0]", b"[0,0]"),
                         (b'"all"', b'"bogus"'), (b"[0]", b"[true]")]:
            with self.assertRaises(ValueError):
                settings(CONFIG.read_bytes().replace(old, new), EX)
        for args in [("unlisted", "linear", "all"), ("toy", "bad", "all"), ("toy", "linear", "bad")]:
            with self.assertRaises(ValueError):
                load(EX/"packs", *args)
        rows, *_ = load(EX/"packs", "toy_shift", "curved", "long")
        self.assertEqual(len(rows), 120)
        self.assertEqual({r["group"] for r in rows}, {"long"})

    def test_rights_and_split_fail_closed(self):
        shutil.copytree(EX/"packs", self.tmp/"packs")
        pack = self.tmp/"packs/toy"
        for name, token in [("facts.toml", "rights"), ("facts.toml", "units"), ("facts.toml", "goal"),
                            ("facts.toml", "source"), ("cases.csv", "split"),
                            ("reference.csv", "truth"), ("predictions/linear.csv", "pred")]:
            file = pack/name
            original = file.read_text()
            file.write_text(original.replace(token, "unknown"))
            with self.assertRaises(ValueError):
                load(self.tmp/"packs", "toy", "linear", "all")
            file.write_text(original)
        with self.assertRaises(ValueError):
            prepare(self.rows + [dict(split="pool")], 0)
        for data in (b"a,1\na,2", b"a,nan", b",1"):
            with self.assertRaises(ValueError):
                parse(b"case_id,pred\n" + data, ["case_id", "pred"])

    def test_equal_paid_prefix_before_any_fallback(self):
        setup = {r["case_id"] for r in self.rows if r["split"] != "test"}
        for name in ("fast", "all_cfd", "random", "v012", "guardrails", "tacr", "example_router"):
            options = {"plugin": self.plugin} if name == "example_router" else {}
            if name == "random":
                options.update(match=12, random_seed=self.seeds["random"])
            first = []
            def guarded(k):
                self.assertIn(k, self.truth if name == "random" else setup)
                self.assertNotIn(k, first)
                first.append(k)
                return self.truth[k]
            ledger, original = route(self.rows, name, 120, 0, ROOT, guarded, **options)
            changed = {k: v if k in first else v + 137 for k, v in self.truth.items()}
            second, modified = route(self.rows, name, 120, 0, ROOT, changed.__getitem__, **options)
            self.assertEqual((ledger.events, original), (second.events, modified))
            self.assertEqual(len(first), len(ledger.paid))
            self.assertLessEqual(len(first), 120)

    def test_masks_match_direct_frozen_runner(self):
        # Compare to the trusted scorer on complete fabricated answers only.
        path = self.tmp/"fixture.csv"
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=[*self.rows[0], "truth"])
            writer.writeheader()
            for r in self.rows:
                writer.writerow(r | {"truth": self.truth[r["case_id"]]})
        paid = {r["case_id"]: self.truth[r["case_id"]] for r in self.rows if r["split"] != "test"}
        import jax
        self.assertEqual((jax.__version__, jax.default_backend()), ("0.12.2", "cpu"))
        for name in ("v012", "guardrails", "tacr"):
            with runner(ROOT, name) as c:
                t = c.read_table(path)
                if name == "tacr":
                    direct = c.narrow(c.tacr_bar(t, 0)[0], .010, False)
                else:
                    direct = c.v012(t, .010) if name == "v012" else c.guardrails(t, t["err"] <= .010)[0]
            np.testing.assert_array_equal(study(ROOT, name, self.rows, paid, 0), direct)

    def test_plugin_boundary(self):
        file = self.tmp/"router.py"
        for body in ("open('reference.csv')", "['missing']", "[rows[0]['case_id']]*2",
                     "[r['case_id'] for r in rows if r['split']=='test'][:1]",
                     "[r['case_id'] for r in rows][:4]"):
            file.write_text("def request_checks(rows, paid, budget): return " + body)
            plug = Router(file, digest(file.read_bytes()))
            with self.assertRaises(ValueError):
                route(self.rows, "trial", 3, 0, ROOT, self.truth.__getitem__, plugin=plug)
        with self.assertRaises(ValueError):
            Router(file, "0"*64)

    def test_frozen_shortlist_no_reselection(self):
        rows = [dict(case_id=str(i), pred=i) for i in range(7)]
        truth = {str(i): 20-i for i in range(7)}
        ledger = Ledger(rows, truth.__getitem__)
        decisions = [dict(case_id=str(i), to_solver=False, warning=False) for i in range(7)]
        r = deliver(rows, ledger, decisions)
        self.assertEqual(r["shortlist"], list("01234"))
        self.assertEqual(r["confirmed"], list("43210"))
        self.assertEqual(r["confirmations"], 5)
        self.assertEqual(ledger.call("0", "finalist"), 20)
        self.assertFalse(ledger.events[-1]["charged"])

    def test_own_method_and_paired_summary(self):
        folder = self.tmp/"examples/replay"
        shutil.copytree(EX, folder)
        cfg = folder/"reference.toml"
        cfg.write_text(cfg.read_text().replace('method = "all"', 'method = "example_router"')
                       .replace('regime = "all"', 'regime = "short"').replace('[0]', '[0, 1]')
                       .replace('[25, 50, 75]', '[25]').replace('["deal", "shared"]','["deal"]')
                       + '\n[plugins]\nexample_router = "' + digest((folder/"example_router.py").read_bytes()) + '"\n')
        grid = run(cfg, self.tmp/"custom")
        self.assertEqual(len(grid), 3)
        self.assertEqual(grid[1]["vs_fast"]["count"], 2)
        self.assertIsNotNone(grid[1]["vs_random_example_router"]["sd"])

    def test_grid_and_reproducibility(self):
        for name in ("a", "b"):
            grid = run(CONFIG, self.tmp/name)
            self.assertEqual(len(grid), 32)
        self.assertEqual((self.tmp/"a/SHA256SUMS").read_bytes(), (self.tmp/"b/SHA256SUMS").read_bytes())
        with self.assertRaises(FileExistsError):
            run(CONFIG, self.tmp/"a")
        audit = [json.loads(l) for l in (self.tmp/"a/audit.jsonl").read_text().splitlines()]
        index = {(r["budget"], r["method"]): r for r in audit}
        for r in audit:
            if "blocked" in r:
                continue
            m = r["metrics"]
            q = r["pre_checks"] + r["confirmations"]
            self.assertEqual(m["net"], m["trusted"] - 10*m["wrong"])
            self.assertEqual(m["raw_saved"], len(self.rows)-q-r["fallback"])
            self.assertEqual(len({e["case_id"] for e in r["ledger"]}), m["calls"])
            if r["method"].startswith("random_"):
                self.assertEqual(len(r["pre_final_paid"]), len(index[r["budget"],r["method"][7:]]["pre_final_paid"]))
        self.assertEqual(index[25,"all_cfd"]["duplicates"], 5)
        self.assertEqual(index[25,"fast"]["metrics"]["calls"], 5)
        self.assertFalse(any("blocked" in r for r in audit))

    def test_costs(self):
        from uqais.replay.sweep import cell
        rows, seeds = prepare(self.rows, 0, 84)
        for method in ("v012", "all_cfd"):
            result = cell(rows, self.truth, 0, seeds, method, "count:84", ROOT,
                          dict(training_runs=339, limit=.010, x=["x_width","x_length"], h=[]))
            m = result["metrics"]
            self.assertEqual(m["calls_with_training"], 240 + (339 if method == "v012" else 0))
            self.assertEqual(m["net"], 0)
            if method == "v012":
                with runner(ROOT, method) as c:
                    zeros = np.zeros(156, dtype=bool)
                    direct = c.score(zeros, zeros, zeros, 84)
                    self.assertEqual(m["routed_before_final"]["net"], direct["net_runs_saved"])

    def test_pinned_custom_schema(self):
        pack = self.tmp/"own_demo"
        shutil.copytree(EX/"packs/toy", pack)
        f = pack/"facts.toml"
        original = f.read_text().replace('"toy"', '"own_demo"')
        f.write_text(original.replace('sealed = false', 'sealed = true'))
        with self.assertRaisesRegex(ValueError, "sealed"):
            load(self.tmp, "own_demo", "linear", "all", digest(f.read_bytes()))
        f.write_text(original)
        rows, *_ = load(self.tmp, "own_demo", "linear", "all", digest(f.read_bytes()))
        self.assertEqual(len(rows), 240)
        with self.assertRaisesRegex(ValueError, "row 2 column pred"):
            parse(b"case_id,pred\nx,nan", ["case_id","pred"])

    def test_own_table(self):
        import contextlib
        import io
        from uqais.replay import table
        rows, x, h, _, extra = table.read(EX/"table.csv")
        self.assertEqual((x, h, extra), (["x_width", "x_length"], [], []))
        self.assertEqual({r["case_id"]: (float(r["truth"]), float(r["pred"])) for r in rows},
                         {r["case_id"]: (self.truth[r["case_id"]], r["pred"]) for r in self.rows})
        # The same cases, renamed, in other units, with only the needed columns: the same decisions.
        plain = self.tmp/"plain.csv"
        with plain.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["pred", "truth", "x_a", "x_b", "group", "note"])
            for r in rows:
                writer.writerow([float(r["pred"])*1000, float(r["truth"])*1000, r["x_width"], r["x_length"], r["group"], "n, n"])
        text = []
        for name, source, limit in (("a", EX/"table.csv", "0.010"), ("b", plain, "10")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                table.main([str(source), "--limit", limit, "--units", "N/m\u00b2", "--limit-source", "made up",
                            "--deals", "2", "--budgets", "50", "--out", str(self.tmp/name)])
            text.append([line for line in out.getvalue().splitlines() if line.lstrip().startswith("50%")])
        self.assertEqual(text[0], text[1])
        self.assertEqual(len(text[0]), 8)
        grid = run(self.tmp/"a/input/replay.toml", self.tmp/"again")
        self.assertEqual((self.tmp/"again/grid.json").read_bytes(), (self.tmp/"a/result/grid.json").read_bytes())
        self.assertGreater(grid[0]["wrong"], 0)

    def test_own_table_goal_router_and_errors(self):
        import contextlib
        import io
        from uqais.replay import table
        def go(body, name, *more):
            path = self.tmp/(name + ".csv")
            path.write_text(body)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
                try:
                    table.main([str(path), "--limit", "1", "--units", "Pa", "--limit-source", "made up", "--deals", "1",
                                "--budgets", "50", "--out", str(self.tmp/name), *more])
                except SystemExit:
                    return err.getvalue()
        good = "truth,pred,x_a\n" + "".join(f"{i},{i},{i}\n" for i in range(20))
        self.assertIsNone(go(good, "most", "--goal", "max", "--router", str(EX/"example_router.py")))
        audit = [json.loads(l) for l in (self.tmp/"most/result/audit.jsonl").read_text().splitlines()]
        self.assertEqual({r["method"] for r in audit}, {"fast", "example_router", "random_example_router"})
        self.assertEqual(audit[0]["confirmed"], [f"case-{i:05}" for i in range(20, 15, -1)])
        for body, message in (("truth,x_a\n1,1\n", "needs pred"), ("truth,pred\n1,1\n", "x_ input"),
                              (good + "1,oops,1\n", "row 22 column pred"), (good + "1,1\n", "2 values for 3 columns"),
                              (good.replace("x_a", "x_error"), "look like an answer")):
            self.assertIn(message, " ".join(go(body, "bad").split()))
            self.assertFalse((self.tmp/"bad/input").exists())

    def test_preassigned_budget(self):
        for n in (12, 36, 73, 108):
            lhs, _ = prepare(self.rows, 99, n)
            rhs, _ = prepare(self.rows, 99, n)
            self.assertEqual(lhs, rhs)
            self.assertEqual(sum(r["split"] == "build" for r in lhs), (35*n+50)//100)
            self.assertEqual(sum(r["split"] != "test" for r in lhs), n)
