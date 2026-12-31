"""Synthetic component checks with no downloads or installations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from uqais.workflow import FilePart, Recipe, play
from uqais.workflow.testing import boundary, check_recipe
from uqais.workflow.v012 import Prove


class Alternate(Prove):
    pass


class Always(Prove):
    def prove(self, plan, proof, job):
        return ["trust"]*len(proof)


class TooLoose(Prove):
    def prove(self, plan, proof, job):
        return ["trust" if len(p) >= self.fewest(plan["tries"])
                and sum(r["bad"] for r in p) <= 1 else "refuse" for p in proof]


class InvalidVersion(Prove):
    interface = "2"


class Mutator:
    def score(self, learn, cases, job):
        cases[0]["pred"] = 7
        return dict(learn=[0.]*len(learn), cases=[0.]*len(cases))


class PartKit(unittest.TestCase):
    def test_reference(self):
        data = check_recipe()
        self.assertEqual((data["paid"], data["unpaid"]), (55, 5))
        self.assertEqual(data["promise"], dict(wrong=.1, confidence=.95))
        self.assertEqual(data["boundary"]["exact_bad"], 1)
        self.assertEqual(data["boundary"]["exact_size"], 10)
        for k in ("restarted", "reversed_replies", "hidden_mutation", "repeat"):
            self.assertTrue(data[k])
        data["promise"]["wrong"] = 1
        self.assertEqual(Prove.promise["wrong"], .1)

    def test_custom_has_no_inherited_label(self):
        result = check_recipe(Recipe("other", dict(prove=Alternate, score="flat-score")))
        self.assertIsNone(result["promise"])
        self.assertTrue(result["boundary"]["trials"])
        rows = [dict(case_id=str(i), group="z", pred=0, split=role)
                for i, role in enumerate(["build"]*5+["certify"]+["test"])]
        raw = play(Recipe("bad", dict(prove=Always, score="flat-score")),
                   rows, lambda ids, role: dict.fromkeys(ids, 0), limit=.01, budget=6, seed=0)
        self.assertIsNone(raw["promise"])

    def test_invalid(self):
        for part in (Always, TooLoose, InvalidVersion, "flat-score"):
            with self.subTest(part=part), self.assertRaises(ValueError):
                boundary(Recipe("bad", dict(prove=part)))
        with self.assertRaisesRegex(ValueError, "mutated"):
            check_recipe(Recipe("bad", dict(score=Mutator)))

    def test_file_claim_and_position(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"example.py"
            path.write_text("""PROMISE = dict(wrong=.1, confidence=.95)
def fewest(tries):
    return 29 if tries == 1 else 36
def prove(plan, proof, job):
    return ["trust" if len(p) >= fewest(plan["tries"]) and not any(c["bad"] for c in p)
            else "refuse" for p in proof]
""")
            report = boundary(Recipe("file", {"prove": FilePart(path)}))
            self.assertEqual(report["exact_size"], 10)
            path.write_text(path.read_text().replace('not any(c["bad"] for c in p)', 'not p[0]["bad"]'))
            with self.assertRaisesRegex(ValueError, "position"):
                boundary(Recipe("file", {"prove": FilePart(path)}))

    def test_external_distribution(self):
        # Real wheel metadata and imports in two fresh interpreters. No pip install.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"pyproject.toml").write_text("""
[project]
name = "sample-axis-part"
version = "1.2.3"
[project.entry-points."uqais.parts"]
axis = "sample_axis:Axis"
[project.entry-points."uqais.recipes"]
outside = "sample_axis:recipe"
[tool.setuptools]
py-modules = ["sample_axis"]
""")
            (root/"sample_axis.py").write_text("""
class Axis:
    interface = "1"
    def __init__(self, scale=1):
        self.scale = scale
    def score(self, learn, cases, job):
        return {k: [self.scale*r["x"][0] for r in rows]
                for k, rows in (("learn", learn), ("cases", cases))}
def recipe():
    return {"score": ("axis", {"scale": 2})}
""")
            def invoke(code):
                proc = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout

            invoke("from setuptools.build_meta import build_wheel; build_wheel('dist')")
            prefix = """
import sys, json, glob
sys.path.insert(0, glob.glob('dist/*.whl')[0])
from uqais.workflow import Recipe, load_recipe
from uqais.workflow.testing import check_recipe
from sample_axis import Axis
"""
            saved = invoke(prefix + """
r = load_recipe('outside')
r.save('named')
Recipe('direct', dict(score=(Axis, {'scale':2}))).save('class')
print(json.dumps(r.describe()))
""")
            loaded = invoke(prefix + """
r = load_recipe('named/recipe.toml')
assert check_recipe(r)['unpaid'] == 5
assert check_recipe(load_recipe('class/recipe.toml'))['unpaid'] == 5
print(json.dumps(r.describe()))
""")
            self.assertEqual(json.loads(saved), json.loads(loaded))
            self.assertEqual(json.loads(saved)["steps"]["score"]["source"], "sample-axis-part 1.2.3")
