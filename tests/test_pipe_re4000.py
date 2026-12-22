"""The pipe truth's rules (studies/rq1-throwaway/build.py PIPE_RULES) and the Re 4,000 rerun (pipe-re4000/)."""
import csv
import gzip
import importlib.util
import math
from pathlib import Path

import pytest

pytest.importorskip("sklearn")
pytest.importorskip("uofa_cli.remit")

RQ1 = Path(__file__).resolve().parents[1] / "studies" / "rq1-throwaway"
P = RQ1 / "pipe-re4000"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


B = _load("rq1_build_pipe", RQ1 / "build.py")
R = _load("pipe_re4000_rerun", P / "rerun.py")
WALLS = ("uniform_heat_flux", "uniform_wall_temperature")


def test_each_rule_joins_up_and_the_default_is_the_record():
    assert B.PIPE_RULE == "to-1e4" and B.PIPE_RULES["to-1e4"] == (1e4, 0.0)
    assert B.PIPE_RULES["gnielinski-2013"] == (4e3, 1000.0)
    for rule, (end, _) in B.PIPE_RULES.items():
        for wall in WALLS:
            for pr in (0.7, 7.0, 100.0):
                for re in (2300.0, end):
                    lo, hi = (B.nu_pipe(re * f, pr, wall, rule)[0] for f in (1 - 1e-9, 1 + 1e-9))
                    assert math.isclose(lo, hi, rel_tol=1e-6)
        assert B.nu_pipe(end - 1, 1.0, WALLS[0], rule)[1] == "transitional"
        assert B.nu_pipe(end, 1.0, WALLS[0], rule)[1] == "turbulent"


def test_the_2013_formula_by_hand():
    """Re 1e4, Pr 1: the Prandtl term drops out, so Nu = (xi / 8) (Re - 1000)."""
    xi = (1.8 * 4 - 1.5) ** -2
    assert math.isclose(B.nu_pipe(1e4, 1.0, WALLS[0], "gnielinski-2013")[0], xi / 8 * 9000)
    assert math.isclose(B.nu_pipe(1e4, 1.0, WALLS[0])[0], xi / 8 * 10000)


@pytest.mark.parametrize("rule", ["gnielinski-2013", "endpoint-only"])
def test_only_truth_and_prediction_differ_from_the_committed_cases(rule):
    old = list(csv.DictReader((RQ1 / "steps4to7" / "cases" / "pipe.csv").open()))
    new = list(csv.DictReader((P / "cases" / f"{rule}.csv").open()))
    assert len(old) == len(new) == 4450
    for a, b in zip(old, new):
        assert all(a[k] == b[k] for k in a if k not in ("truth", "pred"))
        nu = B.nu_pipe(float(b["Re"]), float(b["Pr"]), b["wall"], rule)[0]
        assert math.isclose(nu, float(b["truth"]), rel_tol=1e-6)


def test_the_hand_fix_moves_one_edge_and_nothing_else():
    for (run, a), (run2, b) in zip(R.forms("as-written"), R.forms("edge-4000")):
        assert run == run2
        ea, eb = a["edges"].pop("regimeEdges"), b["edges"].pop("regimeEdges")
        assert a == b and len(ea) == len(eb)
        assert [(x["value"], y["value"]) for x, y in zip(ea, eb) if x != y] == [(10000, 4000)]


def test_the_guarantee_held_in_every_recorded_cut():
    files = sorted((P / "cuts").glob("*.csv.gz"))
    assert len(files) == 5
    for f in files:
        with gzip.open(f, "rt") as g:
            rows = list(csv.DictReader(g))
        assert len(rows) == 5 * (5 * 501 + 1)
        assert all(float(r["judged_fill_in"]) <= float(r["judged_table_975"]) + 1e-9 for r in rows)
