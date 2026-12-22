"""Per-source domain settings: the quantity of interest, its unit, a threshold per risk tier, the settings
the surrogate cannot see (hidden variables) and the source's declared guards.

One JSON file per source, domain or vehicle: studies/domains/<source>.json. A new vehicle or domain is a
new file, and no code names its quantity. The files sit outside studies/splits, so editing one never moves
a case and never changes the split's fingerprint.

    {
      "source": "racecar",
      "quantity": "downforce area",   what qoi_predicted and qoi_reference hold; null until declared
      "unit": "m^2",                  the unit every threshold and bound is in
      "raw_unit": "m^2",              the unit the source's adapter reports
      "scale": 1,                     unit = raw_unit x scale
      "tiers": {"screening": 0.1},    a threshold T per risk tier, in `unit`; {} until declared
      "primary_tier": "screening",    which tier the verdict uses; null until it is named
      "hidden": [{"name": "freestream_speed", "unit": "m/s", "note": "..."}],
                                      a hidden entry may also hold "training_value" and "region_values"
      "guards": {"out_of_range": {"column", "at_or_above", "from"} or null, "spread": a column or null},
      "predicted_by": "...",
      "notes": {field: where its value comes from}
    }

A hidden variable changes the answer, but the surrogate does not take it as input. No method may see it
either, or a guard could route on it and the hidden-variable test would mean nothing. So `express` renames
the adapter's raw column to hidden_<name>, uqais.cases.write keeps those columns out of cases.csv (they go
to hidden.csv, for reporting by region), uqais.baselines.features never picks one, and
uqais.methods.write_predictions and uqais.search.evaluate refuse a case that carries one.
"""
import json
import math
import re
from pathlib import Path

from . import splits

DIR = splits.ROOT / "studies" / "domains"
REL = "studies/domains"
HIDDEN_PREFIX = "hidden_"
PREDICTED, ANSWER = "qoi_predicted", "qoi_reference"
FIELDS = ("source", "quantity", "unit", "raw_unit", "scale", "tiers", "primary_tier", "hidden", "guards",
          "predicted_by", "notes")


class DomainError(splits.SplitError):
    """A domain file is missing, malformed, or lacks a value the caller needs."""


def path(source, root=None):
    return Path(root or DIR) / f"{source}.json"


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def problems(doc):
    """What is wrong with one domain file (empty when all is well)."""
    out = []
    unknown = set(doc) - set(FIELDS)
    if unknown:
        out.append(f"unknown fields: {sorted(unknown)}")
    if not isinstance(doc.get("source"), str) or not doc["source"]:
        out.append("source must be a name")
    q = doc.get("quantity")
    if q is not None and (not isinstance(q, str) or not q.strip()):
        out.append("quantity must be text or null")
    if q is not None and not str(doc.get("unit") or "").strip():
        out.append("a declared quantity needs its unit")
    scale = doc.get("scale", 1)
    if not _number(scale) or scale <= 0:
        out.append("scale must be a positive number")
    tiers = doc.get("tiers", {})
    if not isinstance(tiers, dict) or not all(isinstance(k, str) and k and _number(v) and v > 0
                                              for k, v in tiers.items()):
        out.append("tiers must map a tier name to a positive threshold")
        tiers = {}
    if tiers and q is None:
        out.append("thresholds need a declared quantity")
    primary = doc.get("primary_tier")
    if primary is not None and primary not in tiers:
        out.append("primary_tier must name one of the tiers, or be null until it is named")
    if not tiers and primary is not None:
        out.append("primary_tier names a tier, but none is declared")
    hidden = doc.get("hidden", [])
    if not isinstance(hidden, list):
        out.append("hidden must be a list")
        hidden = []
    names = []
    for h in hidden:
        name = h.get("name") if isinstance(h, dict) else None
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
            out.append(f"hidden variable {h!r} needs a column-like name")
            continue
        if name in (PREDICTED, ANSWER, "case_id", "source", "part", "stratum") or splits.is_answer(name):
            out.append(f"hidden variable {name!r} clashes with a case-table column")
        names.append(name)
    if len(names) != len(set(names)):
        out.append("a hidden variable is listed twice")
    guards = doc.get("guards") or {}
    if not isinstance(guards, dict):
        out.append("guards must be an object")
        guards = {}
    oor = guards.get("out_of_range")
    if oor is not None and not (isinstance(oor, dict) and isinstance(oor.get("column"), str)
                                and _number(oor.get("at_or_above")) and str(oor.get("from") or "").strip()):
        out.append("guards.out_of_range needs column, at_or_above and from")
    if guards.get("spread") is not None and not isinstance(guards["spread"], str):
        out.append("guards.spread must be a column name or null")
    for col in [(oor or {}).get("column"), guards.get("spread")]:
        if isinstance(col, str) and col in names:
            out.append(f"guard column {col!r} is a hidden variable")
    return out


def load(source, root=None):
    """The validated domain settings of one source. A variant uses its parent's."""
    p = path(source, root)
    if not p.exists():
        raise DomainError(f"{source}: no domain file at {p}")
    doc = json.loads(p.read_text())
    if doc.get("source") != source:
        raise DomainError(f"{p}: names source {doc.get('source')!r}, not {source!r}")
    bad = problems(doc)
    if bad:
        raise DomainError(f"{p}: " + "; ".join(bad))
    return {"scale": 1, "tiers": {}, "primary_tier": None, "hidden": [], "guards": {}, **doc}


def describe(source, root=None):
    """The fields a result prints beside its numbers."""
    d = load(source, root)
    return {"source": source, "quantity": d["quantity"], "unit": d.get("unit"), "tiers": d["tiers"],
            "primary_tier": d["primary_tier"], "hidden": [h["name"] for h in d["hidden"]]}


def tiers(source, root=None):
    """{tier: T} in the quantity's unit. Refuses a source with none declared."""
    d = load(source, root)
    if not d["tiers"]:
        raise DomainError(f"{source}: no thresholds declared in {REL}/{source}.json; pass them explicitly")
    return dict(d["tiers"])


def primary(source, root=None):
    """(tier name, T) of the primary tier."""
    d = load(source, root)
    if not d["primary_tier"]:
        raise DomainError(f"{source}: no primary tier declared in {REL}/{source}.json; pass it explicitly")
    return d["primary_tier"], d["tiers"][d["primary_tier"]]


def hidden(source, root=None):
    return [h["name"] for h in load(source, root)["hidden"]]


def out_of_range(source, root=None):
    """(column, flagged at or above, where it comes from), or None if the source declares none."""
    o = (load(source, root)["guards"] or {}).get("out_of_range")
    return (o["column"], o["at_or_above"], o["from"]) if o else None


def spread(source, root=None):
    """The column with the surrogate's own error bar, in the quantity's unit, or None."""
    return (load(source, root)["guards"] or {}).get("spread")


def is_hidden(column):
    return column.startswith(HIDDEN_PREFIX)


def express(doc, row):
    """One adapter row in the domain's terms: the quantity (and the spread column) in `unit`, each hidden
    variable renamed hidden_<name>. `doc` is load()'s result."""
    out = dict(row)
    scale = doc.get("scale", 1)
    if scale != 1:
        for col in (PREDICTED, ANSWER, (doc.get("guards") or {}).get("spread")):
            if col and col in out and out[col] not in (None, ""):
                out[col] = float(out[col]) * scale
    for h in doc.get("hidden", []):
        if h["name"] in out:
            out[HIDDEN_PREFIX + h["name"]] = out.pop(h["name"])
    return out


def split_hidden(row):
    """(the row without hidden columns, the hidden columns with case_id) for writing apart."""
    seen = {k: v for k, v in row.items() if not is_hidden(k)}
    kept = {k: v for k, v in row.items() if is_hidden(k)}
    return seen, ({"case_id": row["case_id"], **kept} if kept else None)


def refuse_hidden(cases, what="a case"):
    for c in cases:
        cols = [k for k in c if is_hidden(k)]
        if cols:
            raise DomainError(f"{what} {c.get('case_id')!r} carries hidden variables {cols}: no method may see them")
