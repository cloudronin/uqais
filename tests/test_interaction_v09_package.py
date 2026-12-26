"""The packaged v0.9 planning code is the study's frozen code, byte for byte.

studies/interaction-v09 stays the record: its summary.json and studies/composition-v010/replay.py
pin policy.py and design.json at their study paths. The package carries the same bytes so a release
can ship them. This fails if either side changes alone.
"""
import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies" / "interaction-v09"
PACKAGE = ROOT / "src" / "uqais" / "interaction_v09"
PINS = json.loads((ROOT / "studies" / "watch-v011" / "design.json").read_text())["pins"]
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class PackagedPlanning(unittest.TestCase):
    def test_package_files_are_the_study_files(self):
        for name in ("policy.py", "design.json"):
            self.assertEqual((PACKAGE / name).read_bytes(), (STUDY / name).read_bytes(), name)
            self.assertEqual(sha(PACKAGE / name), PINS["../interaction-v09/" + name], name)

    def test_the_build_ships_the_design(self):
        import tomllib
        data = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["setuptools"]["package-data"]
        self.assertIn("design.json", data["uqais.interaction_v09"])

    @unittest.skipUnless(HAVE, "numpy / scipy not installed")
    def test_the_watch_uses_the_packaged_step_6(self):
        from uqais import interaction_v09, watch_v011
        from uqais.interaction_v09 import policy
        self.assertIs(watch_v011.policy, policy)
        self.assertEqual(Path(policy.__file__).resolve(), (Path(interaction_v09.__file__).parent / "policy.py").resolve())
        self.assertEqual(interaction_v09.design(), json.loads((STUDY / "design.json").read_text()))
        self.assertEqual(sha(policy.__file__), PINS["../interaction-v09/policy.py"])


if __name__ == "__main__":
    unittest.main()
