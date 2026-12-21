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
        self.assertEqual(list(roles.values()).count("train_box"), 2776)
        self.assertEqual(list(roles.values()).count("validation"), 595)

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
                parts = [cache / "one", cache / "two"]
                parts[0].write_bytes(path.read_bytes()[:10000])
                parts[1].write_bytes(path.read_bytes()[10000:])
                self.assertEqual(s.extract(s.Parts(parts), {s.key(car): car}, cache, {})[car]["sha256"],
                                 rows[car]["sha256"])
                with patch.object(s, "download", side_effect=AssertionError):
                    self.assertEqual(s.process(cache, roles, False)[0], rows)
                    (cache / (car + ".npy")).write_bytes(b"bad")
                    with self.assertRaises(ValueError):
                        s.process(cache, roles, False)
