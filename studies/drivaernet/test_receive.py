import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import numpy as np

import globus_auto as ga
import receive as r
import sample as s


class ReturnSamples(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.roles = {"F_D_WM_WW_0002": "validation"}
        self.source, self.local = str(uuid4()), str(uuid4())

    def test_round_trip_and_corruption(self):
        rows = {}
        for car in self.roles:
            path = self.root / (car + ".npy")
            np.save(path, np.ones((5000, 3), dtype="<f4"), allow_pickle=False)
            rows[car] = dict(id=car, sha256=s.sha(path))
        stage, files = s.package(self.root, self.roles, rows, s.SOURCES["archives"])
        folder = stage / s.DATA
        self.assertEqual(r.verify_package(folder, self.roles), files)
        rows[car]["sha256"] = "wrong"
        s.package(self.root, self.roles, rows, s.SOURCES["archives"])
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            r.verify_package(folder, self.roles)
        (folder / files[0]).write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "Damaged"):
            r.verify_package(folder, self.roles)

    def test_discovery(self):
        records = {"DATA": [{"id": self.source, "display_name": "uqais-nyc"},
                            {"id": self.local, "display_name": "my Mac"}]}
        with patch.object(ga, "cli", return_value=records):
            self.assertEqual(r.find_source(None), self.source)
            records["DATA"][1]["display_name"] = "uqais-nyc"
            with self.assertRaises(SystemExit):
                r.find_source(None)
            self.assertEqual(r.find_source(self.source), self.source)

    def test_wait_and_resume(self):
        tid = str(uuid4())
        calls = []
        def command(*args, **kwargs):
            calls.append(args[0])
            if args[0] == "stat":
                if len(calls) == 1:
                    return {"code": "NotFound"}
                return {"size": (s.HERE / "NOTICE.md").stat().st_size}
            if args[:2] == ("task", "generate-submission-id"):
                return str(uuid4())
            if args[0] == "transfer":
                self.assertIn("--verify-checksum", args)
                self.assertEqual(args[1], self.source + ":" + r.REMOTE)
                batch = Path(args[args.index("--batch")+1]).read_text().splitlines()
                self.assertEqual(batch, [f"{n} {n}" for n in
                                         ["points-0000.npy", "manifest.json", "NOTICE.md"]])
                return {"task_id": tid}
            self.assertEqual(args, ("task", "show", tid))
            if calls.count("task") == 2:
                raise KeyboardInterrupt
            return {"status": "SUCCEEDED"}
        with patch.object(ga, "cli", side_effect=command), patch.object(r.time, "sleep"):
            with self.assertRaises(KeyboardInterrupt):
                r.receive(self.source, self.local, self.root, self.roles)
            self.assertEqual(json.loads((self.root/"return-task.json").read_text())["task"], tid)
            r.receive(self.source, self.local, self.root, self.roles)
        self.assertEqual(calls.count("transfer"), 1)
