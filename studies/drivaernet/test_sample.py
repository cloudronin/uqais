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

    def test_globus_redirect(self):
        import subprocess
        info = {"id": 123}
        book = s.Guestbook()
        book.body = '{"guestbookResponse":{}}'
        landing = "https://dataverse.harvard.edu/globus/download?callback=test"
        grant = {"signedUrl": s.HOST + "123?test=1"}
        with patch.object(s, "harvard", return_value=grant) as api, \
                patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, "303\n" + landing)) as get:
            self.assertEqual(s.globus_page(info, book), landing)
            api.assert_called_once_with(s.HOST + "123?format=GlobusTransfer", book.body)
            self.assertNotIn("-L", get.call_args.args[0])
            self.assertNotIn("X-Dataverse-key", get.call_args.kwargs["input"])
            get.return_value.stdout = "303\nhttps://example.org/globus/download?callback=test"
            with self.assertRaises(ValueError):
                s.globus_page(info, book)

    def test_globus_source_retry(self):
        import base64
        import subprocess
        info = dict(name="one.zip", size=1234, id=42, storage="globusNT")
        dataset = {"latestVersion": {"files": [{"dataFile": dict(
            id=42, filename="one.zip", filesize=1234, storageIdentifier="globusNT://item")}]}}
        callback = "https://dataverse.harvard.edu/api/v1/datasets/10593617/globusDownloadParameters?downloadId=demo"
        landing = "https://dataverse.harvard.edu/globus/download?callback=" + base64.b64encode(
            callback.encode()).decode()
        params = dict(datasetId=10593617, endpoint="endpoint", files={"42": "endpoint/item"})
        responses = [{"message": "List of files to transfer not found."},
                     {"data": {"queryParameters": params}}]
        with patch.dict(s.SOURCES, archives=[info]), patch.object(s, "harvard", return_value=dataset), \
                patch.object(s, "globus_page", return_value=landing) as grant, \
                patch.object(s.time, "sleep"), patch.object(subprocess, "run", side_effect=[
                    subprocess.CompletedProcess([], 0, json.dumps(r)) for r in responses]) as get:
            s.check_globus(info, s.Guestbook())
            grant.assert_called_once()
            self.assertEqual(get.call_count, 2)

    def test_globus_handoff_and_offline_resume(self):
        car = "F_D_WM_WW_0002"
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d)
            path = cache / "one.zip"
            payload = trimesh.creation.icosphere(subdivisions=5).export(file_type="stl")
            with zipfile.ZipFile(cache / "incoming", "w") as z:
                z.writestr(car + ".stl", payload)
            info = dict(name=path.name, size=(cache / "incoming").stat().st_size, id=1, storage="globusNT")
            with patch.dict(s.SOURCES, archives=[info]), patch.object(s, "probe", side_effect=AssertionError), \
                    patch.object(s, "globus_page", return_value="https://dataverse.harvard.edu/globus/download?callback=test") as grant, \
                    patch("webbrowser.open", return_value=True) as browser, \
                    patch("builtins.input", side_effect=lambda _: ((cache / "incoming").rename(path), "")[1]):
                with self.assertRaises(SystemExit):
                    s.process(cache, {car: "audit"}, False)
                grant.assert_not_called()
                rows, sources = s.process(cache, {car: "audit"}, False, open_globus=True)
                self.assertEqual(sources[0]["sha256"], s.sha(path))
                self.assertTrue(path.is_file())
                path.rename(cache / "completed")
                self.assertEqual(s.process(cache, {car: "audit"}, False)[0], rows)
                browser.assert_called_once()
                grant.assert_called_once()
