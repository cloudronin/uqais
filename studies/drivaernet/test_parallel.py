"""Simulate Globus with the real archive sizes but small local test files."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

import globus_auto as ga
import sample as s


class Scheduling(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)
        self.ids = [str(uuid4()) for _ in range(3)]
        self.archives = sorted(s.SOURCES["archives"],
                               key=lambda i: (not i["name"].startswith("F_D"), i["name"]))
        self.by_id = {i["id"]: i for i in self.archives}
        self.running = {}
        self.submitted = []
        self.used = self.peak = self.peak_tasks = 0
        self.capacity = 100_000_000_000
        self.polls = {}
        for mock in [patch.object(ga, "cli", side_effect=self.command),
                     patch.object(ga.time, "sleep"), patch("builtins.print"),
                     patch.object(ga.shutil, "disk_usage",
                                  side_effect=lambda path: SimpleNamespace(free=self.capacity-self.used))]:
            mock.start()
            self.addCleanup(mock.stop)

    def source(self, fid):
        return self.ids[2] + "/" + str(fid)

    def api(self, url, body):
        data = json.loads(body)
        if "fileIds" in data:
            fid = data["fileIds"][0]
            return {str(fid): self.source(fid)}
        self.assertIn(data["taskIdentifier"], self.running)

    def new(self, parallel=3):
        return ga.AutoTransfers(self.cache, self.api, lambda i: self.source(i["id"]),
                                s.write_json, parallel=parallel)

    def command(self, *args, raw=False):
        if args[0] == "whoami":
            return {"sub": self.ids[0]}
        if args[0] == "stat":
            return {"size": 32}
        if args[:2] == ("endpoint", "local-id"):
            return self.ids[1]
        if args[:2] == ("task", "generate-submission-id"):
            return str(uuid4())
        if args[0] == "transfer":
            info = self.by_id[int(args[1].split("/")[-1])]
            self.assertNotIn(info, self.submitted)
            self.submitted.append(info)
            tid = str(uuid4())
            self.running[tid] = info
            self.polls[tid] = 2 if len(self.submitted) % 2 else 1
            self.peak_tasks = max(self.peak_tasks, len(self.running))
            reserved = self.used + sum(i["size"] for i in self.running.values())
            self.peak = max(self.peak, reserved)
            self.assertLessEqual(reserved + ga.RESERVE, self.capacity)
            return {"task_id": tid}
        self.assertEqual(args[:2], ("task", "show"))
        tid = args[2]
        self.polls[tid] -= 1
        if self.polls[tid] > 0:
            return {"status": "ACTIVE", "bytes_transferred": 5}
        self.used += self.running.pop(tid)["size"]
        return {"status": "SUCCEEDED", "files_transferred": 1}

    def run_plan(self, engine):
        done = []
        for info in engine.schedule(self.archives):
            self.assertTrue(engine.load(info)["complete"])
            done.append(info)
            if len(done) <= 8:
                self.assertEqual(info, self.archives[len(done)-1])
                self.assertTrue(all(i["name"].startswith("F_D") for i in self.submitted))
                if len(done) == 8:
                    self.used = 1_100_000_000  # the samples remain after cleanup
            else:
                self.used -= info["size"]
                self.used += 220_000_000
        self.assertCountEqual(self.submitted, self.archives)
        self.assertCountEqual(done, self.archives)
        self.assertFalse(self.running)

    def test_real_sizes_mac(self):
        self.run_plan(self.new())
        self.assertEqual(self.peak_tasks, 3)
        self.assertLessEqual(self.peak, 85_000_000_000)

    def test_real_sizes_linux(self):
        self.capacity = 157_000_000_000
        self.run_plan(self.new())
        self.assertEqual(self.peak_tasks, 3)

    def test_resume_one_existing_and_reduce_limit(self):
        old = self.new(1)
        old.start(self.archives[0], {})
        old.poll()
        new = self.new(3)
        with patch.object(new, "poll", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                next(new.schedule(self.archives))
        self.assertEqual(len(self.running), 3)
        self.run_plan(self.new(1))

    def test_refuse_when_first_does_not_fit(self):
        self.capacity = self.archives[0]["size"] + ga.RESERVE - 1
        with self.assertRaisesRegex(SystemExit, "Insufficient space"):
            next(self.new().schedule(self.archives))
        self.assertFalse(self.submitted)

    def test_space_for_only_one(self):
        self.capacity = self.archives[0]["size"] + ga.RESERVE
        self.assertEqual(next(self.new().schedule(self.archives)), self.archives[0])
        self.assertEqual(len(self.submitted), 1)
