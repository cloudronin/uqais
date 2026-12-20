"""The shared split: one build / bound / kept-back split that every method uses (docs/shared-split-spec.md).

Every source is cut into three parts, by a rule nobody picks:
- build: set guard thresholds and draw routes;
- bound: learn each route's error bound;
- kept_back: scored once, route by route, after the method's decisions are written down.

Two rules, both salted with SALT and hashing `salt + source + ":" + case_id` with SHA-256:
- fixed lists, where every case is known: sort each stratum by the hash, cut by the quotas;
- per-case hash, where the list is not pinned yet: u = int(hash[:16], 16) / 2**64, then
  u < 0.35 build, u < 0.75 bound, the rest kept_back. A case's part depends on its own ID only.

The split files live in studies/splits/ (the race car's in studies/racecar/, for its licence) and are
pinned by MANIFEST.sha256, whose own SHA-256 is SPLITS_V1_SHA256 below. `check` re-derives every
file from its rule and its pinned universe; any edit shows as a failure and a visible diff.

Kept-back answers are gated: `load(source, "kept_back")` returns inputs only, and `score` joins the
answers only after it has hashed a predictions file holding a decision for every kept-back case.
Any other read of a test or holdout answer goes through `log_touch`, into touched.jsonl.

    python -m uqais.splits check
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

VERSION = "split-v1"
SALT = "uqais-split-v1:"
PARTS = ("build", "bound", "kept_back")
#: Per-case hash cut points: u < 0.35 build, u < 0.75 bound, else kept_back (shares 35/40/25).
CUTS = (("build", 0.35), ("bound", 0.75))
#: 29 bound cases give 90 % coverage at 95 % confidence (0.9**29 < 0.05). Fewer: the route is unbounded.
MIN_ROUTE_CASES = 29
HOLDOUT_SEED_STRING = "uqais-racecar-holdout-v1"
EDGE_POOL_SEED_STRING = "uqais-racecar-edge-pool-v1"
INSIDE_SHARE = 0.80  # race car inside: the central 80 % of each training range
EDGE_SHARE = 0.10    # race car edge band: 10 % of the range, just inside the limit (I6)
HOLDOUT_STREAM_LENGTH = 256
FREEZE_EARLIEST = "2027-01-30"
SCIPY_PIN = "1.18.1"
#: SHA-256 of studies/splits/MANIFEST.sha256. A test holds the two equal.
SPLITS_V1_SHA256 = "26070205b44569bd553a46dc8241fc804e1c95896a26165c1ab74609b0038e09"

ROOT = Path(__file__).resolve().parents[2]
#: Fields that carry a reference answer, or anything computed from one. Never returned for kept-back cases.
ANSWER_FIELDS = frozenset({"qoi_reference", "answer", "truth", "error", "abs_error", "rel_error", "signed_error",
                           "pct_error", "nu_measured", "within_bound"})
ANSWER_PATTERN = re.compile(r"(^|_)(reference|error|answer|truth|measured)(_|$)")
DECISION_FIELDS = ("route", "to_solver", "bound")


class SplitError(ValueError):
    """A split file, the manifest or a request does not follow the rules."""


class IncompletePredictions(SplitError):
    """A predictions file lacks a decision for some kept-back case, or has extra or repeated cases."""


class HoldoutLocked(SplitError):
    """The race car check shapes are locked until the freeze is recorded."""


# --- the two rules ----------------------------------------------------------------------------------

def key(source, case_id, salt=SALT):
    """The SHA-256 hex digest that orders and places a case (or, for grouped cases, its group)."""
    return hashlib.sha256(f"{salt}{source}:{case_id}".encode()).hexdigest()


def unit(source, case_id, salt=SALT):
    return int(key(source, case_id, salt)[:16], 16) / 2**64


def part_of(source, case_id, salt=SALT):
    """The per-case-hash rule."""
    u = unit(source, case_id, salt)
    for part, cut in CUTS:
        if u < cut:
            return part
    return "kept_back"


def natural(case_id):
    """Sort key: digits compare as numbers, so run_9 comes before run_10."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(case_id))]


def fixed_lists(source, members, quotas, salt=SALT):
    """Within each stratum, sort by hash and cut by the quotas in the order build, bound, kept_back."""
    parts = {p: [] for p in PARTS}
    for stratum, ids in members.items():
        q = quotas[stratum]
        if sum(q[p] for p in PARTS) != len(ids):
            raise SplitError(f"{source}/{stratum}: quotas {q} do not add up to {len(ids)} cases")
        order = sorted(ids, key=lambda i: key(source, i, salt))
        start = 0
        for p in PARTS:
            parts[p] += order[start:start + q[p]]
            start += q[p]
    return {p: sorted(ids, key=natural) for p, ids in parts.items()}


def per_case(source, members, salt=SALT):
    parts = {p: [] for p in PARTS}
    for ids in members.values():
        for i in ids:
            parts[part_of(source, i, salt)].append(i)
    return {p: sorted(ids, key=natural) for p, ids in parts.items()}


def ids_sha256(ids):
    """SHA-256 of the IDs sorted as strings, one per line, each line ending in a newline."""
    return hashlib.sha256("".join(f"{i}\n" for i in sorted(ids)).encode()).hexdigest()


def expand(spec):
    """IDs from an inline list or a range {"prefix", "width", "first", "last"}."""
    if "ids" in spec:
        return list(spec["ids"])
    if "id_range" not in spec:
        return []
    r = spec["id_range"]
    return [f"{r['prefix']}{i:0{r['width']}d}" for i in range(r["first"], r["last"] + 1)]


# --- files ------------------------------------------------------------------------------------------

def splits_dir():
    return Path(os.environ.get("UQAIS_SPLITS_DIR") or ROOT / "studies" / "splits")


def dumps(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def rules(root=None):
    return json.loads((Path(root or splits_dir()) / "rules.json").read_text())


def source_path(source, root=None):
    root = Path(root or splits_dir())
    entry = rules(root)["sources"].get(source)
    if entry is None:
        raise SplitError(f"unknown source {source!r}")
    return (root / entry["file"]).resolve()


def load_doc(source, root=None):
    path = source_path(source, root)
    if not path.exists():
        raise SplitError(f"{source}: {path.name} is not written yet")
    return json.loads(path.read_text())


def counts(doc):
    members = doc["universe"]["ids"]
    where = {i: p for p in PARTS for i in doc["parts"][p]}
    out = {s: {p: sum(1 for i in ids if where.get(i) == p) for p in PARTS} for s, ids in members.items()}
    out["total"] = {p: len(doc["parts"][p]) for p in PARTS}
    return out


def rederive(doc):
    """The document with its parts and counts recomputed from its rule and its universe."""
    doc = json.loads(json.dumps(doc))
    salt = doc.get("salt", SALT)
    members = doc["universe"]["ids"]
    if doc["status"] in ("rule_only", "dropped"):
        doc["parts"] = {p: [] for p in PARTS}
    elif doc["rule"] == "fixed_lists":
        doc["parts"] = fixed_lists(doc["source"], members, doc["strata"], salt)
    elif doc["rule"] == "per_case_hash":
        doc["parts"] = per_case(doc["source"], members, salt)
    else:
        raise SplitError(f"{doc['source']}: unknown rule {doc['rule']!r}")
    doc["counts"] = counts(doc)
    return doc


def materialize(source, members, listed_from, root=None):
    """Fill a rule_only per-case-hash source with its IDs (by stratum). Nothing else in the file changes."""
    path = source_path(source, root)
    doc = json.loads(path.read_text())
    if doc["status"] != "rule_only" or doc["rule"] != "per_case_hash":
        raise SplitError(f"{source}: only a rule_only per-case-hash source can be materialized")
    unknown = set(members) - set(doc["strata"])
    if unknown:
        raise SplitError(f"{source}: unknown strata {sorted(unknown)}")
    doc["universe"]["ids"] = {s: sorted(ids, key=natural) for s, ids in members.items()}
    doc["universe"]["listed_from"] = listed_from
    doc["status"] = "materialized"
    path.write_text(dumps(rederive(doc)))
    return doc


# --- pinned universes -------------------------------------------------------------------------------

def _git_show(commit, path):
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout


def pinned_bytes(pin):
    """The bytes of a pinned repository file: the working tree if it matches, else the named commit."""
    want = pin["sha256"]
    local = ROOT / pin["path"]
    if local.exists() and hashlib.sha256(local.read_bytes()).hexdigest() == want:
        return local.read_bytes()
    data = _git_show(pin["commit"], pin["path"])
    if data is not None and hashlib.sha256(data).hexdigest() == want:
        return data
    return None


def pinned_universe(doc):
    """Re-read the universe and the excluded training IDs from the pinned source.

    Returns (members, training_ids), or None when the pinned source is not reachable here."""
    pin = doc["universe"].get("pin") or {}
    kind = pin.get("kind")
    if kind == "id_ranges":
        return ({s: expand(spec) for s, spec in pin["strata"].items()},
                [i for spec in pin["training"] for i in expand(spec)])
    if kind == "drivaerml_split":
        data = pinned_bytes(pin)
        if data is None:
            return None
        split = json.loads(data)
        return {"in_range": split["in_range"], "out_of_range": split["out_of_range"]}, split["train"]
    if kind == "physmap_rows":
        try:
            from physmap import uqais_validation as v
        except ImportError:
            return None
        if hashlib.sha256(Path(v.__file__).read_bytes()).hexdigest() != pin["sha256"]:
            return None
        members, train = {}, []
        for r in v.rows():
            if r["x_over_D"] < v.X_OVER_D_CUTOFF:
                members.setdefault(f"re_{int(r['Re'])}", []).append(f"row_{r['row_id']}")
            else:
                train.append(f"row_{r['row_id']}")
        return members, train
    if kind == "racecar_design":
        data = pinned_bytes(pin)
        if data is None:
            return None
        rows = list(csv.DictReader(io.StringIO(data.decode())))
        members = {s: [r["case_id"] for r in rows if r["split"] == split] for s, split in pin["strata_from_split"].items()}
        for s, spec in pin.get("new", {}).items():
            members[s] = expand(spec)
        return members, [r["case_id"] for r in rows if r["split"] == "train"]
    return None


# --- the manifest -----------------------------------------------------------------------------------

def manifest_files(root=None):
    """Every split file the manifest covers, as paths relative to the splits folder, sorted."""
    root = Path(root or splits_dir())
    r = rules(root)
    names = ["README.md", "rules.json"] + [e["file"] for e in r["sources"].values()] + [r["racecar_holdout"]["file"]]
    return sorted(n for n in set(names) if (root / n).exists())


def manifest_text(root=None):
    root = Path(root or splits_dir())
    return "".join(f"{hashlib.sha256((root / n).read_bytes()).hexdigest()}  {n}\n" for n in manifest_files(root))


def write_manifest(root=None):
    root = Path(root or splits_dir())
    text = manifest_text(root)
    (root / "MANIFEST.sha256").write_text(text)
    return hashlib.sha256(text.encode()).hexdigest()


def manifest_sha256(root=None):
    path = Path(root or splits_dir()) / "MANIFEST.sha256"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_pinned(root=None, out=sys.stdout):
    """Print the split version and manifest hash; refuse if the files or the pin moved."""
    root = Path(root or splits_dir())
    got = manifest_sha256(root)
    print(f"split {VERSION}  manifest sha256 {got}", file=out)
    if (root / "MANIFEST.sha256").read_text() != manifest_text(root):
        raise SplitError("a split file differs from MANIFEST.sha256")
    if got != SPLITS_V1_SHA256:
        raise SplitError(f"manifest sha256 {got} differs from SPLITS_V1_SHA256 {SPLITS_V1_SHA256}")
    return got


# --- check ------------------------------------------------------------------------------------------

def check_doc(doc, problems, notes, recheck_universe=True):
    s = doc.get("source", "?")
    if doc.get("version") != VERSION:
        problems.append(f"{s}: version {doc.get('version')!r} is not {VERSION}")
    if doc.get("salt", SALT) != SALT and not str(doc.get("salt")).startswith(f"{SALT}variant:"):
        problems.append(f"{s}: salt {doc.get('salt')!r} is not {SALT}")
    seen = {}
    for p in PARTS:
        for i in doc["parts"][p]:
            if i in seen:
                problems.append(f"{s}: {i} is in both {seen[i]} and {p}")
            seen[i] = p
    universe = {i for ids in doc["universe"]["ids"].values() for i in ids}
    stray = set(seen) - universe
    if stray:
        problems.append(f"{s}: {len(stray)} listed cases are not in the universe, e.g. {sorted(stray)[:3]}")
    train = expand(doc["excluded_training"]) if doc.get("excluded_training") else []
    other = expand(doc["excluded_other"]) if doc.get("excluded_other") else []
    if train and ids_sha256(train) != doc.get("excluded_training_ids_sha256"):
        problems.append(f"{s}: excluded training IDs do not match their SHA-256")
    leaked = (set(train) | set(other)) & (set(seen) | universe)
    if leaked:
        problems.append(f"{s}: training cases in the split: {sorted(leaked, key=natural)[:5]}")
    if dumps(rederive(doc)) != dumps(doc):
        problems.append(f"{s}: the parts or counts differ from what the rule gives")
    if doc["status"] == "materialized" and recheck_universe:
        got = pinned_universe(doc)
        if got is None:
            notes.append(f"{s}: pinned universe not reachable here; checked against the IDs in the file")
        else:
            members, train_pinned = got
            want = {k: sorted(v, key=natural) for k, v in members.items()}
            if want != doc["universe"]["ids"]:
                problems.append(f"{s}: universe differs from its pinned source")
            if train and sorted(train_pinned) != sorted(train):
                problems.append(f"{s}: excluded training IDs differ from the pinned source")
    if doc["rule"] == "fixed_lists" and doc["status"] == "materialized":
        for stratum, q in doc["strata"].items():
            if doc["counts"].get(stratum) != q:
                problems.append(f"{s}/{stratum}: counts {doc['counts'].get(stratum)} differ from quotas {q}")


def check(root=None, out=sys.stdout):
    """Check every split file and the manifest. Returns the list of problems (empty when all is well)."""
    root = Path(root or splits_dir())
    problems, notes = [], []
    r = rules(root)
    if r.get("version") != VERSION or r.get("salt") != SALT:
        problems.append("rules.json: version or salt differs from the code")
    for source, entry in r["sources"].items():
        path = (root / entry["file"]).resolve()
        if not path.exists():
            notes.append(f"{source}: not written yet (due {entry['due']})")
            continue
        doc = json.loads(path.read_text())
        if doc.get("source") != source:
            problems.append(f"{entry['file']}: source is {doc.get('source')!r}, expected {source!r}")
        check_doc(doc, problems, notes)
        c = doc["counts"]["total"]
        print(f"{source:10s} {doc['status']:12s} {doc['rule']:14s} build {c['build']:4d}  bound {c['bound']:4d}  "
              f"kept_back {c['kept_back']:4d}  sha256 {hashlib.sha256(path.read_bytes()).hexdigest()[:16]}", file=out)
    holdout = root / r["racecar_holdout"]["file"]
    if holdout.exists():
        h = json.loads(holdout.read_text())
        if h.get("seed") != holdout_seed():
            problems.append("racecar holdout: seed is not the derived seed")
        if h.get("shapes"):
            problems.append("racecar holdout: the file holds shapes; it must hold settings only")
        problems += holdout_settings_problems(h)
    for n, line in enumerate((root / "touched.jsonl").read_text().splitlines(), 1):
        try:
            t = json.loads(line)
            assert {"time", "source", "part", "purpose"} <= set(t) and ("case_ids" in t) != ("count" in t)
        except (ValueError, AssertionError):
            problems.append(f"touched.jsonl line {n} is not a valid touch record")
    man = root / "MANIFEST.sha256"
    if not man.exists() or man.read_text() != manifest_text(root):
        problems.append("MANIFEST.sha256 does not match the split files")
    elif manifest_sha256(root) != SPLITS_V1_SHA256:
        problems.append(f"SPLITS_V1_SHA256 is not the manifest's SHA-256 ({manifest_sha256(root)})")
    for n in notes:
        print(f"note: {n}", file=out)
    print(f"split {VERSION}  manifest sha256 {manifest_sha256(root) if man.exists() else '-'}", file=out)
    for p in problems:
        print(f"PROBLEM: {p}", file=out)
    print("check passed" if not problems else f"check FAILED: {len(problems)} problem(s)", file=out)
    return problems


# --- reading cases: the answer gate and the touch log -----------------------------------------------

def is_answer(field):
    return field in ANSWER_FIELDS or bool(ANSWER_PATTERN.search(field))


def _read_table(table):
    if isinstance(table, (list, tuple)):
        return [dict(r) for r in table]
    path = Path(table)
    text = path.read_text()
    if path.suffix == ".csv":
        return list(csv.DictReader(io.StringIO(text)))
    if path.suffix == ".json":
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load(source, part, table=None, root=None):
    """The cases of one part, each {"case_id", "stratum", "part", ...inputs}.

    `table` (rows, or a CSV / JSON / JSONL path with a case_id column) adds each case's fields. For the
    kept-back part every answer field is dropped: the answers come only from `score`."""
    if part not in PARTS:
        raise SplitError(f"unknown part {part!r}")
    doc = load_doc(source, root)
    if doc["status"] != "materialized":
        raise SplitError(f"{source} is {doc['status']}: no cases to load")
    stratum = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
    rows = {r["case_id"]: r for r in _read_table(table)} if table is not None else {}
    out = []
    for i in doc["parts"][part]:
        fields = {k: v for k, v in rows.get(i, {}).items() if k not in ("case_id", "part", "stratum")}
        if part == "kept_back":
            fields = {k: v for k, v in fields.items() if not is_answer(k)}
        out.append({"case_id": i, "stratum": stratum[i], "part": part, **fields})
    return out


def log_touch(source, part, case_ids=None, count=None, purpose="", root=None):
    """Append one line to touched.jsonl: a test or holdout answer was read outside `score`."""
    root = Path(root or splits_dir())
    if source not in rules(root)["sources"]:
        raise SplitError(f"unknown source {source!r}")
    parts = [part] if isinstance(part, str) else list(part)
    if not parts or any(p not in PARTS for p in parts):
        raise SplitError(f"part must be one or more of {PARTS}")
    if (case_ids is None) == (count is None):
        raise SplitError("give either case_ids or count")
    if not purpose.strip():
        raise SplitError("say why the answers were read")
    rec = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": source,
           "part": parts[0] if len(parts) == 1 else parts}
    rec.update({"case_ids": sorted(case_ids, key=natural)} if case_ids is not None else {"count": int(count)})
    rec.update({"purpose": purpose, "split_version": VERSION})
    man = root / "MANIFEST.sha256"
    if man.exists():
        rec["manifest_sha256"] = manifest_sha256(root)
    with open(root / "touched.jsonl", "a") as handle:
        handle.write(json.dumps(rec) + "\n")
    return rec


def _read_predictions(path):
    data = Path(path).read_bytes()
    text = data.decode()
    try:
        rows = json.loads(text)
        if isinstance(rows, dict):
            rows = rows.get("predictions", [])
    except ValueError:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return data, rows


def score(source, predictions_path, answers, out_path=None, root=None, out=sys.stdout):
    """Score kept-back decisions: hash the predictions first, write the hash, only then join the answers.

    Each prediction: {"case_id", "route", "to_solver": bool, "bound": number or null}. `answers` is rows or a
    path, each with case_id, qoi_reference and qoi_predicted. This is the stub the per-tier scorer builds on."""
    root = Path(root or splits_dir())
    manifest = require_pinned(root, out)
    doc = load_doc(source, root)
    kept = doc["parts"]["kept_back"]
    if doc["status"] != "materialized" or not kept:
        raise SplitError(f"{source}: no kept-back cases to score")
    data, rows = _read_predictions(predictions_path)
    ids = [r.get("case_id") for r in rows]
    missing = sorted(set(kept) - set(ids), key=natural)
    extra = sorted({str(i) for i in ids} - set(kept), key=natural)
    repeated = sorted({i for i in ids if ids.count(i) > 1}, key=natural)
    incomplete = [r.get("case_id") for r in rows if any(f not in r for f in DECISION_FIELDS)
                  or not isinstance(r.get("to_solver"), bool)]
    if missing or extra or repeated or incomplete:
        raise IncompletePredictions(f"{source}: missing {len(missing)}, not kept-back {len(extra)}, repeated "
                                    f"{len(repeated)}, without a full decision {len(incomplete)}")
    result = {"split_version": VERSION, "manifest_sha256": manifest, "source": source,
              "predictions_sha256": hashlib.sha256(data).hexdigest(), "n": len(kept),
              "scored_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if out_path:
        Path(out_path).write_text(json.dumps(result, indent=1) + "\n")
    truth = {r["case_id"]: r for r in _read_table(answers)}
    cases, inside, bounded = [], 0, 0
    for r in sorted(rows, key=lambda r: natural(r["case_id"])):
        a = truth.get(r["case_id"], {})
        case = {k: r[k] for k in ("case_id", *DECISION_FIELDS)}
        ref, pred = a.get("qoi_reference"), a.get("qoi_predicted")
        if ref is not None and pred is not None:
            case["qoi_reference"], case["qoi_predicted"] = float(ref), float(pred)
            case["abs_error"] = abs(float(pred) - float(ref))
            if not r["to_solver"] and r["bound"] is not None:
                bounded += 1
                case["within_bound"] = case["abs_error"] <= float(r["bound"])
                inside += case["within_bound"]
        cases.append(case)
    result.update({"to_solver": sum(1 for r in rows if r["to_solver"]), "bounded": bounded,
                   "within_bound": inside, "cases": cases})
    if out_path:
        Path(out_path).write_text(json.dumps(result, indent=1) + "\n")
    return result


# --- race car check shapes: settings only until the freeze ------------------------------------------

def holdout_seed():
    """Derived, not chosen: the first 8 hex digits of SHA-256 of a fixed string."""
    return int(hashlib.sha256(HOLDOUT_SEED_STRING.encode()).hexdigest()[:8], 16)


def edge_pool_seed():
    """The seed of the 48 build and bound edge cases' own stream, derived the same way from another string."""
    return int(hashlib.sha256(EDGE_POOL_SEED_STRING.encode()).hexdigest()[:8], 16)


def _r(x):
    return round(float(x), 6)


def racecar_strata(train, oor):
    """Inside, edge and outside boxes from the training ranges {param: [lo, hi]} and out-of-range bands.

    inside: every parameter in the central INSIDE_SHARE of its range. edge: the rest inside, one parameter
    (rotating in stream order) in a band EDGE_SHARE of its range wide just inside either limit; the shape
    check refuses values past a limit (I6). outside: each parameter with an out-of-range band in that band,
    the rest anywhere in the training range."""
    margin = (1 - INSIDE_SHARE) / 2
    inside, bands = {}, {}
    for m, (lo, hi) in train.items():
        r = hi - lo
        inside[m] = [_r(lo + margin * r), _r(hi - margin * r)]
        bands[m] = [[_r(lo), _r(lo + EDGE_SHARE * r)], [_r(hi - EDGE_SHARE * r), _r(hi)]]
    outside = {m: [_r(lo), _r(hi)] for m, (lo, hi) in train.items()}
    outside.update({m: [_r(a), _r(b)] for m, (a, b) in oor.items()})
    return [{"name": "inside", "box": inside},
            {"name": "edge", "box": inside, "edge": {"rotation": list(train), "bands": bands}},
            {"name": "outside", "box": outside}]


def holdout_settings_problems(h):
    """Re-derive the race car settings from the training ranges in the file and the pinned source."""
    problems = []
    src = h.get("params_from", {})
    data = pinned_bytes(src) if {"path", "commit", "sha256"} <= set(src) else None
    if data is None:
        problems.append("racecar holdout: the training ranges' source is not pinned or does not match its SHA-256")
    if h.get("params") != list(h.get("train", {})):
        problems.append("racecar holdout: params are not the training ranges' parameters in order")
    if h.get("inside_share") != INSIDE_SHARE or h.get("edge_share") != EDGE_SHARE:
        problems.append("racecar holdout: inside or edge share differs from the code")
    elif h.get("strata") != racecar_strata(h.get("train", {}), h.get("oor", {})):
        problems.append("racecar holdout: strata do not re-derive from the training ranges")
    if h.get("scipy") != SCIPY_PIN or h.get("stream_length") != HOLDOUT_STREAM_LENGTH:
        problems.append("racecar holdout: scipy pin or stream length differs from the code")
    pool = h.get("edge_pool", {})
    if pool.get("seed") != edge_pool_seed():
        problems.append("racecar holdout: the edge pool seed is not the derived seed")
    if pool.get("seed") in {h.get("seed", 0) + k for k in range(len(h.get("strata", [])))}:
        problems.append("racecar holdout: the edge pool stream is one of the check streams")
    return problems


def require_freeze(root=None):
    root = Path(root or splits_dir())
    path = root / "freeze.json"
    if not path.exists():
        raise HoldoutLocked(f"no {path.name}: race car check shapes stay locked until the freeze is recorded")
    f = json.loads(path.read_text())
    if not re.fullmatch(r"[0-9a-f]{40}", str(f.get("freeze_commit", ""))):
        raise HoldoutLocked("freeze.json needs the procedure's freeze commit (40 hex digits)")
    try:
        when = date.fromisoformat(str(f.get("date")))
    except ValueError:
        raise HoldoutLocked("freeze.json needs a date (YYYY-MM-DD)") from None
    if when < date.fromisoformat(FREEZE_EARLIEST):
        raise HoldoutLocked(f"freeze date {when} is before {FREEZE_EARLIEST}")
    return f


def _scale_band(u, bands):
    total = sum(b - a for a, b in bands)
    x = u * total
    for a, b in bands:
        if x <= b - a:
            return a + x
        x -= b - a
    return bands[-1][1]


def generate_holdout(settings, n, root=None):
    """Draw the first n points of each stratum's stream. Refuses before the freeze and off the pinned scipy.

    settings: {"seed", "scipy", "params": [names], "strata": [{"name", "box": {param: [lo, hi]},
    optional "edge": {"rotation": [param, ...], "bands": {param: [[lo, hi], ...]}}}]}. Stratum k uses seed + k."""
    require_freeze(root)
    import scipy

    if scipy.__version__ != settings["scipy"]:
        raise SplitError(f"scipy {scipy.__version__} is not the pinned {settings['scipy']}")
    if settings["seed"] != holdout_seed():
        raise SplitError("the seed is not the derived seed")
    if not 0 < n <= HOLDOUT_STREAM_LENGTH:
        raise SplitError(f"n must be 1 to {HOLDOUT_STREAM_LENGTH}")
    return {stratum["name"]: _draw(settings["params"], stratum, settings["seed"] + k, n)
            for k, stratum in enumerate(settings["strata"])}


def _draw(names, stratum, seed, n):
    """The first n points of one stratum's scrambled Sobol stream (length HOLDOUT_STREAM_LENGTH)."""
    from scipy.stats import qmc

    stream = qmc.Sobol(d=len(names), scramble=True, rng=seed).random(HOLDOUT_STREAM_LENGTH)
    points = []
    for j, u in enumerate(stream[:n]):
        p = {m: stratum["box"][m][0] + float(u[i]) * (stratum["box"][m][1] - stratum["box"][m][0])
             for i, m in enumerate(names)}
        edge = stratum.get("edge")
        if edge:
            m = edge["rotation"][j % len(edge["rotation"])]
            p[m] = _scale_band(float(u[names.index(m)]), edge["bands"][m])
        points.append({"stream_index": j, **{m: round(v, 4) for m, v in p.items()}})
    return points


def generate_edge_pool(settings, n=None):
    """The build and bound edge cases (e000 to e047): the first n points of their own stream, default all
    HOLDOUT_STREAM_LENGTH. Point j is case e<j> for j below the case count; later points replace, in order,
    a case the preflight rejects. Not gated on the freeze: these are build and bound cases, not check shapes,
    and their stream is not one of the check streams."""
    import scipy

    if scipy.__version__ != settings["scipy"]:
        raise SplitError(f"scipy {scipy.__version__} is not the pinned {settings['scipy']}")
    pool = settings["edge_pool"]
    if pool["seed"] != edge_pool_seed():
        raise SplitError("the edge pool seed is not the derived seed")
    if pool["seed"] in {settings["seed"] + k for k in range(len(settings["strata"]))}:
        raise SplitError("the edge pool stream is one of the check streams")
    n = HOLDOUT_STREAM_LENGTH if n is None else n
    if not 0 < n <= HOLDOUT_STREAM_LENGTH:
        raise SplitError(f"n must be 1 to {HOLDOUT_STREAM_LENGTH}")
    stratum = next(s for s in settings["strata"] if s["name"] == pool["stratum"])
    ids = expand(pool)
    return [{"case_id": ids[p["stream_index"]] if p["stream_index"] < len(ids) else None, **p}
            for p in _draw(settings["params"], stratum, pool["seed"], n)]


def sobol_fingerprint(seed, d=5, n=8):
    """SHA-256 of the first n points of a scrambled Sobol stream (I8: same points on the pinned scipy)."""
    from scipy.stats import qmc

    pts = qmc.Sobol(d=d, scramble=True, rng=seed).random(n)
    return hashlib.sha256(json.dumps([[round(float(v), 12) for v in row] for row in pts]).encode()).hexdigest()


# --- command line -----------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m uqais.splits", description="The shared split (split-v1).")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="re-derive every split file and check the manifest and the pin")
    sub.add_parser("manifest", help="rewrite MANIFEST.sha256 and print its SHA-256")
    show = sub.add_parser("derive", help="print a source's file as its rule re-derives it")
    show.add_argument("source")
    touch = sub.add_parser("touch", help="log a read of test or holdout answers outside score")
    touch.add_argument("source")
    touch.add_argument("--part", required=True, help="build, bound, kept_back, or several joined by commas")
    touch.add_argument("--count", type=int)
    touch.add_argument("--case-ids", help="comma-separated case IDs")
    touch.add_argument("--purpose", required=True)
    mat = sub.add_parser("materialize", help="fill a rule_only source with its IDs, then rewrite the manifest")
    mat.add_argument("source")
    mat.add_argument("--stratum", action="append", required=True, metavar="NAME=FILE",
                     help="a stratum and a file with one case ID per line; repeat for each stratum")
    mat.add_argument("--listed-from", required=True, help="where the IDs came from: file, commit, SHA-256")
    pool = sub.add_parser("edge-pool", help="print the race car build and bound edge cases' stream as CSV")
    pool.add_argument("--n", type=int, default=HOLDOUT_STREAM_LENGTH)
    args = ap.parse_args(argv)
    try:
        if args.command == "check":
            return 1 if check() else 0
        if args.command == "manifest":
            print(write_manifest())
        elif args.command == "derive":
            sys.stdout.write(dumps(rederive(load_doc(args.source))))
        elif args.command == "touch":
            ids = args.case_ids.split(",") if args.case_ids else None
            parts = args.part.split(",")
            print(json.dumps(log_touch(args.source, parts if len(parts) > 1 else parts[0], ids, args.count,
                                       args.purpose)))
        elif args.command == "materialize":
            members = {}
            for item in args.stratum:
                name, _, path = item.partition("=")
                members[name] = [line.strip() for line in Path(path).read_text().splitlines() if line.strip()]
            materialize(args.source, members, args.listed_from)
            print(f"materialized {args.source}; new manifest sha256 {write_manifest()}: put it in SPLITS_V1_SHA256")
        elif args.command == "edge-pool":
            settings = json.loads((splits_dir() / rules()["racecar_holdout"]["file"]).read_text())
            rows = generate_edge_pool(settings, args.n)
            w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    except SplitError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
