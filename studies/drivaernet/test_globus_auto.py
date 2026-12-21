"""Offline tests for managed Globus transfers. No account or network required."""
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
import zipfile

import trimesh

import globus_auto as ga
import sample as s


class Automation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="test space ")
        self.addCleanup(temp.cleanup)
        self.cache = Path(temp.name)
        self.identity, self.local, self.remote = [str(uuid4()) for _ in range(3)]
        self.tasks = {}
        self.submissions = []
        self.monitored = []
        self.sources = []
        self.current = None
        self.interrupt = None
        self.fail = False
        self.dry_runs = 0
        self.payloads = {}
        self.archives = []
        self.roles = {}
        mesh = trimesh.creation.icosphere(subdivisions=5).export(file_type="stl")
        for i, info in enumerate(s.SOURCES["archives"]):
            car = f"F_D_WM_WW_{i:04d}"
            self.roles[car] = "audit"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(car + ".stl", mesh)
            self.payloads[info["id"]] = buf.getvalue()
            self.archives.append(dict(info, size=len(buf.getvalue())))
        for context in [patch.object(ga, "cli", side_effect=self.command),
                        patch.object(ga.time, "sleep"), patch.dict(s.SOURCES, archives=self.archives)]:
            context.start()
            self.addCleanup(context.stop)

    def source(self, item):
        self.sources.append(item["id"])
        return f"{self.remote}/data/{item['id']}"

    def new(self):
        return ga.AutoTransfers(self.cache, self.api, self.source, s.write_json)

    def api(self, url, body):
        data = json.loads(body)
        if url == ga.API + "requestGlobusDownload":
            self.assertIsNone(self.current)
            self.assertEqual(data["principal"], self.identity)
            key = str(data["fileIds"][0])
            return {key: f"{self.remote}/data/{key}"}
        self.assertEqual(url, ga.API + "monitorGlobusDownload")
        self.assertEqual(data["taskIdentifier"], self.current)
        if self.interrupt == "monitor":
            self.interrupt = None
            raise KeyboardInterrupt
        self.monitored.append(self.current)

    def command(self, *args, raw=False):
        if args[0] == "whoami":
            return {"sub": self.identity}
        if args == ("endpoint", "local-id"):
            return self.local
        if args[0] == "stat":
            return {"size": Path(args[1].split(":", 1)[1]).stat().st_size}
        if args == ("task", "generate-submission-id"):
            return str(uuid4())
        if args[0] == "transfer":
            self.assertIn("--verify-checksum", args)
            if "--dry-run" in args:
                self.dry_runs += 1
                return {}
            sid = args[args.index("--submission-id") + 1]
            self.submissions.append(sid)
            if sid not in self.tasks:
                self.assertIsNone(self.current)
                self.current = str(uuid4())
                self.assertTrue(args[2].startswith(self.local + ":"))
                dst = Path(args[2].split(":", 1)[1])
                self.assertFalse(dst.exists())
                self.tasks[sid] = (self.current, dst, int(args[1].split("/")[-1]))
            if self.interrupt == "response":
                self.interrupt = None
                raise subprocess.TimeoutExpired("transfer", 180)
            return {"task_id": self.tasks[sid][0]}
        self.assertEqual(args, ("task", "show", self.current))
        self.assertIn(self.current, self.monitored)
        if self.interrupt == "poll":
            self.interrupt = None
            raise KeyboardInterrupt
        task, dst, fid = next(t for t in self.tasks.values() if t[0] == self.current)
        if not dst.exists():
            dst.write_bytes(b"partial")
            return {"status": "ACTIVE", "bytes_transferred": 7}
        self.current = None
        if self.fail:
            return {"status": "FAILED"}
        dst.write_bytes(self.payloads[fid])
        return {"status": "SUCCEEDED", "files_transferred": 1}

    def test_all_15_and_resume(self):
        with patch("builtins.print"):
            rows, sources = s.process(self.cache, self.roles, False, auto=self.new())
            self.assertEqual(len(rows), 15)
            self.assertEqual(len(sources), 15)
            self.assertEqual(len(self.monitored), 15)
            self.assertEqual(len(self.tasks), 15)
            self.assertFalse(list(self.cache.rglob("*.zip")))
            s.process(self.cache, self.roles, False, auto=self.new())
            self.assertEqual(len(self.submissions), 15)

    def test_preflight(self):
        self.new().check(self.archives[0])
        self.assertEqual(self.dry_runs, 1)
        self.assertFalse(self.tasks)

    def test_lost_submit_response(self):
        self.interrupt = "response"
        self.new().fetch(self.archives[0])
        self.assertEqual(len(self.submissions), 2)
        self.assertEqual(len(self.tasks), 1)

    def test_resume_at_monitor_and_poll(self):
        info = self.archives[0]
        for interrupt in ("monitor", "poll"):
            self.interrupt = interrupt
            with self.assertRaises(KeyboardInterrupt):
                self.new().fetch(info)
        path = self.new().fetch(info)
        self.assertEqual(path.read_bytes(), self.payloads[info["id"]])
        self.assertEqual(len(self.submissions), 1)
        self.assertEqual(len(self.monitored), 1)

    def test_failure_stops_and_preserves_partial(self):
        self.fail = True
        with self.assertRaises(SystemExit):
            s.process(self.cache, self.roles, False, auto=self.new())
        self.assertEqual(len(self.submissions), 1)
        self.assertFalse((self.cache / "progress.json").exists())
        self.assertEqual(next(self.cache.rglob("*.zip")).read_bytes(), b"partial")

    def test_manual_archive_untouched(self):
        info = self.archives[0]
        path = self.cache / info["name"]
        path.write_bytes(self.payloads[info["id"]])
        with patch.dict(s.SOURCES, archives=[info]):
            s.process(self.cache, {"F_D_WM_WW_0000": "audit"}, False, auto=self.new())
        self.assertFalse(self.tasks)
        self.assertTrue(path.exists())


class CollectionDiscovery(unittest.TestCase):
    def setUp(self):
        self.local = str(uuid4())
        self.missing = subprocess.CalledProcessError(
            1, ["globus", "endpoint", "local-id"],
            output="No Globus Connect Personal installation found.\n")

    def test_missing_local_id_finds_personal_collection(self):
        records = {"DATA": [{"id": self.local}]}
        with patch.object(ga, "cli", side_effect=[self.missing, records]) as cli, \
                patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertEqual(ga.local_collection(), self.local)
            self.assertIn("No Globus Connect Personal", error.getvalue())
            cli.assert_called_with("endpoint", "search", "--filter-scope", "my-gcp-endpoints")

    def test_no_personal_collection(self):
        with patch.object(ga, "cli", side_effect=[self.missing, {"DATA": []}]), \
                self.assertRaisesRegex(SystemExit, "finish collection setup"):
            ga.local_collection()

    def test_multiple_collections_stop(self):
        records = {"DATA": [{"id": self.local}, {"id": str(uuid4())}]}
        with patch.object(ga, "cli", side_effect=[self.missing, records]), \
                self.assertRaisesRegex(SystemExit, "--collection-id"):
            ga.local_collection()

    def test_explicit_id_still_requires_local_path(self):
        with tempfile.TemporaryDirectory() as d, patch.object(
                ga, "cli", side_effect=[{"sub": str(uuid4())}, {"code": "NotFound"}]) as cli:
            with self.assertRaisesRegex(SystemExit, "cannot see the test file"):
                ga.AutoTransfers(Path(d), None, None, None, collection_id=self.local)
            self.assertEqual(cli.call_args.args[0], "stat")
            self.assertTrue(cli.call_args.args[1].startswith(self.local + ":"))
            self.assertFalse(list(Path(d).rglob("verify-*")))

    def test_override_uuid_required(self):
        with self.assertRaisesRegex(SystemExit, "UUID"):
            ga.local_collection("MacBook")
