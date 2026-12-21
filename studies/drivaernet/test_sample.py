import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
import trimesh
import sample as s


class Preparation(unittest.TestCase):
    def test_population(self):
        roles = s.select()
        for kind in ("F_D", "F_S", "E_S", "N_S"):
            for role, n in [("method", 220), ("audit", 150)]:
                self.assertEqual(sum(c.startswith(kind) and r == role
                                     for c, r in roles.items()), n)
        self.assertEqual(list(roles.values()).count("train_box"), 300)
        self.assertEqual(list(roles.values()).count("validation"), 150)

    def test_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d)
            car = "F_D_WM_WW_0002"
            roles = {car: "validation"}
            path = cache / "mesh.zip"
            stl = trimesh.creation.icosphere(subdivisions=5).export(file_type="stl")
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("example/DrivAer_F_D_WM_WW_2.stl", stl)
                z.writestr("other.stl", b"unused")
            info = dict(id=1, name=path.name, size=path.stat().st_size,
                        checksum=dict(type="MD5", value=hashlib.md5(path.read_bytes()).hexdigest()))
            with patch.dict(s.SOURCES, archives=[info]):
                rows, sources = s.process(cache, roles, False)
                stage, files = s.package(cache, roles, rows, sources)
                array = np.load(stage / s.DATA / files[0])
                self.assertEqual(array.shape, (1, 5000, 3))
                self.assertTrue(path.exists())
                self.assertEqual(rows[car]["stl_sha256"], hashlib.sha256(stl).hexdigest())
                self.assertGreater(rows[car]["cloud_size"], 5000)
                np.testing.assert_allclose(rows[car]["span_xyz"], [2, 2, 2])
                with patch.object(s, "points", side_effect=AssertionError):
                    self.assertEqual(s.extract(path, {s.key(car): car}, cache, {}, path.name), rows)
                (cache / (car + ".json")).unlink()
                parts = [cache / "one", cache / "two"]
                parts[0].write_bytes(path.read_bytes()[:10000])
                parts[1].write_bytes(path.read_bytes()[10000:])
                self.assertEqual(s.extract(s.Parts(parts), {s.key(car): car}, cache, {}, path.name)[car]["sha256"],
                                 rows[car]["sha256"])
                with patch.object(s, "download", side_effect=AssertionError):
                    self.assertEqual(s.process(cache, roles, False)[0], rows)
                    (cache / (car + ".npy")).write_bytes(b"bad")
                    with self.assertRaises(ValueError):
                        s.process(cache, roles, False)

    def test_ranges(self):
        import io
        import subprocess
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr("skip.stl", b"0"*100000)
            z.writestr("target.stl", b"selected")
        raw = data.getvalue()

        def request(cmd, **kwargs):
            a, b = map(int, cmd[cmd.index("-r")+1].split("-"))
            Path(cmd[cmd.index("-D")+1]).write_text(
                f"HTTP/2 206\nContent-Range: bytes {a}-{b}/{len(raw)}\n")
            return subprocess.CompletedProcess(cmd, 0, raw[a:b+1])

        with patch.object(subprocess, "run", request):
            stream = s.RangeZip(len(raw), lambda: "https://example.org")
            with zipfile.ZipFile(stream) as z:
                self.assertEqual(z.read("target.stl"), b"selected")
            self.assertLess(stream.received, len(raw))
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, raw)):
            with self.assertRaises(OSError):
                s.RangeZip(len(raw), lambda: "https://example.org").read(10)

    def test_token_scope(self):
        import subprocess
        with patch.dict(s.os.environ, {"DATAVERSE_TOKEN": "fake-test-key"}), patch.object(
                subprocess, "run", return_value=subprocess.CompletedProcess([], 0, '{"data":{}}')) as run:
            s.harvard(s.HOST + "1", "{}")
            args, kwargs = run.call_args
            self.assertNotIn("fake-test-key", str(args))
            self.assertNotIn("-L", args[0])
            self.assertIn("X-Dataverse-key: fake-test-key", kwargs["input"])
            with self.assertRaises(ValueError):
                s.harvard("https://example.org/api/access/datafile/1")

    def test_account_supplies_identity(self):
        profile = dict(displayName="Example", email="test@example.org",
                       affiliation="University", position="Researcher")
        with patch("builtins.input", side_effect=["Drag research"]) as prompt, \
                patch("getpass.getpass", side_effect=AssertionError):
            book = s.Guestbook(profile)
            expected = {"guestbookResponse": {"answers": [{"id": 559, "value": "Drag research"}]}}
            self.assertEqual(json.loads(book.response()), expected)
            self.assertEqual(json.loads(book.response()), expected)
            prompt.assert_called_once()

    def test_missing_affiliation(self):
        profile = dict(displayName="Example", email="test@example.org", position="Researcher")
        with patch("builtins.input", side_effect=["Institute", "Study"]):
            data = json.loads(s.Guestbook(profile).response())["guestbookResponse"]
            self.assertEqual(data["institution"], "Institute")
            self.assertEqual(set(data), {"institution", "answers"})
