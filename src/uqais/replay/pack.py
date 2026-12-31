"""Pinned case folders: the fabricated examples and your own tables."""
import csv
import hashlib
import io
import json
import math
import re
import tomllib
from pathlib import Path

from ..splits import is_answer

DATASETS = ("toy", "toy_shift")
MODELS = ("linear", "curved")
GROUPS = ("short", "long")
LIMIT = .010


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def table(header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode()


def fabricate(dataset):
    if dataset not in DATASETS:
        raise ValueError("dataset is not registered for synthetic replay")
    cases, truth = [], []
    preds = {m: [] for m in MODELS}
    for i in range(240):
        key = f"{dataset}-{i:03}"
        x = (i * 89 % 241) / 241
        y = (i % 2 + (i * 17 % 71) / 71) / 2
        group = GROUPS[int(y >= .5)]
        cases.append((key, group, "build" if i < 29 else "certify" if i < 84 else "test", x, y))
        base = .22 + .03 * x + .04 * y
        truth.append((key, base + (.013 if dataset == "toy_shift" else .007) * x ** 2))
        preds["linear"].append((key, base + .017 * (x > .8)))
        preds["curved"].append((key, base + .009 * x ** 2 - .015 * (y > .86)))
    facts = f'''dataset = "{dataset}"
source = "uqais.replay.pack.fabricate"
rights = "MIT synthetic"
decision = "minimize Cd and confirm five"
goal = "min"
solver = "fabricated polynomial"
time_basis = "runs only"
units = "dimensionless Cd"
limit = 0.010
limit_source = "fixed illustrative tolerance"
regime_rule = "x_length below 0.5 or at least 0.5"
exposure = "fabricated demonstration"
access = "synthetic"
sealed = false
models = ["linear", "curved"]
groups = ["short", "long"]
x = ["x_width", "x_length"]
h = []
cell = "group"
training_runs = 0
lineage = "analytic formulas, no fit"
'''
    payload = {
            "cases.csv": table(["case_id", "group", "split", "x_width", "x_length"], cases),
            "reference.csv": table(["case_id", "truth"], truth),
            **{f"predictions/{m}.csv": table(["case_id", "pred"], preds[m]) for m in MODELS}}


    facts += "\n[sha256]\n" + "".join(f'"{k}" = "{digest(v)}"\n' for k, v in payload.items())
    return {"facts.toml": facts.encode(), **payload}


def parse(data, fields, name="table"):
    reader = csv.reader(io.StringIO(data.decode()), strict=True)
    headers = next(reader, [])
    for i in range(max(len(fields), len(headers))):
        if fields[i:i+1] != headers[i:i+1]:
            raise ValueError(f"{name} row 1 column {i+1}: expected {fields[i:i+1]}, got {headers[i:i+1]}")
    rows = {}
    for i, values in enumerate(reader, 2):
        if len(values) != len(fields):
            raise ValueError(f"{name} row {i} column {min(len(values),len(fields))+1}: wrong width")
        row = dict(zip(fields, values))
        for k, value in row.items():
            at = f"{name} row {i} column {k}"
            if not value.strip() or value != value.strip():
                raise ValueError(f"{at}: missing or untrimmed value")
            if k == "case_id" and value in rows:
                raise ValueError(f"{at}: duplicate ID")
            if k.startswith(("x_", "h_")) or k in ("truth", "pred"):
                try:
                    row[k] = float(value)
                except ValueError:
                    raise ValueError(f"{at}: expected number") from None
                if not math.isfinite(row[k]):
                    raise ValueError(f"{at}: nonfinite number")
        rows[row["case_id"]] = row
    if not rows:
        raise ValueError(f"{name} row 2 column case_id: empty file")
    return rows


def validate(f, dataset, model, regime):
    for key in ("source", "rights", "decision", "solver", "time_basis", "units",
                "limit_source", "regime_rule", "exposure", "lineage"):
        if not isinstance(f.get(key), str) or not f[key].strip():
            raise ValueError(f"facts.toml field {key}: missing")
    if f.get("dataset") != dataset or f.get("sealed") is not False:
        raise ValueError("facts.toml dataset mismatch or sealed source")
    if f.get("access") not in ("synthetic", "owner-cleared") or f.get("goal") not in ("min", "max"):
        raise ValueError("facts.toml access must be synthetic or owner-cleared, and goal must be min or max")
    if type(f.get("limit")) not in (float, int) or not 0 < f["limit"] < math.inf:
        raise ValueError("facts.toml requires a positive finite limit, in the units of the answers")
    if type(f.get("training_runs")) is not int or f["training_runs"] < 0:
        raise ValueError("facts.toml invalid training_runs")
    for key in ("groups", "models", "x", "h"):
        values = f.get(key)
        if (not isinstance(values, list) or (key != "h" and not values)
                or not all(isinstance(v, str) and v.strip() == v != "" and
                           (key == "groups" or re.fullmatch(r"[a-zA-Z0-9_-]+", v)) for v in values)
                or len(values) != len(set(values))):
            raise ValueError(f"facts.toml invalid {key}: names must be unique, and x, h and model names may use only letters, digits, _ and -")
        if key in ("x", "h") and any(not v.startswith(key + "_") or is_answer(v) for v in values):
            raise ValueError(f"facts.toml invalid {key}: every name starts with {key}_ and none may look like an answer (truth, error, reference, measured)")
    if "all" in f["groups"] or model not in f["models"] or regime not in ["all", *f["groups"]]:
        raise ValueError("unknown model or regime")
    if f.get("cell") not in ("group", "explicit"):
        raise ValueError("facts.toml cell must be group or explicit")


def load(root, dataset, model, regime, pin=None):
    if not isinstance(dataset, str) or not re.fullmatch(r"(?:toy|toy_shift|own_[A-Za-z0-9_-]+)", dataset):
        raise ValueError("dataset must be a fixture or own_ pack")
    folder = Path(root)/dataset
    def read(name):
        path = folder/name
        if any(p.is_symlink() for p in (Path(root), folder, path.parent, path)) or not path.is_file():
            raise ValueError(f"missing or linked pack file {name}")
        return path.read_bytes()

    if dataset in DATASETS:
        pin = digest(fabricate(dataset)["facts.toml"])
    elif not isinstance(pin, str) or not re.fullmatch("[0-9a-f]{64}", pin):
        raise ValueError("own data requires independent facts_sha256")
    raw = read("facts.toml")
    if digest(raw) != pin:
        raise ValueError("facts.toml SHA-256 mismatch")
    f = tomllib.loads(raw.decode())
    validate(f, dataset, model, regime)
    cols = ["case_id", "group", "split", *(["cell"] if f["cell"] == "explicit" else []), *f["x"]]
    schemas = {"cases.csv": cols,
               **{f"predictions/{m}.csv": ["case_id", "pred", *f["h"]] for m in f["models"]},
               "reference.csv": ["case_id", "truth"]}
    if not isinstance(f.get("sha256"), dict) or set(f["sha256"]) != set(schemas):
        raise ValueError("facts.toml sha256 must cover exactly the declared files")
    tables = {}
    for name, fields in schemas.items():
        blob = read(name)
        if digest(blob) != f["sha256"][name]:
            raise ValueError(f"{name} SHA-256 mismatch, no trusted row can be identified")
        table_rows = parse(blob, fields, name)
        if name == "cases.csv":
            for i, r in enumerate(table_rows.values(), 2):
                if r["group"] not in f["groups"]:
                    raise ValueError(f"{name} row {i} column group: undeclared")
                if r["split"] not in ("build", "certify", "test", "train"):
                    raise ValueError(f"{name} row {i} column split: unknown or protected")
        else:
            for i, key in enumerate(table_rows, 2):
                if key not in tables["cases.csv"]:
                    raise ValueError(f"{name} row {i} column case_id: unknown ID")
            if table_rows.keys() != tables["cases.csv"].keys():
                raise ValueError(f"{name} row {len(table_rows)+2} column case_id: missing ID")
        tables[name] = table_rows
    rows = [r | tables[f"predictions/{model}.csv"][k] for k, r in tables["cases.csv"].items()
            if r["split"] == "train" or regime in ("all", r["group"])]
    ntrain = sum(r["split"] == "train" for r in rows)
    if (f["h"] and not ntrain) or ntrain > f["training_runs"]:
        raise ValueError("h_ features require train rows consistent with training_runs")
    if not any(r["split"] != "train" for r in rows):
        raise ValueError("empty sweep")
    return rows, {r["case_id"]: tables["reference.csv"][r["case_id"]]["truth"] for r in rows}, f, {
        "facts.toml": pin, **f["sha256"]}
