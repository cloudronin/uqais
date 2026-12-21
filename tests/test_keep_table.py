"""Selection rules v0.6: keep the one-entry table as a candidate (studies/rq1-throwaway/steps4to7/run.py
select_router: fill-in, the default; table-first; keep-cheaper).

The analytic property: on the judged cases (the bound cases), the kept router never sends more cases to the full
calculation than the table candidate, and every bound of both candidates uses its share of the split miss chance
(alpha / 2 for the table, alpha / (2 k) for each of the router's k routes), so all bounds hold together with at
least 1 - alpha whichever candidate is kept. These tests check both on random synthetic data and on the sphere's
committed cases, and that the v0.5 setting still gives the committed v0.5 output."""
import importlib.util
import json
import math
import random
from pathlib import Path

import pytest

from uqais import route_bound as rb

REPO = Path(__file__).resolve().parents[1]
H = REPO / "studies" / "rq1-throwaway" / "steps4to7"
pytest.importorskip("sklearn")
pytest.importorskip("uofa_cli.expr")


def _load():
    spec = importlib.util.spec_from_file_location("steps4to7_run_kt", H / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RUN = _load()


# ---------------------------------------------------------------- the split count

def test_split_counts():
    """Each route's count from alpha and the number of routes, not hard-coded: 36, 42, 46, 49 for 1 to 4 routes."""
    assert rb.split_confidence(0.95, 1, 1) == 0.95
    assert rb.cases_needed(0.9, rb.split_confidence(0.95, 1, 1)) == 29          # v0.5
    assert [rb.cases_needed(0.9, rb.split_confidence(0.95, 2, k)) for k in (1, 2, 3, 4)] == [36, 42, 46, 49]
    for k in range(1, 9):
        n = rb.cases_needed(0.9, rb.split_confidence(0.95, 2, k))
        a = 0.05 / (2 * k)
        assert 0.9 ** n <= a < 0.9 ** (n - 1)          # n is the smallest with 0.9^n at most alpha / (2k)
    assert 0.9 ** 36 <= 0.025 < 0.9 ** 35


def test_split_confidence_refuses_bad_input():
    for bad in ((0.95, 0, 1), (0.95, 1, 0), (1.0, 2, 1), (0.0, 2, 1)):
        with pytest.raises(ValueError):
            rb.split_confidence(*bad)


# ---------------------------------------------------------------- the never-worse property on synthetic data

def _contract(tol, edges):
    return {"contract": "synthetic", "example": "synthetic", "tolerance": tol, "error": "abs",
            "surrogate_inputs": ["x"],
            "variables": [{"name": "x", "column": "x", "varied_in_training": True, "known_at_use": True},
                          {"name": "y", "column": "y", "varied_in_training": True, "known_at_use": True}],
            "regimes": {"x": edges, "y": [0.5]}, "validity": {"x": [0.0, 1.0], "y": [0.0, 1.0]}}


def _rows(rng, n, scale):
    out = []
    for _ in range(n):
        x, y = rng.uniform(-0.2, 1.2), rng.random()
        # error grows with x and jumps outside the box, so routes differ in cost
        e = abs(rng.gauss(0, scale * (0.3 + x * x))) + (0.5 if not 0 <= x <= 1 else 0)
        out.append({"x": x, "y": y, "pred": e, "truth": 0.0})
    return out


def _prepare(contract, rows):
    coords, _ = RUN.readable(contract)
    for r in rows:
        r["err"] = RUN.error(r, contract["error"])
        r["cell"] = RUN.cell_of(r, coords, contract)
    return coords


V06 = ("fill-in", "table-first", "keep-cheaper")


@pytest.mark.parametrize("selection", V06)
@pytest.mark.parametrize("seed", range(40))
def test_never_worse_on_judged_cases_and_split_alpha(seed, selection):
    rng = random.Random(seed)
    contract = _contract(tol=rng.choice([0.05, 0.1, 0.2, 0.4]),
                         edges=sorted(rng.sample([0.2, 0.35, 0.5, 0.65, 0.8], rng.randint(1, 4))))
    parts = {p: _rows(rng, n, rng.choice([0.05, 0.1, 0.2]))
             for p, n in (("build", rng.randint(30, 300)), ("bound", rng.randint(20, 300)),
                          ("kept_back", rng.randint(10, 150)))}
    coords = _prepare(contract, [r for v in parts.values() for r in v])
    route_of, results, accepted, names, log, sel = RUN.select_router(
        parts["build"], parts["bound"], parts["kept_back"], contract, "synthetic", coords, selection)

    # never worse on the judged cases, by construction
    kept = RUN.cost(route_of, accepted, parts["bound"])
    assert kept == sel["judged_cost"]["kept"]
    assert kept <= sel["judged_cost"]["table"]
    t_of = lambda rows: [None if x is None else RUN.TABLE  # noqa: E731
                         for x in RUN.one_entry_router(contract, "synthetic")(rows)]
    assert sel["judged_cost"]["table"] == RUN.cost(t_of, set(sel["table"]["accepted"]), parts["bound"])
    if selection == "keep-cheaper" and sel["judged_cost"]["derived"] >= sel["judged_cost"]["table"]:
        assert sel["chosen"] == "table"                       # a tie keeps the table
    if selection == "table-first" and sel["table"]["accepted"]:
        assert sel["chosen"] == "table"
    if selection == "fill-in":                                # outside the table's range only derived pieces serve
        outside = [r for r, x in zip(parts["bound"], t_of(parts["bound"])) if x is None]
        assert all(x is None or x.endswith("-out") for x in route_of(outside))
        assert set(accepted) <= set(sel["derived"]["accepted"]) | set(sel["table"]["accepted"])

    # both candidates use their share of the split alpha
    k = sel["derived"]["routes_split_over"]
    assert sel["table"]["per_route_confidence"] == pytest.approx(0.975)
    assert sel["table"]["cases_needed"] == 36
    assert sel["derived"]["per_route_confidence"] == pytest.approx(1 - 0.05 / (2 * k))
    assert sel["derived"]["cases_needed"] == rb.cases_needed(0.9, 1 - 0.05 / (2 * k))
    assert sum(r["n_bound"] > 0 for r in sel["derived"]["routes"].values()) <= k   # the union covers every bound made
    for cand in ("derived", "table"):
        c = sel[cand]["per_route_confidence"]
        for r in sel[cand]["routes"].values():
            assert r["confidence"] == pytest.approx(c)
            if r["status"] == "unbounded":
                assert r["n_bound"] < sel[cand]["cases_needed"]
            else:
                assert r["n_bound"] >= sel[cand]["cases_needed"]
    # the miss chances add up to at most alpha
    total_miss = (1 - sel["table"]["per_route_confidence"]) + k * (1 - sel["derived"]["per_route_confidence"])
    assert total_miss <= 0.05 + 1e-12


# ---------------------------------------------------------------- the sphere, on its committed cases

@pytest.mark.parametrize("selection", V06)
def test_never_worse_on_sphere_draws(selection):
    contract = json.loads((H / "contracts" / "sphere-fluid-known.json").read_text())
    rows = RUN.load_cases("sphere")
    coords = _prepare(contract, rows)
    pool = [r for r in rows if r["pool"] == "method"]
    for seed in range(2, 32):
        parts = RUN.subsample(pool, seed)
        route_of, results, accepted, names, log, sel = RUN.select_router(
            parts["build"], parts["bound"], parts["kept_back"], contract, "sphere", coords, selection)
        assert RUN.cost(route_of, accepted, parts["bound"]) <= sel["judged_cost"]["table"]


# ---------------------------------------------------------------- v0.5 stays reproducible

def test_v05_setting_reproduces_committed_result(tmp_path):
    RUN.run_contract(H / "contracts" / "airfoil.json", tmp_path, selection="derived-only")
    assert json.loads((tmp_path / "airfoil.json").read_text()) == json.loads((H / "results" / "airfoil.json").read_text())


def test_default_is_fill_in():
    assert RUN.DEFAULT_SELECTION == "fill-in"
    with pytest.raises(ValueError):
        RUN.run_method("derived", {"tolerance": 1}, "x", {"build": [], "bound": [], "kept_back": []}, [], [], "nope")


def test_derived_router_split_never_more_routes_than_k():
    rng = random.Random(7)
    for _ in range(30):
        contract = _contract(tol=0.3, edges=[0.2, 0.4, 0.6, 0.8])
        build, bound = _rows(rng, 200, 0.1), _rows(rng, rng.randint(30, 200), 0.1)
        coords = _prepare(contract, build + bound)
        bc = {}
        for r in bound:
            bc[r["cell"]] = bc.get(r["cell"], 0) + 1
        routes, log, k, conf, need = RUN.derived_router_split(build, bc, contract, coords)
        assert len(routes) <= k
        assert need == rb.cases_needed(0.9, conf) and math.isclose(conf, 1 - 0.05 / (2 * k))


def test_subsample_scale():
    rows = RUN.load_cases("pipe")
    pool = [r for r in rows if r["pool"] == "method"]
    one, two = RUN.subsample(pool, 1), RUN.subsample(pool, 1, 2)
    assert {p: len(v) for p, v in one.items()} == {"build": 50, "bound": 60, "kept_back": 35}
    assert {p: len(v) for p, v in two.items()} == {"build": 100, "bound": 120, "kept_back": 70}
    assert one == RUN.subsample(pool, 1, scale=1)      # scale 1 is the v0.5 and v0.6 cut
