"""Replay your own table: one CSV in, one comparison out. No solver is launched.

    python -m uqais.replay.table my_table.csv --limit 0.010 --units Cd --limit-source "why this limit" --out my-result

The table has one row per case: truth and pred (the solver's answer and the fast model's), and at least one x_ input.
Optional columns: case_id, group, split, cell and h_ columns, as in studies/tacr-bakeoff/README.md.
"""
import argparse
import csv
import io
import json
import shutil
from pathlib import Path

from .pack import digest, table
from .plugins import Blocked
from .report import BUILTINS, run

NAME = "own_table"
SPLITS = {"train", "build", "certify", "test"}


def read(path):
    reader = csv.reader(io.StringIO(Path(path).read_text(encoding="utf-8-sig")), strict=True)
    header = [h.strip() for h in next(reader, [])]
    if len(set(header)) != len(header):
        raise ValueError("a column name appears twice")
    rows = []
    for values in reader:
        if not values:
            continue
        if len(values) != len(header):
            raise ValueError(f"line {reader.line_num}: {len(values)} values for {len(header)} columns")
        rows.append(dict(zip(header, (v.strip() for v in values))))
    known = {"case_id", "group", "split", "cell", "truth", "pred"}
    missing = [c for c in ("truth", "pred") if c not in header]
    x, h = ([c for c in header if c.startswith(p)] for p in ("x_", "h_"))
    if missing or not x:
        raise ValueError("the table needs " + ", ".join([*missing, *([] if x else ["at least one x_ input column"])]))
    extra = [c for c in header if c not in known and c not in x and c not in h]
    for i, r in enumerate(rows):
        r.setdefault("case_id", f"case-{i + 1:05}")
        r.setdefault("group", "everything")
        r.setdefault("split", "test")
        if r["split"] not in SPLITS:
            raise ValueError(f"case {r['case_id']}: split is {r['split']!r}, use train, build, certify or test")
    return rows, x, h, "cell" in header, extra


def pack(rows, x, h, cell, a):
    """The same pinned folder the examples use, so the run can be repeated from its files alone."""
    cols = ["case_id", "group", "split", *(["cell"] if cell else []), *x]
    files = {"cases.csv": table(cols, [[r[c] for c in cols] for r in rows]),
             "reference.csv": table(["case_id", "truth"], [[r["case_id"], r["truth"]] for r in rows]),
             "predictions/table.csv": table(["case_id", "pred", *h], [[r[c] for c in ("case_id", "pred", *h)] for r in rows])}
    ntrain = sum(r["split"] == "train" for r in rows)
    facts = dict(dataset=NAME, source=Path(a.table).name, rights=a.rights, decision=f"find the {a.goal} and confirm five",
                 goal=a.goal, solver="not stated", time_basis="runs only", units=a.units, limit=a.limit,
                 limit_source=a.limit_source, regime_rule="the group column", exposure="not stated", access="owner-cleared",
                 sealed=False, models=["table"], groups=sorted({r["group"] for r in rows}), x=x, h=h,
                 cell="explicit" if cell else "group", training_runs=ntrain if a.training_runs is None else a.training_runs,
                 lineage="not stated")
    text = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in facts.items())
    text += "\n[sha256]\n" + "".join(f'"{k}" = "{digest(v)}"\n' for k, v in files.items())
    return {"facts.toml": text.encode(), **files}


def replay(a):
    rows, x, h, cell, extra = read(a.table)
    if extra:
        print("Not used:", ", ".join(extra))
    if a.router and not Path(a.router).stem.isidentifier():
        raise ValueError("name the router file with letters, digits and _ only")
    has = {r["split"] for r in rows}
    out = Path(a.out)
    inputs = out / "input"
    (inputs / "packs" / NAME / "predictions").mkdir(parents=True, exist_ok=False)
    files = pack(rows, x, h, cell, a)
    for name, data in files.items():
        (inputs / "packs" / NAME / name).write_bytes(data)
    method, plugins = a.method, ""
    if a.router:
        source = Path(a.router)
        method = source.stem
        (inputs / f"{method}.py").write_bytes(source.read_bytes())
        plugins = f'\n[plugins]\n{method} = "{digest(source.read_bytes())}"\n'
    config = dict(dataset=NAME, fast_model="table", regime=a.regime, method=method, budgets=a.budgets,
                  seeds=list(range(a.deals)), layouts=["deal", *(["shared"] if {"build", "certify", "test"} <= has else [])],
                  timeout_seconds=60, facts_sha256=digest(files["facts.toml"]))
    (inputs / "replay.toml").write_text(
        "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in config.items()) + plugins, encoding="utf-8")
    try:
        grid = run(inputs / "replay.toml", out / "result")
    except Exception:
        if not (out / "result").exists():
            shutil.rmtree(inputs)
        raise
    return grid, sum(r["split"] != "train" for r in rows if a.regime in ("all", r["group"]))


def lines(grid, n, a):
    yield f"{n} cases, limit {a.limit:g} {a.units}. Averages over {a.deals} random deals; 'shared' uses your own split once."
    yield "Net = runs saved - 10 x wrong answers trusted. Each random line replaces as many answers as the method above it, picked at random."
    yield f"{'budget':>7}  {'method':<20}{'solver runs':>12}{'saved':>8}{'wrong':>8}{'net':>9}"
    for r in grid:
        budget = r["budget"] if isinstance(r["budget"], str) else f"{r['budget']}%"
        name = "  random" if r["method"].startswith("random_") else r["method"]
        if r["completed"]:
            yield (f"{budget:>7}  {name:<20}{r['calls']:>12.1f}{r['raw_saved']:>8.1f}{r['wrong']:>8.1f}{r['net']:>9.1f}"
                   + (f"   ({len(r['blocked'])} deals could not run)" if r["blocked"] else ""))
        elif name.strip() != "random":
            yield f"{budget:>7}  {name:<20}could not run: {next(iter(r['blocked'].values()))}"


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m uqais.replay.table", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("table")
    p.add_argument("--limit", type=float, required=True, help="largest acceptable absolute error, in the units of truth")
    p.add_argument("--units", required=True, help="units of truth and pred")
    p.add_argument("--limit-source", required=True, help="where the limit comes from, decided before looking at any error")
    p.add_argument("--goal", choices=("min", "max"), default="min", help="the five best designs are confirmed with the solver")
    p.add_argument("--method", choices=("all", *BUILTINS), default="all")
    p.add_argument("--router", help="your own method, a Python file: see docs/replay-plugin.md")
    p.add_argument("--regime", default="all", help="all, or one name from the group column")
    p.add_argument("--budgets", type=int, nargs="+", default=[25, 50, 75], help="percent of cases spent on checks")
    p.add_argument("--deals", type=int, default=20, help="how many random deals to average")
    p.add_argument("--training-runs", type=int, help="solver runs that trained the fast model (default: the train rows)")
    p.add_argument("--rights", default="not stated", help="licence or owner of the table, written into the record")
    p.add_argument("--out", required=True, help="a new folder")
    a = p.parse_args(argv)
    try:
        grid, n = replay(a)
    except FileExistsError:
        p.error(f"{a.out} already holds a run, choose a new folder")
    except (ValueError, OSError, csv.Error, Blocked) as exc:
        p.error(str(exc))
    print("\n".join(lines(grid, n, a)))
    print(f"Every deal is in {a.out}/result. Repeat it with: python -m uqais.replay {a.out}/input/replay.toml --out NEW")


if __name__ == "__main__":
    main()
