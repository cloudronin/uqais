"""DrivAerML v0.5 setup: the case builder's offline mode and steps 4 to 7 on the reference REMIT.

Synthetic shape values only (the real tables need huggingface.co); real errors, strata and parts."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
D = REPO / "studies" / "drivaerml" / "remit-v05"
pytest.importorskip("uofa_cli.remit")
pytest.importorskip("sklearn")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_synthetic_build_and_steps(tmp_path):
    repo_owner = (D / "round" / "owner.json").read_bytes()
    subprocess.run([sys.executable, "-I", str(D / "build_cases.py"), "--synthetic", "--root", str(tmp_path)],
                   check=True, capture_output=True)
    rows = (tmp_path / "cases" / "drivaerml.csv").read_text().splitlines()
    assert len(rows) == 146 and rows[1].endswith(",1")          # header + 145 cars, all marked synthetic
    owner = json.loads((tmp_path / "round" / "owner.json").read_text())
    assert "<<OWNER" not in owner["training_ranges"]
    assert (D / "round" / "owner.json").read_bytes() == repo_owner   # the repo's pre-registered file is untouched
    s = _load("d_steps", D / "steps4to7.py")
    res = s.run_form(json.loads((tmp_path / "reference.remit.json").read_text()), "reference",
                     s.load_cases(tmp_path / "cases" / "drivaerml.csv"), resplits=5)
    assert res["check"] == "pass" and res["steps"] == "held"
    # at 10 drag counts both send every car to the full CFD (does not depend on the synthetic values)
    assert res["split_v1"]["derived"]["to_full_cfd_145"] == 1.0
    assert res["split_v1"]["one_entry"]["to_full_cfd_145"] == 1.0


def test_synthetic_refuses_repo_root():
    out = subprocess.run([sys.executable, "-I", str(D / "build_cases.py"), "--synthetic", "--root", str(D / "x")],
                         capture_output=True, text=True)
    assert out.returncode != 0 and "outside the repo" in out.stderr
