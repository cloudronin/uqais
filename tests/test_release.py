"""One version number, written in four places, must agree. The release workflow refuses a tag that differs."""
import json
import re
import tomllib
import unittest
from pathlib import Path

from uqais import __version__, contract, population, validation
from uqais.agents import cleanup, live

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def test_the_version_agrees_everywhere(self):
        version = tomllib.loads((ROOT/"pyproject.toml").read_text())["project"]["version"]
        cff = re.search(r"^version:\s*(\S+)", (ROOT/"CITATION.cff").read_text(), re.M).group(1)
        self.assertEqual(cff, version)
        self.assertEqual(__version__, version)
        self.assertIn(f"## {version} ", (ROOT/"CHANGELOG.md").read_text())

    def test_no_other_source_file_types_the_version_by_hand(self):
        for path in (ROOT/"src"/"uqais").rglob("*.py"):
            self.assertNotRegex(path.read_text(), r'"uqais_version": *"', path.name)

    def test_every_released_version_stays_verifiable(self):
        released = re.findall(r"(?m)^## (\d+\.\d+\.\d+) ", (ROOT/"CHANGELOG.md").read_text())
        self.assertEqual(set(released), set(contract.PLAN_VERSIONS))

    def test_new_plans_carry_this_version_and_committed_ones_are_only_verified(self):
        checks = {"cleanup/bundle": (cleanup, cleanup.make_receipts), "surrogate/fully-developed": (population, population.run),
                  "surrogate/entrance-included": (population, population.run), "model-error/entrance": (validation, validation.run),
                  "model-error/fully-developed": (validation, validation.run)}
        for name, (module, run) in checks.items():
            plan = json.loads((ROOT/"examples"/name/"plan.json").read_text())
            self.assertEqual(plan["uqais_version"], "0.1.0", name)
            module.validate(plan)
            for refused in (lambda: run(plan), lambda: module.certify(plan, "", None, None)):
                with self.assertRaisesRegex(ValueError, "written by uqais 0.1.0"):
                    refused()
            module.validate({**plan, "uqais_version": __version__})
            with self.assertRaises(ValueError):
                module.validate({**plan, "uqais_version": "0.0.9"})
            with self.assertRaises(ValueError):
                module.validate({**plan, "method": "other@1"})
        cou = json.loads((ROOT/"examples"/"surrogate"/"cou-fully-developed.json").read_text())
        self.assertEqual(cleanup.plan(1, 1)["uqais_version"], __version__)
        self.assertEqual(population.plan("physmap-naca-entrance@1", cou, 1)["uqais_version"], __version__)
        old = {**live.plan(1, 2, "m", "p", cou={k: v for k, v in cou.items() if k not in ("tolerance", "envelope")}),
               "uqais_version": "0.1.0"}
        live.validate(old)
        with self.assertRaisesRegex(ValueError, "written by uqais 0.1.0"):
            live.run(old, "true")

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
