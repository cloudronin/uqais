"""Local jobs. Treat installed recipes as trusted code. The log detects edits,
not a writer with permission to replace the entire folder. Retain the last
reported head independently to detect wholesale rollback.
"""
import argparse
import builtins
import csv
import hashlib
import io
import json
import math
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from . import solvers
from .workflow import CannotRun, Waiting, load_recipe, play


def _json(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _reply(message, **data):
    return dict(message=message, **data)


def _csv(data, required, designs=False):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    fields = reader.fieldnames or []
    extra = set(fields) - set(required)
    if len(fields) != len(set(fields)) or not set(required) <= set(fields) or any(
        not designs or not (k == "cell" or k.startswith(("x_", "h_"))) for k in extra
    ):
        raise ValueError("expected unique CSV columns " + ",".join(required))
    rows = {}
    for r in reader:
        key = r["case_id"]
        if None in r or any(not v or v.strip() != v for v in r.values()) or key in rows:
            raise ValueError(f"invalid or duplicate CSV row {reader.line_num}")
        if designs and r["split"] not in ("build", "certify", "test"):
            raise ValueError(f"row {reader.line_num}: expected build, certify or test")
        for k in fields:
            if k in ("case_id", "group", "cell", "split"):
                continue
            if k == "answer" and r[k] == "failed":
                r[k] = None
                continue
            try:
                r[k] = float(r[k])
                if not math.isfinite(r[k]):
                    raise ValueError
            except ValueError:
                raise ValueError(f"row {reader.line_num}, {k}: expected finite number") from None
        rows[key] = r
    if not rows:
        raise ValueError("empty CSV")
    return rows


def _designs(data):
    return _csv(data, ["case_id", "group", "split", "pred"], True)


def _evaluate(spec, recipe, rows, answers):
    def solve(ids, role):
        missing = [k for k in ids if k not in answers]
        if missing:
            raise Waiting(missing, role)
        return {k: answers[k] for k in ids}

    try:
        result = play(recipe, list(rows.values()), solve, **spec["settings"])
    except Waiting as w:
        return dict(role=w.role, pending=w.ids)
    except CannotRun as e:
        return dict(role="blocked", pending=[], reason=str(e))
    if result["outside_proof"] or recipe.describe()["steps"]["prove"]["part"] != "v012":
        result["promise"] = None
    pending = [d["case_id"] for d in result["decisions"]
               if d["decision"] == "solver" and d["case_id"] not in answers]
    return dict(role="solver" if pending else "done", pending=pending, result=result)


def _runtime():
    from importlib.metadata import version
    files = Path(__file__).parent / "workflow"
    return dict(code={f.name: _hash(f.read_bytes()) for f in files.glob("*.py")},
                versions={n: version(n) for n in ("scipy", "scikit-learn", "numpy")})


def _prepare(designs, limit, seed, budget, recipe, solver):
    data = Path(designs).read_bytes()
    rows = _designs(data)
    columns = list(builtins.next(iter(rows.values())))
    maximum = sum(r["split"] != "test" for r in rows.values())
    budget = maximum if budget is None else budget
    if (type(limit) not in (int, float) or not math.isfinite(limit) or limit <= 0
            or type(seed) != int or not 0 <= seed < 2**32
            or type(budget) != int or not 0 <= budget <= maximum):
        raise ValueError("expected positive finite limit, uint32 seed and budget within setup size")
    part = load_recipe(recipe)
    settings = dict(limit=limit, budget=budget, seed=seed,
                    x=[k for k in columns if k.startswith("x_")],
                    h=[k for k in columns if k.startswith("h_")])
    spec = dict(runtime=_runtime(), settings=settings, designs=_hash(data), count=len(rows), recipe=part.describe())
    spec["solver"] = solvers.prepare(solver, columns)
    spec["execution_key"] = _hash(_json(spec).encode())
    state = _evaluate(spec, part, rows, {})
    return data, part, spec, state


def plan(designs, *, limit, seed=0, budget=None, recipe="v012", solver="step"):
    _, _, spec, state = _prepare(designs, limit, seed, budget, recipe, solver)
    return _reply("The plan uses the supplied row order and split.", **spec, **state)


def check(designs, **options):
    result = plan(designs, **options)
    result["message"] = "The CSV and recipe passed validation."
    if result["solver"].get("missing"):
        result["message"] = "Manual CSV only because the step solver lacks required inputs."
    return result


def _append(db, previous, event):
    body = _json(dict(previous=previous, **event))
    head = _hash(body.encode())
    db.execute("INSERT INTO log(body,hash) VALUES(?,?)", (body, head))
    db.execute("UPDATE tip SET hash=?", (head,))
    return head


def _files(root):
    return {p.name: _hash(p.read_bytes()) for p in root.iterdir()}


def start(folder, designs, *, limit, seed=0, budget=None, recipe="v012", parent=None, solver="step"):
    data, part, spec, state = _prepare(designs, limit, seed, budget, recipe, solver)
    dest = Path(folder).resolve()
    if dest.exists():
        previous = report(dest)
        if parent or all(previous["spec"][k] == v for k, v in spec.items()):
            raise FileExistsError("job exists, resume it or choose a new directory")
        parent = dest
        dest = dest.with_name(dest.name + "-" + uuid4().hex)
    if parent is not None:
        old = status(parent)
        spec["parent"] = dict(id=old["id"], head=old["head"])
    spec["id"] = uuid4().hex
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        root = Path(scratch) / "job"
        root.mkdir()
        ref = part.save(root / "recipe")
        if _json(load_recipe(ref).describe()) != _json(spec["recipe"]):
            raise ValueError("recipe failed round trip")
        spec["files"] = _files(ref.parent)
        (root / "designs.csv").write_bytes(data)
        (root / "job.json").write_text(_json(spec), encoding="utf-8")
        with closing(sqlite3.connect(root / "log.sqlite")) as db, db:
            db.executescript("""
                CREATE TABLE log(seq INTEGER PRIMARY KEY, body TEXT, hash TEXT);
                CREATE TABLE tip(hash TEXT);
                INSERT INTO tip VALUES(NULL);
                CREATE TRIGGER fixed BEFORE UPDATE ON log BEGIN SELECT RAISE(ABORT,'append only'); END;
                CREATE TRIGGER retain BEFORE DELETE ON log BEGIN SELECT RAISE(ABORT,'append only'); END;
            """)
            _append(db, None, dict(spec=spec, answers={}, state=state))
        root.rename(dest)
    return dict(status(dest), folder=str(dest))


def _job(folder, incoming=None, export=None, detail=False, execute=None):
    root = Path(folder)
    with closing(sqlite3.connect((root/"log.sqlite").resolve().as_uri()+"?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        head, answers, receipts = None, {}, {}
        for i, (seq, body, digest) in enumerate(db.execute("SELECT * FROM log ORDER BY seq"), 1):
            event = json.loads(body)
            if seq != i or event["previous"] != head or _hash(body.encode()) != digest:
                raise ValueError("broken event chain")
            if i == 1:
                spec = event["spec"]
            elif not event["answers"].keys() <= set(state["pending"]):
                raise ValueError("unexpected answer in log")
            receipts.update(event.get("receipts", {}))
            answers.update(event["answers"])
            head, state = digest, event["state"]
        if not head or db.execute("SELECT hash FROM tip").fetchall() != [(head,)]:
            raise ValueError("missing log tail")
        raw = (root/"designs.csv").read_bytes()
        if ((root/"job.json").read_bytes() != _json(spec).encode() or _hash(raw) != spec["designs"]
                or _files(root/"recipe") != spec["files"]):
            raise ValueError("frozen inputs changed")
        rows = _designs(raw)
        attempts = {}
        if execute is not None and any(r["status"] == "failed" for r in receipts.values()):
            raise ValueError("previous solver failure, inspect report and continue by manual CSV")
        if execute is not None and state["pending"]:
            if not execute or execute != spec.get("execution_key"):
                raise ValueError("supply the execution_key from the matching job plan")
            if spec["solver"].get("missing"):
                raise ValueError("missing inputs: " + ", ".join(spec["solver"]["missing"]))
            if spec["runtime"] != _runtime():
                raise ValueError("runtime changed since start")
            key = state["pending"][0]
            value, attempts[key] = solvers.solve(spec["solver"], rows[key])
            new = {key: value}
            receipts.update(attempts)
        elif incoming is not None:
            batch = _csv(Path(incoming).read_bytes(), ["case_id", "answer"])
            new = {k: v["answer"] for k, v in batch.items()}
        else:
            new = {}
        if new:
            if not new.keys() <= set(state["pending"]):
                raise ValueError("only outstanding case IDs may be answered once")
            answers.update(new)
            pending = [k for k in state["pending"] if k not in new]
            if pending or state["role"] == "solver":
                state.update(pending=pending, role=state["role"] if pending else "done")
            else:
                if spec["runtime"] != _runtime():
                    raise ValueError("runtime changed since start")
                part = load_recipe(root/"recipe"/"recipe.toml")
                if _json(part.describe()) != _json(spec["recipe"]):
                    raise ValueError("recipe version changed")
                state = _evaluate(spec, part, rows, answers)
            head = _append(db, head, dict(answers=new, state=state, receipts=attempts))
        cases = [rows[k] for k in state["pending"]]
        if export is not None:
            with Path(export).open("x", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(builtins.next(iter(rows.values()))))
                writer.writeheader()
                writer.writerows(cases)
        if detail:
            state.update(spec=spec, answers=answers, cases=cases, receipts=receipts)
        return _reply(f"Job stage is {state['role']} with {len(cases)} answers outstanding.",
                      id=spec["id"], head=head, received=len(answers), **state)


def status(folder):
    return _job(folder)


def next(folder, output=None):
    data = _job(folder, export=output, detail=True)
    data.pop("answers")
    return data


def answer(folder, answers):
    return _job(folder, incoming=answers)


def report(folder):
    return _job(folder, detail=True)


def explain(folder, case_id):
    data = report(folder)
    result = data.get("result", {})
    for d in result.get("decisions", []):
        if d["case_id"] == case_id:
            return _reply(d["text"], decision=d, head=data["head"])
    for role in ("learning", "proof"):
        if case_id in result.get(role, []):
            return _reply(f"This case was used for {role}.", head=data["head"], role=role)
    if case_id in data["pending"] or case_id in data["answers"]:
        return _reply("This case belongs to an unfinished job.", head=data["head"])
    raise ValueError("unknown case or no decision yet")


def run(folder, answers=None, output=None, *, execute=None):
    """Advance one CSV batch, or execute the frozen solver with the plan key."""
    if execute is not None:
        if answers is not None or output is not None:
            raise ValueError("execute cannot be combined with manual CSV options")
        while True:
            data = _job(folder, detail=True, execute=execute)
            if not data["pending"] or any(r["status"] == "failed" for r in data["receipts"].values()):
                if any(r["status"] == "failed" for r in data["receipts"].values()):
                    data.update(solver_failure=True, message="A solver failed, inspect the receipts before continuing.")
                return data
    if answers is not None:
        answer(folder, answers)
    return next(folder, output)


def main(argv):
    machine = "--json" in argv

    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise ValueError(message)

    parser = Parser(prog="uqais job")
    commands = parser.add_subparsers(required=True)
    for fn in (check, plan, start, next, answer, status, explain, report, run):
        p = commands.add_parser(fn.__name__)
        p.set_defaults(fn=fn)
        p.add_argument("--json", action="store_true")
        if fn not in (check, plan):
            p.add_argument("folder")
        if fn in (check, plan, start):
            p.add_argument("designs")
            p.add_argument("--limit", type=float, required=True)
            p.add_argument("--budget", type=int)
            p.add_argument("--seed", type=int, default=0)
            p.add_argument("--recipe", default="v012")
            p.add_argument("--solver", default="step", help="step or a trusted local solver JSON file")
        if fn is start:
            p.add_argument("--parent")
        if fn is answer:
            p.add_argument("answers")
        if fn is explain:
            p.add_argument("case_id")
        if fn is run:
            p.add_argument("--answers")
            p.add_argument("--execute", metavar="EXECUTION_KEY", help="run the trusted solver shown by plan")
        if fn in (run, next):
            p.add_argument("--output")
    try:
        args = vars(parser.parse_args(argv))
        args.pop("json")
        result = args.pop("fn")(**args)
        code = 4 if result.get("solver_failure") else 3 if result.get("role") == "blocked" else 0
    except (ValueError, OSError, KeyError, TypeError, csv.Error, sqlite3.Error, ImportError) as e:
        result, code = _reply(str(e), error=type(e).__name__), 2
    print(_json(result) if machine else result["message"] + "\n" + json.dumps(result, indent=2))
    return code
