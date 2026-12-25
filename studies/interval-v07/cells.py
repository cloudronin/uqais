"""Check all legacy worked-example and 2013 pipe cells before aggregation."""
import hashlib
import importlib.util
import json
from pathlib import Path

from uqais.interval import Interval, point_cell

here = Path(__file__).resolve().parent
rq = here.parent / "rq1-throwaway"
spec = importlib.util.spec_from_file_location("rerun", rq / "pipe-re4000/rerun.py")
pipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipe)
run = pipe.RUN
report = {}


def check(name, c, rows):
    coords, _ = run.readable(c)
    cells = []
    for row in rows:
        wrapped = {k: Interval(v, v, "native", "legacy replay") if type(v) in (float, int) else v
                   for k, v in row.items()}
        cell = run.cell_of(row, coords, c)
        assert cell == point_cell(wrapped, coords, c, run.cell_of)
        cells.append(cell)
    report[name] = dict(exact=len(cells), sha256=hashlib.sha256(json.dumps(cells).encode()).hexdigest())


for path in sorted((rq / "steps4to7/contracts").glob("*.json")):
    contract = json.loads(path.read_text())
    check(path.stem, contract, run.load_cases(contract["example"]))
for declaration in ("as-written", "edge-4000"):
    for name, form in pipe.forms(declaration):
        check(declaration+"/"+name, pipe.contract_of(name, form), pipe.load_cases("gnielinski-2013"))
(here / "cells.json").write_text(json.dumps(report, indent=2)+"\n")
print(sum(entry["exact"] for entry in report.values()), "point cells matched")
