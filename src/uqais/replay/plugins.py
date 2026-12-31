"""Pure routing adapters. No reference files or solver objects enter this module."""
import sys
from importlib.util import find_spec
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType

import numpy as np

from ..workflow.engine import CannotRun
from .pack import LIMIT, digest

STUDY = ("v012", "guardrails", "tacr")
HERE = Path(__file__).resolve().parent      # holds byte copies of the frozen study files, checked by the hashes below
PINS = {
    "compare.py": "9dc52d0b5766e74c07c38c20fc84f5e763771f3a61c4e27e0dfc1aecc6e1f1e8",
    "../tacr-bakeoff-2/methods/fix3.py": "3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c",
    "ag.py": "81e36ff60fe452c05d7ca723963a8fdf84177ca2a053e906c64546d4f047103b",
    "tacr.py": "826626053d740734dc2511f327f94e3e2aa68c1fab5db90a5dffb8edcc356f6e",
}


Blocked = CannotRun       # an infeasible cell, recorded in the output grid


def study_module(name):
    """ag.py or tacr.py from the frozen files."""
    return module(HERE / "studies/tacr-bakeoff" / name, PINS[name])


def preflight(root, method):
    key = {"v012": "../tacr-bakeoff-2/methods/fix3.py", "guardrails": "ag.py", "tacr": "tacr.py"}[method]
    for filename in ("compare.py", key):
        f = Path(root)/"studies/tacr-bakeoff"/filename
        if not f.is_file() or f.is_symlink():
            raise Blocked(f"missing or linked source {filename}")
        if digest(f.read_bytes()) != PINS[filename]:
            raise ValueError("study source hash mismatch")
    for package in (("jax", "jaxlib") if method == "tacr" else ("sklearn",)):
        if find_spec(package) is None:
            raise Blocked(f"missing dependency {package}")


def module(path, expected):
    if not path.is_file() or path.is_symlink():
        raise Blocked(f"missing or linked source {path.name}")
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"source hash mismatch for {path.name}")
    loaded = ModuleType(path.stem)
    loaded.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), loaded.__dict__)
    return loaded


@contextmanager
def runner(root, method):
    folder = Path(root) / "studies/tacr-bakeoff"
    compare = module(folder / "compare.py", PINS["compare.py"])
    old_path = sys.path[:]
    name = {"guardrails": "ag", "tacr": "tacr"}.get(method)
    old = sys.modules.get(name)
    try:
        if name:
            key = name + ".py"
            sys.modules[name] = module(folder / key, PINS[key])
        yield compare
    except ModuleNotFoundError as exc:
        raise Blocked(f"missing dependency {exc.name}") from exc
    finally:
        sys.path[:] = old_path
        if name and old is None:
            sys.modules.pop(name, None)
        elif name:
            sys.modules[name] = old


def study(root, method, rows, paid, seed, facts=None, training=()):
    facts = facts or {"limit": LIMIT, "x": ["x_width", "x_length"], "h": []}
    # TACR's fit depends on the size of the numbers. Rescale so that the declared limit is always 0.010 here:
    # the same table in other units then gets the same decisions, and a drag table at 0.010 is unchanged.
    limit, scale = LIMIT, 1.0 if facts["limit"] == LIMIT else LIMIT / facts["limit"]
    rows = [*training, *rows]
    # The frozen runner also computes diagnostics. Mask all unpaid residuals
    # with zero and discard those diagnostics. Only the test mask is returned.
    pred = np.array([r["pred"] for r in rows]) * scale
    g = np.array([r["truth"] if r["split"] == "train" else paid.get(r["case_id"], r["pred"]) for r in rows]) * scale
    group = np.array([r["group"] for r in rows])
    at = {part: np.array([j for j, r in enumerate(rows) if r["split"] == part], int)
          for part in ("train", "build", "certify", "test")}
    t = dict(g=g, p=pred, err=abs(g-pred), H=np.array([[r[k] for k in facts["h"]] for r in rows]) if facts["h"] else None, group=group, rel=False, at=at,
             cell=[r["cell"] if isinstance(r.get("cell"), tuple) else (r.get("cell", r["group"]),) for r in rows],
             X=np.array([[r[k] for k in facts["x"]] for r in rows]))
    if len(at["train"]) and "cell" not in rows[0]:
        x = t["X"]
        ref = x[at["train"]]
        lo, hi = ref.min(0), ref.max(0)
        hi = hi + 1e-9 * np.maximum(1, np.abs(hi))
        codes = (x >= lo).astype(int) + (x >= hi)
        t["cell"] = [(a, *map(int, c)) for a, c in zip(group, codes)]
    with runner(root, method) as c:
        if method == "v012":
            if not c.FIX3.is_file() or c.FIX3.is_symlink():
                raise Blocked("missing fix3.py")
            source = c.FIX3.read_bytes()
            if digest(source) != PINS["../tacr-bakeoff-2/methods/fix3.py"]:
                raise ValueError("fix3.py source hash mismatch")
            return c.v012(t, limit, seed, source.decode())
        if method == "guardrails":
            return c.guardrails(t, t["err"] <= limit, seed)[0]
        h, _ = c.tacr_bar(t, seed)
        return c.narrow(h, limit, False)


def external(plugin, rows, paid):
    def samples(role):
        return [r | {"truth": paid[r["case_id"]]} for r in rows
                if r["split"] == role and r["case_id"] in paid]
    return plugin.call("decide", samples("build"), samples("certify"),
                       [r for r in rows if r["case_id"] not in paid])
