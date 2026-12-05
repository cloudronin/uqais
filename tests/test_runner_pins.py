import tomllib
import unittest
from pathlib import Path

from uqais import contract


class RunnerPins(unittest.TestCase):
    def test_runners_extra_matches_the_registered_releases(self):
        pyproject = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
        extra = set(pyproject["project"]["optional-dependencies"]["runners"])
        registered = {entry["install"] for entry in contract.REGISTRY.values()}
        self.assertEqual(extra, registered)

    def test_install_hints_name_pypi_releases_not_git_commits(self):
        for family, entry in contract.REGISTRY.items():
            self.assertNotIn("git+", entry["install"], family)
            self.assertIn("==", entry["install"], family)


if __name__ == "__main__":
    unittest.main()
