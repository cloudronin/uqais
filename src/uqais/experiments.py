"""Offline recipe comparisons on one case pack. Uncertainty is conditional on the pack."""
import argparse
import json
import sqlite3
import statistics
from pathlib import Path

from . import jobs
from .workflow import CannotRun, FilePart, Recipe, SLOTS, load_recipe, names
from .replay.pack import digest, encode, load
from .replay.plugins import HERE
from .replay.report import settings
from .replay.sweep import cell, prepare

COMMANDS = dict(replay="run one recipe on a replay config", compare="compare each swap and their combination",
                history="verify and read a saved job or replay", parts="list or check recipe parts")
FILES = ("manifest.json", "audit.jsonl", "grid.json")


def _part(spec):
    slot, sep, name = spec.partition("=")
    if not sep or slot not in SLOTS or not name:
        raise ValueError("expected STEP=PART for " + ", ".join(SLOTS))
    if name.startswith("file:"):
        path, sep, sha = name[5:].rpartition("#")
        if not sep or not sha:
            raise ValueError("use file:PATH#SHA256")
        return slot, FilePart(path, sha)
    return slot, name


def parts(action="list", spec=None):
    if action == "list" and spec is None:
        return dict(message="Available parts and recipes.", **names())
    if action != "check" or not spec:
        raise ValueError("use parts list or parts check STEP=PART")
    slot, part = _part(spec)
    recipe = Recipe("check", {slot: part})
    from .workflow.testing import check_recipe
    return dict(part=recipe.describe()["steps"][slot], **check_recipe(recipe))


def _recipes(recipe, swaps):
    base = load_recipe(recipe)
    arms = {"base": base}
    combined = {}
    for spec in swaps:
        slot, part = _part(spec)
        if slot in combined:
            raise ValueError("each step can be replaced only once per comparison")
        combined[slot] = part
        arms[slot] = base.swap(slot, {slot: part})
    if len(combined) > 1:
        arms["together"] = base.swap("together", combined)
    return arms


def _summarize(budget, trials):
    reference = trials["base"]
    for name, by_seed in trials.items():
        valid = {s: r["metrics"] for s, r in by_seed.items() if "metrics" in r}
        paired = [m["net"] - reference[s]["metrics"]["net"] for s, m in valid.items()
                  if "metrics" in reference[s]]
        means = {key: statistics.fmean(m[key] for m in valid.values()) if valid else None
                 for key in ("raw_saved", "wrong", "trusted", "net", "calls")}
        yield dict(budget=budget, arm=name, draws=len(by_seed), completed=len(valid),
                   blocked_share=1-len(valid)/len(by_seed), **means,
                   pairs=len(paired), net_minus_base=statistics.fmean(paired) if paired else None,
                   paired_se=statistics.stdev(paired)/len(paired)**.5 if len(paired)>1 else None)


def _run(config, out, arms):
    config = Path(config)
    raw = config.read_bytes()
    cfg, plugins = settings(raw, config.parent)
    if plugins or cfg["method"] not in ("all", "v012"):
        raise ValueError("use a v012 or all design config without routers; select recipes via --recipe")
    inputs, truth, facts, files = load(config.parent/"packs", cfg["dataset"], cfg["fast_model"],
                                     cfg["regime"], cfg.get("facts_sha256"))
    training = [r | {"truth": truth[r["case_id"]]} for r in inputs if r["split"] == "train"]
    inputs = [r for r in inputs if r["split"] != "train"]
    truth = {r["case_id"]: truth[r["case_id"]] for r in inputs}
    if len(inputs) < 5:
        raise ValueError("at least five designs required")
    layouts = cfg.get("layouts", ["deal"])
    budgets = list(cfg["budgets"]) if "deal" in layouts else []
    if "shared" in layouts:
        budgets.append("shared")
    manifest = dict(settings=cfg, config_sha256=digest(raw), files=files, limit=facts["limit"],
                    runtime=jobs._runtime(), recipes={n: a.describe() for n, a in arms.items()},
                    uncertainty="Paired SE over common completed random setup seeds within budget, conditional on this pack. "
                                "One fixed shared split has no SE. Repeated cases are not independent observations.",
                    metrics="Whole sweep after five confirmations. Net = raw saved - 10 times wrong trusted. "
                            "Means use completed draws. Differences use common completed draws only.",
                    scope="Descriptive replay only. Swaps carry no statistical assurance here.")
    dest = Path(out)
    dest.mkdir(exist_ok=False, parents=True)
    (dest/FILES[0]).write_bytes(encode(manifest))
    grid = []
    with (dest/FILES[1]).open("xb") as log:
        for budget in budgets:
            shared = budget == "shared"
            cap = None if shared else (budget*len(inputs)//100 if isinstance(budget, int) else int(budget[6:]))
            trials = {name: {} for name in arms}
            for seed in ([0] if shared else cfg["seeds"]):
                rows, streams = prepare(inputs, seed, cap)
                for name, arm in arms.items():
                    result = cell(rows, truth, seed, streams, "v012", budget, HERE, facts, plugin=arm,
                                  training=training, layout="shared" if shared else "deal")
                    result["arm"] = name
                    trials[name][seed] = {k: result[k] for k in ("metrics", "blocked") if k in result}
                    log.write(encode(result)+b"\n")
            grid.extend(_summarize(budget, trials))
    (dest/FILES[2]).write_bytes(encode(grid))
    (dest/"SHA256SUMS").write_text(_checks(dest), encoding="ascii")
    return history(dest)


def _checks(root):
    return "".join(f"{digest((root/name).read_bytes())}  {name}\n" for name in FILES)


def replay(config, out, recipe="v012"):
    return _run(config, out, _recipes(recipe, []))


def compare(config, out, swaps, recipe="v012"):
    if not swaps:
        raise ValueError("at least one swap required")
    return _run(config, out, _recipes(recipe, swaps))


def history(folder):
    root = Path(folder)
    if (root/"log.sqlite").is_file():
        head = jobs.status(root)["head"]
        from contextlib import closing
        with closing(sqlite3.connect((root/"log.sqlite").resolve().as_uri()+"?mode=ro", uri=True)) as db:
            events = []
            for seq, body, sha in db.execute("SELECT * FROM log ORDER BY seq"):
                event = json.loads(body)
                if digest(body.encode()) != sha or event["previous"] != (events[-1]["head"] if events else None):
                    raise ValueError("broken job history")
                events.append(dict(seq=seq, head=sha, answered=list(event["answers"]), role=event["state"]["role"]))
        if not events or events[-1]["head"] != head:
            raise ValueError("job changed while reading history")
        return dict(message="The job chain verified.", events=events)
    if (root/"SHA256SUMS").read_text(encoding="ascii") != _checks(root):
        raise ValueError("replay checksum mismatch")
    return dict(message="Saved replay checksums verified.", manifest=json.loads((root/FILES[0]).read_bytes()),
                grid=json.loads((root/FILES[2]).read_bytes()))


def main(argv):
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise ValueError(message)

    command = argv[0]
    p = Parser(prog="uqais "+command, description=COMMANDS[command])
    p.add_argument("--json", action="store_true")
    if command in ("replay", "compare"):
        p.add_argument("config", help="case pack TOML, method v012 or all selects design only")
        p.add_argument("--out", required=True)
        p.add_argument("--recipe", default="v012")
        if command == "compare":
            p.add_argument("--swap", action="append", dest="swaps", required=True, metavar="STEP=PART")
    elif command == "history":
        p.add_argument("folder")
    else:
        p.add_argument("action", nargs="?", default="list", choices=("list", "check"))
        p.add_argument("spec", nargs="?")
    try:
        args = vars(p.parse_args(argv[1:]))
        args.pop("json")
        result = globals()[command](**args)
        code = 0
    except (ValueError, OSError, TypeError, ImportError, KeyError, AttributeError, sqlite3.Error, CannotRun) as e:
        result, code = dict(message=str(e), error=type(e).__name__), 2
    print(json.dumps(result, allow_nan=False, indent=None if "--json" in argv else 2))
    return code
