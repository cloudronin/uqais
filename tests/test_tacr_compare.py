"""studies/tacr-bakeoff: the pinned rebuilds of TACR and Available Guardrails, and compare.py, on made-up numbers only.

These check that the code runs, reads the table as told and counts right. They say nothing about which method is better."""
import csv
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "studies/tacr-bakeoff"
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "scipy", "sklearn", "jax"))


def load():
    spec = importlib.util.spec_from_file_location("tacr_compare", STUDY / "compare.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


class Pins(unittest.TestCase):
    def test_files_are_the_frozen_ones(self):
        frozen = dict(reversed(l.split()) for l in (STUDY.parent / "tacr-bakeoff-2/frozen.sha256").read_text().splitlines()
                      if l.count(" ") == 2)
        for f in ("studies/tacr-bakeoff/tacr.py", "studies/tacr-bakeoff-2/methods/fix3.py"):
            self.assertEqual(hashlib.sha256((STUDY.parents[1] / f).read_bytes()).hexdigest(), frozen[f])


@unittest.skipUnless(HAVE, "needs numpy, scipy, scikit-learn and jax")
class Compare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        cls.C, cls.tmp = load(), tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        r = np.random.default_rng(0); n = 700
        x = r.uniform(size=(n, 2)); truth = 5 + x[:, 0] + x[:, 1]
        x[300:, 1] *= 1.2                                                       # some later cases leave the training range
        pred = truth + r.normal(size=n) * np.where(x[:, 0] < .5, .02, .4)
        cls.rows = [dict(truth=t, pred=p, group="low" if a < .5 else "high", split="train" if i < 200 else "pool" if i < 500 else "test",
                         x_a=a, x_b=b, h_1=a, h_2=a * b, h_3=1 - b) for i, (t, p, (a, b)) in enumerate(zip(truth, pred, x))]

    def table(self, rows, drop=()):
        p = Path(self.tmp.name) / f"t{len(list(Path(self.tmp.name).iterdir()))}.csv"
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, [k for k in rows[0] if not k.startswith(tuple(drop) or ("\0",))], extrasaction="ignore")
            w.writeheader(); w.writerows(rows)
        return p

    def test_runs_and_writes(self):
        out = Path(self.tmp.name) / "r.json"
        for drop, error in (((), "abs"), (("h_",), "rel")):
            with redirect_stdout(io.StringIO()) as text:
                self.C.main([str(self.table(self.rows, drop)), "--tolerance", "0.1", "--error", error, "--out", str(out)])
            r = json.loads(out.read_text())
            self.assertEqual(r["cases"], dict(train=200, build=105, certify=195, test=200))
            m = r["methods"]
            for k in ("UQAIS v0.12", "TACR (our rebuild)", "Avail. Guardrails (ours)"):
                self.assertEqual(m[k]["proof_runs"], 300)
                self.assertIn(k, text.getvalue())
                self.assertEqual(len(r["trusted_rows"][k]), m[k]["trusted"])
                self.assertTrue(all(i >= 500 for i in r["trusted_rows"][k]))
            self.assertEqual((m["send everything"]["trusted"], m["send everything"]["net_runs_saved"]), (0, 0))
            self.assertEqual(m["trust everything"]["trusted"], 200)

    def test_counts_by_hand(self):
        import numpy as np
        m = self.C.score(np.array([1, 1, 1, 0, 1, 0], bool), np.array([0, 0, 1, 1, 0, 0], bool), np.array(list("aabbbb")), 2)
        self.assertEqual((m["trusted"], m["missed"], m["net_runs_saved"], m["break_even"]), (4, 1, 3 - 9 - 2, None))
        self.assertEqual(m["groups"]["b"], dict(cases=4, trusted=2, missed=1, missed_share=.5))
        m = self.C.score(np.ones(10, bool), np.zeros(10, bool), np.array(["a"] * 10), 25)
        self.assertEqual((m["net_runs_saved"], m["break_even"]), (-15, 25))

    def test_bar_becomes_a_tolerance(self):
        import numpy as np
        h = np.array([.05, .1, .2, np.inf])
        self.assertEqual(self.C.narrow(h, .1, False).tolist(), [True, True, False, False])
        self.assertEqual(self.C.narrow(np.log10([1.05, 1.2]), .1, True).tolist(), [True, False])

    def test_cells(self):
        t = self.C.read_table(self.table(self.rows))
        tr = t["at"]["train"]
        self.assertTrue(all(c[1:] == (1, 1) for c in (t["cell"][i] for i in tr)))           # both edges count as inside
        self.assertTrue(any(c[2] == 2 for c in t["cell"]))
        t = self.C.read_table(self.table([r for r in self.rows if r["split"] != "train"], ("h_",)))
        self.assertEqual(set(t["cell"]), {("low",), ("high",)})

    def test_v012_is_the_unedited_file(self):
        """The file as saved, stopped after three cuts by running out of them, sends the same share as the wrapper."""
        import numpy as np
        t = self.C.read_table(self.table(self.rows)); at, none = t["at"], np.array([], int)
        ex = dict(rows=[dict(cell=c) for c in t["cell"]], err=t["err"], X=np.column_stack([t["X"], t["p"]]), groups=t["group"],
                  cuts=[(at["build"], at["certify"], none)] * 3, test=at["test"])
        space, argv = dict(__name__="fix3"), sys.argv
        sys.argv = ["fix3.py", "made-up", "0.1"]; sys.modules["examples"] = types.SimpleNamespace(small=lambda *_: ex)
        try:
            with self.assertRaises(IndexError):
                exec(compile(self.C.FIX3.read_text(), "fix3", "exec"), space)
        finally:
            sys.argv = argv; del sys.modules["examples"]
        got = [1 - self.C.v012(t, .1, s).mean() for s in range(3)]
        self.assertEqual([float(x) for x in space["sent"]], [float(x) for x in got])
        self.assertLess(min(got), 1)

    def test_guardrails_against_the_paper(self):
        """The worked numbers printed in arXiv 2609.22048: 179 cases for one group, 450 each for fifty, and 0.2761."""
        import numpy as np
        from scipy.stats import binom
        sys.path.insert(0, str(STUDY)); import ag
        for n, gamma in ((179, .05), (450, .001)):
            self.assertGreaterEqual(float(ag.availability(n, .05, gamma)), .8)
            self.assertLess(float(ag.availability(np.arange(1, n), .05, gamma).max()), .8)
        m = np.arange(59)
        self.assertAlmostEqual(float((binom.pmf(m, 58, .5) * ag.availability(m, 0., .05)).sum()) * .5, .2761, 4)

    def test_guardrails_plan(self):
        import itertools
        import numpy as np
        sys.path.insert(0, str(STUDY)); import ag
        r = np.random.default_rng(3); n = 600; cls = r.integers(0, 6, n); F = r.normal(size=(n, 2)); right = r.uniform(size=n) > np.where(cls < 4, .01, .4)
        # the dynamic program finds the best of all cuts of the order into 3 runs
        s = ag.logistic(F, right, cls, 6, np.arange(200)); m, e = ag.counts(s, right, cls, 6, np.arange(200)); order = np.array([2, 0, 1, 5, 3, 4])
        worth = lambda u: ag.best_start(ag.by_unit(m, u, 3), ag.by_unit(e, u, 3), 200, 400, .1 / 3)[0].sum()
        every = []
        for a, b in itertools.combinations(range(1, 6), 2):
            u = np.empty(6, int); u[order[:a]] = 0; u[order[a:b]] = 1; u[order[b:]] = 2; every.append(worth(u))
        self.assertAlmostEqual(worth(ag.cut_best(order, m, e, 200, 400, 3, .1 / 3)), max(every), 12)
        # labels of cases outside plan and cert are never read
        plan, cert = np.arange(200), np.arange(200, 500); on, _ = ag.run(F, right, cls, plan, cert, 3)
        flip = right.copy(); flip[500:] = ~flip[500:]
        self.assertTrue((on == ag.run(F, flip, cls, plan, cert, 3)[0]).all()); self.assertTrue(on.any())
        # nothing certifies when everything is wrong, everything does when all is right
        self.assertFalse(ag.run(F, np.zeros(n, bool), cls, plan, cert, 3)[0].any())
        self.assertTrue(ag.run(F, np.ones(n, bool), cls, plan, cert, 3)[0].all())

    def test_limit_question(self):
        """TACR's own question. v0.12 gives no answer, and a wrong side counts as a miss."""
        out = Path(self.tmp.name) / "l.json"
        with redirect_stdout(io.StringIO()) as text:
            self.C.main([str(self.table(self.rows)), "--question", "limit", "--limit", "6", "--out", str(out)])
        m = json.loads(out.read_text())["methods"]
        self.assertNotIn("UQAIS v0.12", m); self.assertIn("no answer", text.getvalue())
        wrong = sum((r["pred"] > 6) != (r["truth"] > 6) for r in self.rows[500:])
        self.assertEqual(m["trust everything"]["missed"], wrong)

    def test_made_up_problems(self):
        """The known chances agree with counts, the methods share the cases, and the lock names the files that made the results."""
        import numpy as np
        sys.path.insert(0, str(STUDY)); import problems as P
        for q in P.PROBLEMS:
            t, law, x = P.draw(q, 100, 0); bad = t["err"] > P.T
            self.assertAlmostEqual(bad.mean(), P.chance_outside(law, P.T).mean(), delta=.03)
            tau = np.quantile(t["g"], .7)
            self.assertAlmostEqual(self.C.wrong_side(t, tau).mean(), P.chance_other_side(law, t["p"], tau).mean(), delta=.03)
            self.assertEqual({k: len(v) for k, v in t["at"].items()}, dict(train=400, build=35, certify=65, test=4000))
        r = self.C.made_up_one((2, 300, 0))
        self.assertEqual(r["send everything"]["trusted"], 0); self.assertEqual(r["trust everything"]["trusted"], 1)
        self.assertEqual(r, self.C.made_up_one((2, 300, 0)))
        lock = dict(reversed(l.split()) for l in (STUDY / "made-up.lock.sha256").read_text().splitlines())
        for f in ("problems.py", "ag.py", "tacr.py", "../tacr-bakeoff-2/methods/fix3.py"):
            self.assertEqual(hashlib.sha256((STUDY / f).read_bytes()).hexdigest(), lock[f])

    def test_says_no(self):
        run = lambda *a: subprocess.run([sys.executable, str(STUDY / "compare.py"), *map(str, a)], capture_output=True, text=True)
        r = run(self.table(self.rows)); self.assertNotEqual(r.returncode, 0); self.assertIn("--tolerance", r.stderr)
        no_train = [r for r in self.rows if r["split"] != "train"]
        for rows, word in ((no_train, "train"), ([dict(r, split="later") for r in self.rows], "unknown split"),
                           ([dict(r, pred="") for r in self.rows], "numbers"), ([dict(r, x_a="nan") for r in self.rows], "finite")):
            with self.assertRaisesRegex(ValueError, word):
                self.C.read_table(self.table(rows))


@unittest.skipUnless(HAVE, "needs numpy, scipy, scikit-learn and jax")
class RealSets(unittest.TestCase):
    def mod(self):
        sys.path.insert(0, str(STUDY))
        import real_sets
        return real_sets

    def test_saved_counts_give_the_written_verdicts(self):
        R = self.mod(); runs = json.loads((STUDY / "results/real-sets.json").read_text())["vary"].values(); got = {}
        for r in runs:
            a = R.summary(r, "v0.12", R.POOL)
            for m in R.METHODS[1:]:
                if m in r[0]["tally"]: got.setdefault(m, []).append(R.verdict(a, R.summary(r, m, R.POOL)))
        self.assertEqual({m: (v.count(1), v.count(-1), v.count(0)) for m, v in got.items()},
                         {"TACR": (44, 5, 59), "TACR held-out": (46, 8, 54), "AG": (35, 16, 57), "AG 95%": (35, 14, 59), "AG same promise": (31, 3, 38), "trust everything": (90, 15, 3)})

    def test_a_case_on_the_edge_of_the_training_range_is_inside(self):
        import numpy as np
        X = np.array([[0.], [1.], [2.], [-.1], [2.1]])
        self.assertEqual(self.mod().cells(X, [0.], [2.], {0: [1.]}), [(1,), (2,), (2,), (0,), (3,)])

    def test_archived_set_is_tables_only(self):
        with tempfile.TemporaryDirectory() as d:
            for command in ("headline", "vary"):
                proc = subprocess.run([sys.executable, str(STUDY / "real_sets.py"), command, d, "drivaerml"],
                                      capture_output=True, text=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("historical only", proc.stderr)

    def test_a_different_file_stops_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "chf_public.csv").write_text("x"); self.assertRaises(SystemExit, self.mod().pinned, d, "chf_public.csv")


if __name__ == "__main__":
    unittest.main()
