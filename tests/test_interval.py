import importlib.util
import json
from math import inf, nan, nextafter
from pathlib import Path

import pytest

from uqais.interval import Axis, Interval, finite, point_cell, route


def box(lo, hi, status="epistemic"):
    return Interval(lo, hi, "1", "fixture", status)


AX = {"x": Axis(0, 3, "1", (1, 2))}


@pytest.mark.parametrize("lo,hi", [(2, 1), (-1, 2), (2, 4), (nan, 1), (0, inf)])
def test_bad(lo, hi):
    assert route({"x": box(lo, hi)}, AX).scope == "unassessed"


def test_boxes():
    assert route({}, AX).reason
    assert route({"x": box(0, 1, "mixed")}, AX).scope == "unassessed"
    assert route({"x": box(0, .9)}, AX).cells == ((0,),)
    assert route({"x": box(1, 1)}, AX).scope == "population"
    assert route({"x": box(0, 1)}, AX).cells == ((0,), (1,))
    both = route({"x": box(.5, 2), "y": box(1, 2)}, dict(AX, y=AX["x"]))
    assert both.cells == tuple((i, j) for i in range(3) for j in (1, 2))
    for problem in ("guard 1±.1", "uncertain cut", "unknown material"):
        assert route({"x": box(.8, 1.2)}, AX, unsupported=[problem]).scope == "unassessed"
    assert route({"nu": box(-1, 1)}, {"nu": Axis(-2, 2, "1")},
                 unsupported=["Re=U*D/nu"]).scope == "unassessed"


def test_interior_and_finite():
    # Constant loss over iid nuisance draws within each of two fixed states.
    def loss(x):
        return 1 - (x-1)**2
    data = {x: [loss(x)]*100 for x in (0, 2)}
    d, _ = finite([0, 2], data, .15, family_size=4)
    assert d.limit == 0 and not d.reason
    assert loss(1) > .15 and route({"x": box(0, 2)}, AX).reason
    for middle in ([], [0]*2, [1]*100, [nan]*100):
        assert finite([0, 1, 2], {**data, 1: middle}, .15, family_size=6)[0].reason
    assert finite([0, 2], {"population": [0]*500}, .15, family_size=4)[0].reason
    assert finite([0, 2], data, .15, family_size=1)[0].reason


def test_boundaries():
    pytest.importorskip("sklearn")
    folder = Path(__file__).resolve().parents[1] / "studies/rq1-throwaway/steps4to7"
    spec = importlib.util.spec_from_file_location("legacy", folder / "run.py")
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    for path in (folder / "contracts").glob("*.json"):
        c = json.loads(path.read_text())
        for name, kind, col, cuts in legacy.readable(c)[0]:
            if kind == "guard":
                if isinstance(cuts, str):
                    for val in (cuts, "other"):
                        coords = [(name, kind, col, cuts)]
                        row = {col: val}
                        assert point_cell(row, coords, c, legacy.cell_of) == legacy.cell_of(row, coords, c)
                    continue
                edges = [cuts*.9, cuts*1.1]
            else:
                edges = cuts
                # Test the cut on the resulting scalar group coordinate.
                kind = "input"
            coords = [(name, kind, col, cuts)]
            for cut in edges:
                for v in (nextafter(cut, -inf), cut, nextafter(cut, inf)):
                    expected = legacy.cell_of({col: v}, coords, c)
                    assert point_cell({col: box(v, v)}, coords, c, legacy.cell_of) == expected
                    if kind == "input":
                        axis = Axis(-1e30, 1e30, "1", tuple(cuts))
                        assert route({col: box(v, v)}, {col: axis}).cells == (expected,)
