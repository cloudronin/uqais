"""The freeze record (refactor step R9 of docs/shared-split-spec.md): studies/splits/freeze.json.

One versioned record of what is frozen on Jan 30: the procedure, the bound rule chosen on dev and its
assumptions, the comparator code, budgets, seeds, sampling and analysis rules, R and T, the signed use, and
a blank result table (tracker row 290; the race car experiment design). The race car check-shape generator
refuses to run until this file exists (uqais.splits.require_freeze), and the search harness refuses to run
once it does.

The writer refuses:
- before 2027-01-30 by the machine's clock,
- when freeze.json already exists (the holdout runs once; a change after it needs a new holdout),
- a freeze commit that is not a full 40-digit commit in this repository,
- a record missing any required field, R outside 1 to 2, more primary routes than R, T not positive,
  a bound rule uqais.route_bound does not know, or a comparator in uqais.methods.METHODS neither listed nor
  marked omitted with a reason,
- a T or signed use whose unit differs from the holdout's domain file (studies/domains/<holdout>.json) at the
  freeze commit, or a T that differs from that file's primary tier when it declares one.
Files named in the record (the procedure, each comparator) and the holdout's domain file are pinned by their
SHA-256 at the freeze commit.

    python -m uqais.freeze write --record record.json --commit <40-digit sha>
    python -m uqais.freeze check
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from . import domain, route_bound, splits

VERSION = "freeze-v1"
REQUIRED = ("procedure", "bound_rule", "comparators", "budgets", "seeds", "sampling", "analysis", "R",
            "primary_routes", "T", "signed_use")


def _commit_exists(commit):
    try:
        subprocess.run(["git", "-C", str(splits.ROOT), "cat-file", "-e", f"{commit}^{{commit}}"],
                       capture_output=True, check=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def _pin(commit, path):
    data = splits._git_show(commit, path)
    if data is None:
        raise splits.SplitError(f"{path} is not in commit {commit}")
    return {"path": path, "sha256": hashlib.sha256(data).hexdigest()}


def problems(record):
    """What is missing or wrong in a freeze record (before the writer adds the commit and date)."""
    from .methods import METHODS

    out = [f"missing {k}" for k in REQUIRED if k not in record]
    if out:
        return out
    if record["R"] not in (1, 2):
        out.append("R must be 1 or 2 (at most two primary route claims)")
    if not isinstance(record["primary_routes"], list) or len(record["primary_routes"]) > record["R"]:
        out.append("primary_routes must be a list of at most R names")
    t = record["T"]
    if not isinstance(t, dict) or not isinstance(t.get("value"), (int, float)) or not t["value"] > 0 or not t.get("unit"):
        out.append("T must be {\"value\": a positive number, \"unit\": ...}")
    b = record["bound_rule"]
    if b.get("rule") not in route_bound.RULES:
        out.append(f"bound_rule.rule must be one of {route_bound.RULES}")
    if not str(b.get("assumptions", "")).strip():
        out.append("bound_rule.assumptions must say what the rule assumes")
    named = {c.get("name") for c in record["comparators"]}
    omitted = record.get("omitted_comparators", {})
    for m in METHODS:
        if m not in named and not str(omitted.get(m, "")).strip():
            out.append(f"comparator {m} is neither listed nor omitted with a reason")
    for c in record["comparators"]:
        if not c.get("name") or not c.get("path"):
            out.append("each comparator needs a name and the path of its code")
    if not record["procedure"].get("path"):
        out.append("procedure needs the path of its code")
    for k in ("budgets", "seeds", "sampling", "analysis"):
        if not isinstance(record[k], dict) or not record[k]:
            out.append(f"{k} must be a non-empty object")
    s = record["signed_use"]
    if not all(str(s.get(k, "")).strip() for k in ("quantity", "unit", "use", "signed_by", "signed_on")):
        out.append("signed_use needs quantity, unit, use, signed_by and signed_on")
    return out


def blank_table(record):
    """Empty result rows, one per primary route and one per comparator, as the design doc lists them."""
    route = {k: None for k in ("assignment_rule", "build", "calibration", "check", "learned_limit", "successes",
                               "missing_references", "lower_confidence_limit", "threshold", "verdict",
                               "deployment_action")}
    comp = {k: None for k in ("both_to_cfd", "uqais_only", "comparator_only", "neither", "uqais_fallback_rate",
                              "comparator_fallback_rate", "relative_savings", "relative_savings_interval",
                              "accuracy_qualified", "projected_cost", "break_even_volume")}
    return {"routes": [{"route": r, **route} for r in record["primary_routes"]],
            "comparators": [{"comparator": c["name"], **comp} for c in record["comparators"]]}


def holdout_domain(record, commit, root=None):
    """The holdout source's domain file at the freeze commit, pinned, after checking the record's T and
    signed use against it: same unit, and the same T as its primary tier when one is declared."""
    holdouts = sorted(s for s, e in splits.rules(root)["sources"].items() if e.get("role") == "holdout")
    if len(holdouts) != 1:
        raise splits.SplitError(f"expected one holdout source in rules.json, found {holdouts}")
    source = holdouts[0]
    rel = f"{domain.REL}/{source}.json"
    data = splits._git_show(commit, rel)
    if data is None:
        raise splits.SplitError(f"{rel} is not in commit {commit}: the holdout's domain is frozen with the procedure")
    doc = json.loads(data)
    bad = domain.problems(doc)
    if bad:
        raise splits.SplitError(f"{rel} at {commit}: " + "; ".join(bad))
    out = []
    if doc.get("quantity") is None:
        out.append(f"{rel} declares no quantity")
    unit = doc.get("unit")
    if record["T"]["unit"] != unit:
        out.append(f"T is in {record['T']['unit']!r}, but {rel} declares {unit!r}")
    if record["signed_use"]["unit"] != unit:
        out.append(f"the signed use is in {record['signed_use']['unit']!r}, but {rel} declares {unit!r}")
    tier = doc.get("primary_tier")
    if tier and float(record["T"]["value"]) != float(doc["tiers"][tier]):
        out.append(f"T is {record['T']['value']}, but {rel}'s primary tier {tier!r} is {doc['tiers'][tier]}")
    if out:
        raise splits.SplitError("freeze record against the holdout's domain: " + "; ".join(out))
    return {"source": source, "path": rel, "sha256": hashlib.sha256(data).hexdigest(),
            "quantity": doc["quantity"], "unit": unit, "hidden": [h["name"] for h in doc.get("hidden", [])]}


def write(record, commit, root=None, today=None):
    """Write freeze.json. `today` is for tests only; the command line always uses the machine's date."""
    root = Path(root or splits.splits_dir())
    today = today or date.today()
    if today < date.fromisoformat(splits.FREEZE_EARLIEST):
        raise splits.SplitError(f"today is {today}: the freeze is recorded on or after {splits.FREEZE_EARLIEST}")
    path = root / "freeze.json"
    if path.exists():
        raise splits.SplitError(f"{path} exists: the freeze is recorded once; a change needs a new holdout")
    if not re.fullmatch(r"[0-9a-f]{40}", str(commit)) or not _commit_exists(commit):
        raise splits.SplitError(f"{commit!r} is not a full commit in this repository")
    bad = problems(record)
    if bad:
        raise splits.SplitError("freeze record: " + "; ".join(bad))
    held = holdout_domain(record, commit, root)
    manifest = splits.require_pinned(root, out=sys.stderr)
    doc = {"version": VERSION, "date": today.isoformat(), "freeze_commit": commit,
           "split": {"version": splits.VERSION, "manifest_sha256": manifest},
           **record,
           "domain": held,
           "procedure": {**record["procedure"], **_pin(commit, record["procedure"]["path"])},
           "comparators": [{**c, **_pin(commit, c["path"])} for c in record["comparators"]],
           "result_table": blank_table(record)}
    path.write_text(json.dumps(doc, indent=1) + "\n")
    splits.require_freeze(root)
    return doc


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m uqais.freeze", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("write")
    w.add_argument("--record", required=True)
    w.add_argument("--commit", required=True)
    sub.add_parser("check")
    a = p.parse_args(argv)
    if a.cmd == "write":
        doc = write(json.loads(Path(a.record).read_text()), a.commit)
        print(json.dumps({k: doc[k] for k in ("version", "date", "freeze_commit", "split")}))
        return 0
    try:
        f = splits.require_freeze()
    except splits.HoldoutLocked as e:
        print(f"not frozen: {e}")
        return 1
    bad = problems({k: v for k, v in f.items()})
    print("frozen " + f["date"] + " at " + f["freeze_commit"] + ("" if not bad else "; PROBLEMS: " + "; ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
