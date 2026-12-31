"""Exercise installed commands on the pinned fabricated pack only."""
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile
import unittest

from uqais import jobs
from uqais.experiments import history, _summarize

EX = Path(__file__).resolve().parents[1]/"examples"/"replay"


class Experiments(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(EX/"packs"/"toy", self.root/"packs"/"toy")
        self.cfg = self.root/"trial.toml"
        self.cfg.write_text((EX/"reference.toml").read_text().replace("[0]", "[3, 8, 21]")
                            .replace("[25, 50, 75]", "[1, 75]"))

    def cli(self, *args, code=0):
        p = subprocess.run(["uqais", *args, "--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout[:200])
        return json.loads(p.stdout)

    def test_history_and_pairs(self):
        folder = self.root/"comparison"
        trial = self.cli("compare", self.cfg, "--out", folder,
                         "--swap", "score=flat-score", "--swap", "act=warn-act")
        self.assertEqual(trial, self.cli("history", folder))
        audit = [json.loads(s) for s in (folder/"audit.jsonl").read_text().splitlines()]
        self.assertEqual(len(audit), 28)
        for i in range(0, len(audit), 4):
            group = audit[i:i+4]
            self.assertEqual([r["arm"] for r in group], ["base", "score", "act", "together"])
            for r in group:
                for key in ("seed", "budget", "streams", "roles"):
                    self.assertEqual(r[key], group[0][key])
        for row in trial["grid"]:
            if row["budget"] == 1:
                self.assertEqual(row["blocked_share"], 1)
                self.assertIsNone(row["wrong"])
                self.assertEqual(row["pairs"], 0)
            elif row["budget"] == "shared":
                self.assertEqual(row["pairs"], 1)
                self.assertIsNone(row["paired_se"])
            else:
                def net(arm):
                    return [r["metrics"]["net"] for r in audit if r["arm"] == arm and r["budget"] == 75]
                delta = [a-b for a,b in zip(net(row["arm"]), net("base"), strict=True)]
                self.assertAlmostEqual(row["net_minus_base"], statistics.mean(delta))
                self.assertAlmostEqual(row["paired_se"], statistics.stdev(delta)/3**.5)
        replay = self.cli("replay", self.cfg, "--out", self.root/"one")
        self.assertEqual(replay["grid"], [r for r in trial["grid"] if r["arm"] == "base"])
        (folder/"grid.json").write_text("[]")
        self.assertIn("checksum", self.cli("history", folder, code=2)["message"])

    def test_common_draws_only(self):
        def row(n):
            return dict(metrics=dict(net=n, raw_saved=n, calls=10-n, wrong=0, trusted=n))
        skip = dict(blocked="infeasible")
        trials = dict(base={0: row(7), 1: skip, 2: row(4)}, score={0: skip, 1: row(9), 2: row(2)})
        _, result = _summarize(25, trials)
        self.assertEqual(result["pairs"], 1)
        self.assertEqual(result["net_minus_base"], -2)
        self.assertIsNone(result["paired_se"])

    def test_parts_and_validation(self):
        self.assertIn("parts", self.cli("parts", "list"))
        self.assertEqual(self.cli("parts", "check", "score=flat-score")["decisions"], 5)
        self.cli("parts", "check", "act=flat-score", code=2)
        self.cli("compare", self.cfg, "--out", self.root/"bad",
                 "--swap", "act=warn-act", "--swap", "act=v012", code=2)

    def test_job_events(self):
        p = self.root/"input.csv"
        p.write_text("case_id,group,split,pred\n" + "".join(
            f"{i},A,{role},1\n" for i,role in enumerate(["build"]*5+["certify","test"])))
        folder = self.root/"live"
        jobs.start(folder, p, limit=.01)
        a = self.root/"reply.csv"
        a.write_text("case_id,answer\n1,1.0\n")
        state = jobs.answer(folder, a)
        self.assertEqual(history(folder)["events"][-1]["head"], state["head"])
