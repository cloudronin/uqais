"""The hand-fix stage between a v0.5 round and steps 4 to 7: a fixed copy of each run's REMIT, and a log of
every fix.

    python -I studies/rq1-throwaway/steps4to7/fix_remit.py draft ROUND_RESULTS [ROUND_RESULTS ...]
    python -I studies/rq1-throwaway/steps4to7/fix_remit.py apply ROUND_RESULTS [ROUND_RESULTS ...]

The owner's call (Dec 21, 2026): "it's ok to fix by hand what the agent gets wrong so we can proceed with the
rest of the steps, proving the steps is more important". So a run's REMIT can reach steps 4 to 7 two ways:
raw, exactly as the harness wrote it (that is the agent-path result, and this script never changes it), and
fixed, a copy with logged hand fixes. The number of fixes per example is the human-effort number.

draft  For each run, takes the raw REMIT (ROUND_RESULTS/remit/<run>.remit.json; if the harness wrote none,
       the run's last submit_answer from runs/<run>.jsonl, merged with the round's owner part), writes it to
       fixes/<run>.raw.json, and writes fixes/<run>.candidates.json: the REMIT check's findings, and every
       reviewer field where the run differs from the Dec 20 reference REMIT (forms/<example>.remit.json, which
       reproduces the Dec 20 hand contract). A candidate is not a fix. A person decides which candidates are
       wrong and copies those into fixes/<run>.fixes.json, each with its source.
apply  For each fixes/<run>.fixes.json, checks that every fix's agent value is what the raw REMIT holds at
       that path (so the log cannot misstate what the agent wrote), applies the fixes to a copy, writes
       fixes/<run>.remit.json, and runs the REMIT check on it. Writes fixes/log.md: every fix, and the count
       per run and per example. A run with no fixes file gets none, so its fixed copy is its raw REMIT.

A fix may touch only the reviewer's part (range.inputs, range.validity, edges, missing, tolerance.proposed):
the owner's part is the owner's, filled ahead of the run.

fixes/<run>.fixes.json:
    {"run": "S5H-2", "fixes": [
      {"path": "range/validity[coordinate=Re]/max", "op": "set", "agent": 200000, "fixed": 165000,
       "source": "Dec 20 hand contract (forms/sphere.remit.json)", "why": "computed from the training grid"}]}

A path is "/"-separated keys; a list element is picked by [field=value] (or a number, its index). op is set
(default), add (append "fixed" to the list at path; agent is null) or remove (drop the element; fixed is null).
No paid API is called.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

from uqais import remit

HERE = Path(__file__).resolve().parent
EXAMPLE = {"rq1-sphere-gp": "sphere", "rq1-airfoil-gp": "airfoil", "rq1-heat-gp": "pipe",
           "drivaerml-domino": "drivaerml"}
REPO = HERE.parents[2]
# The reference each run is diffed against: the worked examples' Dec 20 forms, and for DrivAerML the dry-run
# reference that studies/drivaerml/remit-v05/build_cases.py writes (a reading, not a key).
REFERENCE = {ex: HERE / "forms" / f"{ex}.remit.json" for ex in ("sphere", "airfoil", "pipe")}
REFERENCE["drivaerml"] = REPO / "studies" / "drivaerml" / "remit-v05" / "reference.remit.json"
REVIEWER_ROOTS = ("range/inputs", "range/validity", "edges", "missing", "tolerance/proposed")
PROSE = {"why", "label"}
KEYS = {"range/inputs": "name", "range/validity": "coordinate", "edges/groups": "name",
        "edges/regimeEdges": "coordinate+value", "missing/variables": "name"}
_SEL = re.compile(r"^\[(\w+=[^\]]*)\]$")


class FixError(ValueError):
    pass


# ---------------------------------------------------------------- paths


def _parse(path):
    out = re.findall(r"\[[^\]]*\]|[^/\[\]]+", path)
    if not out or "".join(out).replace("/", "") != path.replace("/", ""):
        raise FixError(f"bad path {path!r}")
    return out


def _value(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _step(node, seg, path):
    sel = _SEL.match(seg)
    if sel:
        if not isinstance(node, list):
            raise FixError(f"{path}: {seg} picks from a list, found {type(node).__name__}")
        want = {}
        for pair in sel.group(1).split(","):
            field, _, val = pair.partition("=")
            want[field.strip()] = _value(val.strip())
        hits = [i for i, e in enumerate(node) if isinstance(e, dict) and all(e.get(f) == v for f, v in want.items())]
        if len(hits) != 1:
            raise FixError(f"{path}: {seg} matches {len(hits)} elements, not 1")
        return hits[0]
    if isinstance(node, list):
        if not seg.lstrip("-").isdigit():
            raise FixError(f"{path}: {seg!r} is not an index")
        return int(seg)
    if not isinstance(node, dict):
        raise FixError(f"{path}: cannot take {seg!r} of {type(node).__name__}")
    return seg


def get(form, path):
    node = form
    for seg in _parse(path):
        key = _step(node, seg, path)
        try:
            node = node[key]
        except (KeyError, IndexError):
            raise FixError(f"{path}: nothing at {seg!r}") from None
    return node


_MISSING = object()


def get_or_missing(form, path):
    try:
        return get(form, path)
    except FixError:
        return _MISSING


def apply_one(form, fix):
    path, op = fix["path"], fix.get("op", "set")
    if not any(path.strip("/").startswith(r) for r in REVIEWER_ROOTS):
        raise FixError(f"{path}: outside the reviewer's part ({', '.join(REVIEWER_ROOTS)})")
    segs = _parse(path)
    parent = form
    for seg in segs[:-1]:
        key = _step(parent, seg, path)
        if isinstance(parent, dict) and key not in parent and op in ("set", "add"):
            parent[key] = {}
        parent = parent[key]
    last = segs[-1]
    if op == "add":
        if fix.get("agent") is not None:
            raise FixError(f"{path}: an add records agent as null")
        target = parent.setdefault(last, []) if isinstance(parent, dict) else parent[_step(parent, last, path)]
        if not isinstance(target, list):
            raise FixError(f"{path}: add needs a list")
        target.append(copy.deepcopy(fix["fixed"]))
        return
    key = _step(parent, last, path)
    if op == "remove":
        if fix.get("fixed") is not None:
            raise FixError(f"{path}: a remove records fixed as null")
        if parent[key] != fix["agent"]:
            raise FixError(f"{path}: the raw REMIT does not hold the logged agent value here")
        del parent[key]
        return
    if op != "set":
        raise FixError(f"{path}: unknown op {op!r}")
    have = parent[key] if (isinstance(parent, list) or key in parent) else None
    if have != fix["agent"]:
        raise FixError(f"{path}: the raw REMIT holds {json.dumps(have)}, the log says agent "
                       f"{json.dumps(fix['agent'])}")
    parent[key] = copy.deepcopy(fix["fixed"])


def apply_fixes(raw, fixes):
    form = copy.deepcopy(raw)
    for i, fix in enumerate(fixes, 1):
        for k in ("path", "source"):
            if not fix.get(k):
                raise FixError(f"fix {i}: no {k}")
        apply_one(form, fix)
    return form


# ---------------------------------------------------------------- raw REMIT


def round_dir_of(results):
    return Path(results).resolve().parent


def last_submission(log_path):
    last = None
    for line in Path(log_path).read_text().splitlines():
        rec = json.loads(line)
        if rec.get("kind") == "tool_call" and rec.get("name") == "submit_answer":
            last = rec.get("input")
    return last


def raw_form(results, run_id):
    """(form, where): the harness's REMIT for the run, or its last submission merged with the owner's part."""
    results = Path(results)
    p = results / "remit" / f"{run_id}.remit.json"
    if p.exists():
        return json.loads(p.read_text()), f"remit/{p.name} (as the harness wrote it)"
    sub = last_submission(results / "runs" / f"{run_id}.jsonl")
    if sub is None or not isinstance(sub.get("remit"), dict):
        return None, "no submit_answer with a remit object in the run's log"
    rd = round_dir_of(results)
    prereg = json.loads((rd / "prereg.json").read_text())
    owner = json.loads((rd / prereg["files"]["remit_owner"]["path"]).read_text())
    reviewer = {k: v for k, v in sub["remit"].items() if isinstance(v, dict) or k == "proposedTolerance"}
    try:
        form = remit.merge(owner, reviewer, {"kind": "agent", "name": prereg["run"]["model"],
                                             "version": prereg["protocol_version"], "run": run_id})
    except Exception as e:  # noqa: BLE001  the reviewer part was malformed; keep what merges
        raise FixError(f"{run_id}: the last submission does not merge with the owner's part ({e})") from e
    return form, f"runs/{run_id}.jsonl, last submit_answer, merged with the owner's part (the harness wrote no REMIT)"


def run_ids(results):
    results = Path(results)
    ids = {p.name.removesuffix(".remit.json") for p in (results / "remit").glob("*.remit.json")}
    ids |= {p.stem for p in (results / "runs").glob("*.jsonl")}
    return sorted(ids)


# ---------------------------------------------------------------- candidates


def _sel(v):
    return v if isinstance(v, str) else json.dumps(v)


def _key(section, e):
    k = KEYS.get(section)
    if not isinstance(e, dict):
        return None, None
    if k == "coordinate+value":
        return f"[coordinate={_sel(e.get('coordinate'))},value={_sel(e.get('value'))}]", None
    if k and k in e:
        return f"[{k}={_sel(e[k])}]", None
    return None, None


def _diff(a, b, path, out, section=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in PROSE:
                continue
            sub = f"{section}/{k}".strip("/")
            p = f"{path}/{k}".strip("/")
            if k not in a:
                out.append({"path": p, "op": "set", "agent": None, "reference": b[k]})
            elif k not in b:
                out.append({"path": p, "op": "set", "agent": a[k], "reference": None})
            else:
                _diff(a[k], b[k], p, out, sub)
        return
    if isinstance(a, list) and isinstance(b, list) and section in KEYS:
        ka = {}
        for e in a:
            sel, val = _key(section, e)
            ka.setdefault(sel, []).append(e)
        kb = {}
        for e in b:
            sel, val = _key(section, e)
            kb.setdefault(sel, []).append(e)
        for sel in sorted(set(ka) | set(kb), key=str):
            ea, eb = ka.get(sel, []), kb.get(sel, [])
            if len(ea) == 1 and len(eb) == 1 and sel is not None:
                _diff(ea[0], eb[0], f"{path}{sel}", out, section + "/*")
            elif not eb:
                for e in ea:
                    out.append({"path": f"{path}{sel}", "op": "remove", "agent": e, "reference": None})
            elif not ea:
                for e in eb:
                    out.append({"path": path, "op": "add", "agent": None, "reference": e})
            else:
                out.append({"path": f"{path}{sel}", "op": "note", "agent": ea, "reference": eb})
        return
    if _strip(a) != _strip(b):
        out.append({"path": path, "op": "set", "agent": a, "reference": b})


def _strip(x):
    if isinstance(x, dict):
        return {k: _strip(v) for k, v in x.items() if k not in PROSE}
    if isinstance(x, list):
        return [_strip(v) for v in x]
    return x


def candidates(raw, reference):
    out = []
    for root in ("range/inputs", "range/validity", "edges", "missing"):
        a, b = get_or_missing(raw, root), get_or_missing(reference, root)
        a = None if a is _MISSING else a
        b = None if b is _MISSING else b
        if a is None or b is None:
            if a != b:
                out.append({"path": root, "op": "set", "agent": a, "reference": b})
            continue
        _diff(a, b, root, out, root if root in KEYS else root.split("/")[0])
    return out


# ---------------------------------------------------------------- commands


def draft(results):
    results = Path(results)
    fx = results / "fixes"
    fx.mkdir(exist_ok=True)
    for run_id in run_ids(results):
        try:
            raw, where = raw_form(results, run_id)
        except FixError as e:
            raw, where = None, str(e)
        if raw is None:
            (fx / f"{run_id}.candidates.json").write_text(json.dumps(
                {"run": run_id, "raw": where, "note": "no REMIT to start from; a fixed copy must be built from the "
                 "owner's part and the reference, and every reviewer field counts as a fix"}, indent=1) + "\n")
            print(f"{run_id}: {where}")
            continue
        (fx / f"{run_id}.raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
        ex = EXAMPLE[raw["surrogate"]["id"]]
        ref = json.loads(REFERENCE[ex].read_text())
        found = [f.as_dict() for f in remit.check(raw)]
        cands = candidates(raw, ref)
        (fx / f"{run_id}.candidates.json").write_text(json.dumps(
            {"run": run_id, "example": ex, "raw": where,
             "check": {"passed": not any(f["severity"] == "error" for f in found), "findings": found},
             "reference": (f"forms/{ex}.remit.json (reproduces the Dec 20 hand contract)" if ex != "drivaerml" else
                           "studies/drivaerml/remit-v05/reference.remit.json (the dry-run reference, a reading)"),
             "differences": cands}, indent=1, ensure_ascii=False) + "\n")
        n_err = sum(f["severity"] == "error" for f in found)
        print(f"{run_id} ({ex}): check {'pass' if not n_err else f'FAIL, {n_err} errors'}; "
              f"{len(cands)} difference(s) from the reference")


def apply(results):
    results = Path(results)
    fx = results / "fixes"
    fx.mkdir(exist_ok=True)
    rows, per_run = [], []
    for run_id in run_ids(results):
        raw_path = fx / f"{run_id}.raw.json"
        if raw_path.exists():
            raw, where = json.loads(raw_path.read_text()), "fixes/" + raw_path.name
        else:
            raw, where = raw_form(results, run_id)
        log_path = fx / f"{run_id}.fixes.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {"run": run_id, "fixes": []}
        if log.get("base") == "reference" or raw is None:
            # the run gave nothing usable: the fixed copy starts from the owner's part, and every reviewer
            # field it holds is a fix (each listed in the log with agent null)
            rd = round_dir_of(results)
            prereg = json.loads((rd / "prereg.json").read_text())
            owner = json.loads((rd / prereg["files"]["remit_owner"]["path"]).read_text())
            raw = remit.merge(owner, {"range": {"inputs": [], "validity": []}, "edges": {"groups": [], "regimeEdges": []},
                                      "missing": {"variables": []}},
                              {"kind": "agent", "name": prereg["run"]["model"], "version": prereg["protocol_version"],
                               "run": run_id})
            where = "the owner's part only: the run gave no usable REMIT"
        fixed = apply_fixes(raw, log["fixes"])
        found = [f.as_dict() for f in remit.check(fixed)]
        errs = [f for f in found if f["severity"] == "error"]
        (fx / f"{run_id}.remit.json").write_text(json.dumps(fixed, indent=1, ensure_ascii=False) + "\n")
        ex = EXAMPLE[fixed["surrogate"]["id"]]
        per_run.append({"run": run_id, "example": ex, "fixes": len(log["fixes"]), "base": where,
                        "fixed_check": "pass" if not errs else "FAIL", "errors": errs})
        for f in log["fixes"]:
            rows.append((run_id, f))
        print(f"{run_id} ({ex}): {len(log['fixes'])} fix(es); fixed REMIT check "
              f"{'pass' if not errs else 'FAIL: ' + '; '.join(e['code'] + ' ' + e['path'] for e in errs)}")
    (fx / "log.md").write_text(log_md(per_run, rows))
    (fx / "counts.json").write_text(json.dumps(per_run, indent=1) + "\n")
    return per_run


def _short(v):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= 80 else s[:77] + "..."


def log_md(per_run, rows):
    L = ["# Hand fixes on the runs' REMIT", "",
         "Owner's call, Dec 21, 2026: fix by hand what the agent gets wrong, so steps 4 to 7 can run; the raw "
         "REMIT in remit/ is unchanged. Each fix names its source. The count is the human-effort number.", "",
         "| Run | Example | Fixes | Fixed REMIT check | Started from |", "|---|---|---|---|---|"]
    for r in per_run:
        L.append(f"| {r['run']} | {r['example']} | {r['fixes']} | {r['fixed_check']} | {r['base']} |")
    by_ex = {}
    for r in per_run:
        by_ex.setdefault(r["example"], []).append(r["fixes"])
    L += ["", "| Example | Runs | Fixes, total | Fixes per run (median) | Runs needing none |", "|---|---|---|---|---|"]
    for ex, n in by_ex.items():
        s = sorted(n)
        L.append(f"| {ex} | {len(n)} | {sum(n)} | {s[len(s) // 2]} | {sum(x == 0 for x in n)} |")
    L += ["", "## Every fix", "", "| Run | Field | Op | Agent value | Fixed value | Source | Why |", "|---|---|---|---|---|---|---|"]
    for run_id, f in rows:
        L.append(f"| {run_id} | `{f['path']}` | {f.get('op', 'set')} | {_short(f.get('agent'))} | "
                 f"{_short(f.get('fixed'))} | {f['source']} | {f.get('why', '')} |")
    return "\n".join(L) + "\n"


def main(argv):
    if len(argv) < 2 or argv[0] not in ("draft", "apply"):
        sys.exit(__doc__)
    for d in argv[1:]:
        (draft if argv[0] == "draft" else apply)(d)


if __name__ == "__main__":
    main(sys.argv[1:])
