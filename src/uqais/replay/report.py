"""Report all configured cells and paired differences within one sweep only."""
import hashlib
from importlib import metadata
from pathlib import Path
import platform
import re
import tomllib

import numpy as np

from .. import __version__
from .pack import digest, encode, load
from .plugins import STUDY, PINS
from .external import Router
from .sweep import cell, prepare

BUILTINS = ("fast", "all_cfd", *STUDY)


def settings(raw, folder):
    cfg = tomllib.loads(raw.decode())
    required = {"method", "dataset", "regime", "fast_model", "seeds", "budgets"}
    if not required <= cfg.keys() or set(cfg)-required-{"plugins","layouts","facts_sha256","timeout_seconds"}:
        raise ValueError("unexpected or missing selector, budget or seed setting")
    for key in ("dataset", "fast_model", "regime", "method"):
        if not isinstance(cfg[key], str):
            raise ValueError(f"invalid {key}")
    timeout = cfg.get("timeout_seconds", 10)
    if type(timeout) is not int or timeout <= 0:
        raise ValueError("timeout_seconds must be a positive integer")
    for key, check in (
        ("budgets", lambda v: (type(v) is int and 0 <= v <= 100)
         or (isinstance(v, str) and re.fullmatch(r"count:(0|[1-9][0-9]*)", v))),
        ("layouts", lambda v: v in ("deal", "shared")),
        ("seeds", lambda v: type(v) is int and 0 <= v < 1000),
    ):
        values = cfg.get(key, ["deal"])
        if (not isinstance(values, list) or not values or not all(map(check, values))
                or len(set(values)) != len(values)):
            raise ValueError(f"invalid {key}")
    if not isinstance(cfg.get("plugins", {}), dict):
        raise ValueError("plugins must be a table")
    plugins = {}
    for name, sha in cfg.get("plugins", {}).items():
        if not name.isidentifier() or name.startswith("random_") or name in (*BUILTINS, "all", "random"):
            raise ValueError("invalid plugin name")
        plugins[name] = Router(folder / (name + ".py"), sha, timeout)
    if cfg["method"] not in (*BUILTINS, "all", *plugins):
        raise ValueError("unknown method selector")
    return cfg, plugins


def summary(grid, limit):
    out = []
    for (budget, method), trials in grid.items():
        valid = [r for r in trials.values() if "blocked" not in r]
        item = dict(limit=limit, method=method, budget=budget, completed=len(valid),
                    blocked={str(k): r["blocked"] for k, r in trials.items() if "blocked" in r})
        if valid:
            for name in ("calls", "raw_saved", "wrong", "trusted", "net", "top5_recall", "winner"):
                item[name] = float(np.mean([r["metrics"][name] for r in valid]))
        if len(valid) == len(trials) and budget != "shared":
            for ref in ("fast", "random_" + method):
                if ref == method or (budget, ref) not in grid:
                    continue
                paired = grid[budget, ref]
                delta = np.array([r["metrics"]["net"]-paired[k]["metrics"]["net"] for k, r in trials.items()])
                lo, hi = np.quantile(delta, [.025, .975])
                item["vs_" + ref] = dict(mean=float(delta.mean()), count=len(delta),
                    sd=float(delta.std(ddof=1)) if len(delta)>1 else None, low=float(lo), high=float(hi),
                    label="level" if lo <= 0 <= hi or len(delta)<2 else "higher" if lo>0 else "lower")
        out.append(item)
    return out


def checkout(folder):
    """The folder that holds the frozen study sources: beside the config, or where the command runs."""
    places = (folder.parent.parent, Path.cwd())
    return next((p for p in places if (p/"studies/tacr-bakeoff").is_dir()), places[0])


def run(config, dest):
    config = Path(config).resolve()
    folder = config.parent
    root = checkout(folder)
    raw = config.read_bytes()
    cfg, plugins = settings(raw, folder)
    inputs, truth, facts, files = load(folder / "packs", cfg["dataset"], cfg["fast_model"], cfg["regime"], cfg.get("facts_sha256"))
    training = [r | {"truth": truth[r["case_id"]]} for r in inputs if r["split"] == "train"]
    inputs = [r for r in inputs if r["split"] != "train"]
    truth = {r["case_id"]: truth[r["case_id"]] for r in inputs}
    if len(inputs) < 5:
        raise ValueError("at least five sweep cases required")
    if any(isinstance(b, str) and int(b[6:]) > len(inputs) for b in cfg["budgets"]):
        raise ValueError("count exceeds sweep size")
    methods = (*BUILTINS, *plugins) if cfg["method"] == "all" else tuple(dict.fromkeys(("fast", cfg["method"])))
    versions = {"python": platform.python_version(), "uqais": __version__}
    for dist in ("numpy", "scipy", "scikit-learn", "jax", "jaxlib"):
        try:
            versions[dist] = metadata.version(dist)
        except metadata.PackageNotFoundError:
            versions[dist] = None
    here = Path(__file__).parent
    sources = {f.name: digest(f.read_bytes()) for f in sorted(here.glob("*.py"))}
    for f in ("score.py", "splits.py"):
        sources[f] = digest((here.parent/f).read_bytes())
    manifest = dict(settings=cfg, config_sha256=digest(raw), facts=facts, files=files,
                    versions=versions, sources=sources, study_pins=PINS, scope=facts["access"])
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    (dest/"manifest.json").write_bytes(encode(manifest))
    grid = {}
    with (dest/"audit.jsonl").open("xb") as stream:
        def emit(name, row):
            row["method"] = name
            stream.write(encode(row)+b"\n")
            grid.setdefault((row["budget"], name), {})[row["seed"]] = {
                k: row[k] for k in ("blocked", "metrics") if k in row}
        jobs = []
        if "deal" in cfg.get("layouts", ["deal"]):
            jobs.extend((seed, budget) for seed in cfg["seeds"] for budget in cfg["budgets"])
        if "shared" in cfg.get("layouts", []):
            jobs.append((0, "shared"))
        for seed, budget in jobs:
            shared = budget == "shared"
            cap = None if shared else (budget * len(inputs) // 100 if type(budget) is int else int(budget[6:]))
            rows, seeds = prepare(inputs, seed, cap)
            layout = "shared" if shared else "deal"
            for name in methods:
                if name in STUDY and (not any(r["split"] == "test" for r in rows)):
                    r = dict(method=name, budget=budget, seed=seed, layout=layout, blocked="no test cases")
                else:
                    r = cell(rows, truth, seed, seeds, name, budget, root, facts,
                             plugins.get(name), training=training, layout=layout)
                emit(name, r)
                if name not in ("fast", "all_cfd"):
                    control = (dict(seed=seed, budget=budget, layout=layout, blocked="paired method blocked")
                               if "blocked" in r else cell(rows, truth, seed, seeds, "random", budget,
                                                          root, facts, match=len(r["pre_final_paid"]), layout=layout))
                    emit("random_"+name, control)
    report = summary(grid, facts["limit"])
    (dest/"grid.json").write_bytes(encode(report))
    with (dest/"SHA256SUMS").open("x") as out:
        for name in ("manifest.json", "audit.jsonl", "grid.json"):
            with (dest/name).open("rb") as stream:
                print(hashlib.file_digest(stream, "sha256").hexdigest(), " " + name, file=out)
    return report
