"""Offline job contract on fabricated inputs."""
import csv
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import unittest

from uqais import jobs
from uqais.workflow import Recipe
from tests.test_steps import cases, run


class Jobs(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "live"
        self.designs = self.root / "designs.csv"
        self.rows, _, self.truth = cases(share=75)
        with self.designs.open("w", newline="") as f:
            writer = csv.DictWriter(f, list(self.rows[0]))
            writer.writeheader()
            writer.writerows(self.rows)

    def answers(self, ids):
        p = self.root / "values.csv"
        p.write_text("case_id,answer\n" + "".join(f"{k},{self.truth[k]}\n" for k in ids))
        return p

    def cli(self, *args, code=0):
        proc = subprocess.run(["uqais", "job", *args, "--json"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout[:200])
        return json.loads(proc.stdout)

    def test_restart(self):
        expected = run(Recipe(), self.rows, lambda ids, role: {k: self.truth[k] for k in ids})
        folder = self.folder
        jobs.start(folder, self.designs, limit=.01)
        while (ids := jobs.status(folder)["pending"]):
            jobs.answer(folder, self.answers(ids[-1:]))
            head = jobs.status(folder)["head"]
            with self.assertRaises(ValueError):
                jobs.answer(folder, self.answers(ids[-1:]))
            self.assertEqual(head, jobs.status(folder)["head"])
            if len(ids) > 1:
                jobs.answer(folder, self.answers(reversed(ids[:-1])))
        result = jobs.report(folder)["result"]
        self.assertEqual(result, json.loads(json.dumps(expected)))
        result.update(decisions=[], regions=[], promise="different")
        self.assertNotEqual(result, jobs.report(folder)["result"])
        for func in (jobs.status, jobs.report, jobs.next, jobs.run):
            with self.assertRaises(TypeError):
                func(folder, limit=.5)
        other = jobs.start(folder, self.designs, limit=.02, recipe=Recipe("flat", {"score": "flat-score"}))
        self.assertEqual(jobs.report(other["folder"])["spec"]["parent"]["head"], jobs.status(folder)["head"])
        self.assertEqual(other["received"], 0)
        self.assertEqual(jobs.report(folder)["spec"]["settings"]["limit"], .01)

    def test_commands(self):
        p = self.folder
        for action in ("check", "plan"):
            self.cli(action, self.designs, "--limit", ".01")
        first = self.cli("start", p, self.designs, "--limit", ".01")
        self.cli("next", p, "--output", self.root/"requests.csv")
        self.cli("status", p, "--limit", "2", code=2)
        data = self.cli("answer", p, self.answers(first["pending"]))
        while data["pending"]:
            data = self.cli("run", p, "--answers", self.answers(data["pending"]))
        self.assertEqual(self.cli("report", p)["role"], "done")
        self.cli("explain", p, first["pending"][0])

    def test_alterations(self):
        jobs.start(self.folder, self.designs, limit=.01)
        for name in ("job.json", "designs.csv", "recipe/recipe.toml"):
            p = self.folder/name
            original = p.read_bytes()
            p.write_bytes(original+b" ")
            with self.assertRaises(ValueError):
                jobs.status(self.folder)
            p.write_bytes(original)
        with sqlite3.connect(self.folder/"log.sqlite") as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM log")
            db.execute("UPDATE tip SET hash='bad'")
        with self.assertRaises(ValueError):
            jobs.report(self.folder)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            jobs.check(self.designs, limit=float("nan"))
        self.designs.write_text("case_id,group,split,pred,truth\na,A,test,1,0\n")
        with self.assertRaises(ValueError):
            jobs.check(self.designs, limit=.01)
