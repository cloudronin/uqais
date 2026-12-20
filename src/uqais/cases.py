"""The case table (refactor step R3 of docs/shared-split-spec.md): one row per case, one set of columns.

Every source's adapter returns the cases of its split universe with the same core columns:

    case_id, source, part, stratum, <inputs...>, qoi_predicted, guard_<name>..., qoi_reference

`part` and `stratum` come from the shared split (uqais.splits), never from the adapter. qoi_reference
is the answer. `write` keeps kept-back answers out of cases.csv: they go to kept_back_answers.csv,
which only uqais.splits.score reads. Any other read of a test or holdout answer is a touch
(uqais.splits.log_touch).

What the qoi columns hold, and in which unit, is the source's domain file (studies/domains/<source>.json,
read by uqais.domain): `rows` converts the adapter's raw values into that unit and renames each hidden
variable to hidden_<name>; `write` puts hidden columns in hidden.csv, never in cases.csv.

Adapters exist for the sources with data in this repository: the pipe (PhysMAP's Gaussian process on
NACA TN-1451) and DrivAerML (our DoMINO full run). The cold plate, SuperWing, CarBench and the race
car raise DataNotAvailable until the session that downloads or runs them adds their adapter.
"""
import csv
import hashlib
import json
from pathlib import Path

from . import domain, splits

CORE = ("case_id", "source", "part", "stratum")
ANSWER = "qoi_reference"
PREDICTED = "qoi_predicted"
ROOT = splits.ROOT

#: Files an adapter reads, pinned by SHA-256. A mismatch stops the adapter.
PINS = {
    "pipe": {"examples/model-error/entrance/receipts.jsonl":
             "52c34627cb7d66cfad5674b4f784ff36182c0c3ede0a8253b9afa5af44719b95"},
    "drivaerml": {"studies/drivaerml/fullrun-results/per_car.csv":
                  "0cd6fef12d61576aded73fe269b91b0ed0252e563693f8865ce4bf793f8f2d51"},
}


class DataNotAvailable(RuntimeError):
    """The source's case data is not in this repository yet."""


def _pinned(source, rel):
    path = ROOT / rel
    want = PINS[source][rel]
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want:
        raise splits.SplitError(f"{rel}: SHA-256 {got} is not the pinned {want}")
    return path


def _pipe():
    from physmap import DetectorKind
    from physmap import uqais_runner as runner
    from physmap import uqais_validation as v
    import numpy as np
    import warnings

    rows = {r["row_id"]: r for r in v.rows() if r["x_over_D"] < v.X_OVER_D_CUTOFF}
    receipts = {}
    for line in _pinned("pipe", "examples/model-error/entrance/receipts.jsonl").read_text().splitlines():
        native = json.loads(line)["native"]
        receipts[native["row_id"]] = native
    ids = sorted(rows)
    guard, columns = runner._guardrail()
    X = np.array([[rows[i]["Re"], rows[i]["Pr"], rows[i]["x_over_D"]] for i in ids])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fired = [bool(a.signals[DetectorKind.CLOSURE_VALIDITY].fired) for a in guard.assess(X, columns=columns)]
    out = []
    for i, flag in zip(ids, fired):
        r, rec = rows[i], receipts[i]
        out.append({"case_id": f"row_{i}", "Re": r["Re"], "Pr": r["Pr"], "x_over_D": r["x_over_D"],
                    PREDICTED: rec["nu_predicted"], "guard_closure_fired": int(flag),
                    "guard_predicted_std": rec["nu_predicted_std"], ANSWER: r["nu_measured"]})
    return out


def _drivaerml():
    out = []
    with _pinned("drivaerml", "studies/drivaerml/fullrun-results/per_car.csv").open() as f:
        for r in csv.DictReader(f):
            out.append({"case_id": r["run"], "outside_parameter_box": int(r["outside_parameter_box"] in ("1", "True", "true")),
                        PREDICTED: float(r["cd_predicted"]), "guard_isolation_score": float(r["isolation_score"]),
                        ANSWER: float(r["cd_reference"])})
    return out


def _not_yet(source, what):
    def adapter():
        raise DataNotAvailable(f"{source}: {what}")
    return adapter


ADAPTERS = {
    "pipe": _pipe,
    "drivaerml": _drivaerml,
    "coldplate": _not_yet("coldplate", "the run data is not downloaded and the quantity of interest is not declared; "
                                       "the session that downloads the Dryad zip adds the adapter"),
    "superwing": _not_yet("superwing", "rule_only until the Dec 21 AeroTransformer session lists the wings"),
    "carbench": _not_yet("carbench", "rule_only until the Dec 21 CarBench check lists the cars"),
    "racecar": _not_yet("racecar", "no race car CFD case has run yet"),
}


def rows(source, root=None, domains=None):
    """The source's case table: every case of its split universe, with part and stratum from the split, and
    the quantity in the unit its domain file declares."""
    if source not in ADAPTERS:
        raise splits.SplitError(f"unknown source {source!r}")
    doc = splits.load_doc(source, root)
    where = {i: p for p in splits.PARTS for i in doc["parts"][p]}
    stratum = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
    settings = domain.load(source, domains)
    got = [domain.express(settings, r) for r in ADAPTERS[source]()]
    ids = [r["case_id"] for r in got]
    if len(ids) != len(set(ids)):
        raise splits.SplitError(f"{source}: the adapter returned a case twice")
    if set(ids) != set(where):
        missing, extra = set(where) - set(ids), set(ids) - set(where)
        raise splits.SplitError(f"{source}: adapter cases differ from the split: {len(missing)} missing, "
                                f"{len(extra)} not in the split")
    out = []
    for r in sorted(got, key=lambda r: splits.natural(r["case_id"])):
        rest = {k: v for k, v in r.items() if k != "case_id"}
        out.append({"case_id": r["case_id"], "source": source, "part": where[r["case_id"]],
                    "stratum": stratum[r["case_id"]], **rest})
    return out


def _write_csv(path, table):
    fields = list(dict.fromkeys(k for r in table for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(table)


def write(source, folder, root=None, domains=None):
    """Write cases.csv (no answer on a kept-back row, no hidden variable), kept_back_answers.csv and, when the
    source has hidden variables, hidden.csv. Returns their SHA-256."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    table = rows(source, root, domains)
    open_rows, answers, hidden = [], [], []
    for r in table:
        r, h = domain.split_hidden(r)
        if h:
            hidden.append(h)
        if r["part"] == "kept_back":
            answers.append({"case_id": r["case_id"], **{k: v for k, v in r.items() if splits.is_answer(k)},
                            PREDICTED: r[PREDICTED]})
            r = {k: v for k, v in r.items() if not splits.is_answer(k)}
        open_rows.append(r)
    _write_csv(folder / "cases.csv", open_rows)
    _write_csv(folder / "kept_back_answers.csv", answers)
    names = ["cases.csv", "kept_back_answers.csv"]
    if hidden:
        _write_csv(folder / "hidden.csv", hidden)
        names.append("hidden.csv")
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in names}


def read(path):
    """Read a cases.csv back, with numbers as numbers."""
    def num(v):
        try:
            return int(v) if v.lstrip("-").isdigit() else float(v)
        except (ValueError, AttributeError):
            return v
    with open(path) as f:
        return [{k: (v if k in CORE else num(v)) for k, v in r.items() if v != ""} for r in csv.DictReader(f)]
