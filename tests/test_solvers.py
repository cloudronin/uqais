"""Synthetic solver jobs. The Allrun fixture does NOT run OpenFOAM."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from uqais import jobs, solvers


class Solvers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/"inputs.csv"
        self.job = self.root/"job"
        self.src.write_text("case_id,group,split,pred,x_speed,x_gap,x_step\n" + "".join(
            f"d{i},A,{role},24,0.28846,5.2,4.9\n"
            for i, role in enumerate(["build"]*5 + ["certify", "test"])))
        self.command = dict(kind="command", cwd=str(self.root), parser="json", timeout=5,
                            argv=[sys.executable, "-I", "-c",
                                  "import sys,json;print(json.dumps(dict(converged=True,value=float(sys.argv[1]))))",
                                  "{x_speed}"])

    def cli(self, *args, code=0):
        result = subprocess.run(["uqais", "job", *args, "--json"], text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout[:200])
        return json.loads(result.stdout)

    def test_default(self):
        plan = self.cli("plan", self.src, "--limit", ".1")
        self.assertEqual(plan["solver"]["kind"], "step")
        self.cli("start", self.job, self.src, "--limit", ".1")
        self.assertEqual(self.cli("run", self.job)["received"], 0)
        data = self.cli("run", self.job, "--execute", plan["execution_key"])
        self.assertEqual(data["role"], "done")
        self.assertEqual(data["received"], 7)
        for value in data["answers"].values():
            self.assertAlmostEqual(value/4.9, 4.896, places=2)
        self.assertEqual(data["head"], jobs.run(self.job, execute=plan["execution_key"])["head"])

    def test_command(self):
        spec = self.root/"command.json"
        spec.write_text(json.dumps(self.command))
        opts = [self.src, "--limit", ".1", "--solver", spec]
        plan = self.cli("plan", *opts)
        self.assertEqual(plan["solver"]["argv"][-1], "{x_speed}")
        self.cli("start", self.job, *opts)
        spec.write_text("{}")
        self.cli("run", self.job, "--execute", "wrong", code=2)
        result = self.cli("run", self.job, "--execute", plan["execution_key"])
        self.assertEqual(set(result["answers"].values()), {.28846})
        self.assertEqual(len(result["receipts"]), 7)
        self.assertEqual(jobs.report(self.job)["head"], result["head"])

    def test_failure_receipt(self):
        self.command["argv"] = [sys.executable, "-I", "-c", "raise SystemExit(9)"]
        opts = dict(limit=.1, solver=self.command)
        plan = jobs.check(self.src, **opts)
        jobs.start(self.job, self.src, **opts)
        result = self.cli("run", self.job, "--execute", plan["execution_key"], code=4)
        self.assertEqual(result["receipts"]["d0"]["exit"], 9)
        self.assertEqual(result["answers"], {"d0": None})
        self.assertEqual(jobs.report(self.job)["receipts"], result["receipts"])
        with self.assertRaises(ValueError):
            jobs.run(self.job, execute=plan["execution_key"])

    def test_timeout_and_parser(self):
        for program, parser, reason in [
            ("import time; time.sleep(3)", "number", "timeout"),
            ("print('nan')", "number", "finite"),
            ("import json; print(json.dumps(dict(value=1,converged=False)))", "json", "convergence"),
        ]:
            spec = self.command | dict(argv=[sys.executable, "-I", "-c", program], timeout=.3, parser=parser)
            value, receipt = solvers.solve(solvers.prepare(spec, []), {})
            self.assertIsNone(value)
            self.assertIn(reason, receipt["reason"])

    def test_synthetic_allrun(self):
        pipe = Path(__file__).resolve().parents[1]/"examples"/"pipe"
        case = shutil.copytree(pipe, self.root/"pipe")
        spec = dict(kind="openfoam", base=str(case), timeout=5, parameters={"x_speed":"0/U"},
                    output="sample/0/value.dat", scalar="areaAverage(p)")
        # Replace the solver in the temporary test copy only.
        script = """#!/bin/sh
set -eu
grep -q '0.28846 0 0' 0/U
mkdir -p postProcessing/sample/0
printf '# Time areaAverage(p)\\n40 2.5\\n' > postProcessing/sample/0/value.dat
echo 'Time = 40'
echo 'SIMPLE solution converged in 40 iterations'
echo End
"""
        for fixture, expected in [(script, 2.5), (script.replace("converged", "stopped"), None),
                                  (script.replace("40 2.5", "39 2.5"), None),
                                  (script.replace("areaAverage(p)", "other"), None)]:
            (case/"Allrun").write_text(fixture)
            plan = jobs.plan(self.src, limit=.1, solver=spec)
            value, receipt = solvers.solve(plan["solver"], dict(x_speed=.28846))
            self.assertEqual(value, expected, receipt)
        self.assertIn("@x_speed@", (case/"0/U").read_text())
        self.assertFalse((case/"postProcessing").exists())
        (case/"Allrun").write_text(script)
        value, receipt = solvers.solve(plan["solver"], dict(x_speed=.28846))
        self.assertIn("changed", receipt["reason"])
        with self.assertRaises(ValueError):
            jobs.plan(self.src, limit=.1, solver=spec | dict(output="../other"))

    def test_no_side_effects(self):
        flag = self.root/"flag"
        self.command["argv"] = [sys.executable, "-I", "-c", "open('flag','w').close()", "{x_speed}"]
        jobs.plan(self.src, limit=.1, solver=self.command)
        jobs.start(self.job, self.src, limit=.1, solver=self.command)
        self.assertFalse(flag.exists())
        self.command["argv"][-1] = "{case_id}"
        with self.assertRaises(ValueError):
            jobs.check(self.src, limit=.1, solver=self.command)
