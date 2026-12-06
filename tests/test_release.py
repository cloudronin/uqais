"""One version number, written in three places, must agree. The release workflow refuses a tag that differs."""
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def test_the_version_agrees_everywhere(self):
        version = tomllib.loads((ROOT/"pyproject.toml").read_text())["project"]["version"]
        cff = re.search(r"^version:\s*(\S+)", (ROOT/"CITATION.cff").read_text(), re.M).group(1)
        self.assertEqual(cff, version)
        self.assertIn(f"## {version} ", (ROOT/"CHANGELOG.md").read_text())

    def test_the_license_agrees_everywhere(self):
        project = tomllib.loads((ROOT/"pyproject.toml").read_text())["project"]
        self.assertEqual((project["license"], project["license-files"]), ("MIT", ["LICENSE"]))
        self.assertTrue((ROOT/"LICENSE").read_text().startswith("MIT License"))
        self.assertRegex((ROOT/"CITATION.cff").read_text(), r"(?m)^license: MIT$")

    def test_the_publish_workflow_checks_the_tag_and_uses_trusted_publishing(self):
        workflow = (ROOT/".github"/"workflows"/"publish.yml").read_text()
        for needed in ("tags: [\"v*\"]", "twine check --strict", "does not match pyproject.toml version",
                       "id-token: write", "name: pypi", "pypa/gh-action-pypi-publish", "gh release create"):
            self.assertIn(needed, workflow)


if __name__ == "__main__":
    unittest.main()
