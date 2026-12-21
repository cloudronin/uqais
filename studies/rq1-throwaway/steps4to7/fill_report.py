"""Which fields of each Surrogate REMIT today's declarations can fill, and what a v0.5 round must produce.

    python -I studies/rq1-throwaway/steps4to7/fill_report.py

Reads forms/*.remit.json and forms/sources.json (where each field of each form came from). For each form it
removes every field a code-readable source did not give (anything but the blind runs' variable table and
the owner brief), runs UofA's REMIT check on what is left, and writes forms/fill-report.md. The
check's findings on the stripped form are the fields a v0.5 blind round, or the owner, has to produce.
"""
from __future__ import annotations

import copy
import json
from collections import Counter
from pathlib import Path

from uofa_cli import remit as sd

HERE = Path(__file__).resolve().parent
FORMS = HERE / "forms"
READABLE = {"run-table", "owner-brief"}   # sources code reads today with no hand step
ORDER = ["run-table", "owner-brief", "run-prose", "draft-prose", "guess", "not-declared"]
SECTION = {"surrogate": "header", "range": "R Range", "edges": "E Edges", "missing": "M Missing inputs",
           "intendedUse": "I Intended use", "tolerance": "T Tolerance"}


def remove(doc, pointer):
    parts = [int(p) if p.isdigit() else p for p in pointer.strip("/").split("/")]
    node = doc
    for p in parts[:-1]:
        try:
            node = node[p]
        except (KeyError, IndexError):
            return False
    last = parts[-1]
    if isinstance(node, dict) and last in node:
        del node[last]
        return True
    return False


def main():
    sources = json.loads((FORMS / "sources.json").read_text())
    cats = sources.pop("_categories")
    L = ["# What today's declarations can fill in REMIT", "",
         "Written by `fill_report.py`. Each REMIT file in `forms/` is complete, so steps 4 to 7 run on it with no "
         "hand step (`run.py --forms`). But most of its fields did not come from a declaration in a form code can "
         "read. `sources.json` records where each field came from:", ""]
    L += [f"- **{c}:** {cats[c]}" for c in ORDER] + [""]
    L += ["| Form | " + " | ".join(ORDER) + " |", "|---|" + "---|" * len(ORDER)]
    for name, src in sources.items():
        n = Counter(src.values())
        L.append(f"| {name} | " + " | ".join(str(n.get(c, 0)) for c in ORDER) + " |")
    L += ["", "Then each REMIT is stripped to the fields code can read today (run-table and owner-brief) and "
          "UofA's check is run on what is left. Each finding is a field a v0.5 round, or the owner, has to "
          "produce before steps 4 to 7 can run with no hand step.", ""]
    for name, src in sources.items():
        form = json.loads((FORMS / f"{name}.remit.json").read_text())
        full = sd.check(form)
        stripped = copy.deepcopy(form)
        gone = [p for p, c in sorted(src.items(), key=lambda kv: (-kv[0].count("/"), kv[0]), reverse=False)
                if c not in READABLE and remove(stripped, p)]
        found = sd.check(stripped)
        L += [f"## {name}", "",
              f"Full REMIT: {len(sd.errors(full))} errors"
              + (", open: " + "; ".join(f.message for f in full if f.severity == sd.OPEN) if any(
                  f.severity == sd.OPEN for f in full) else "") + ".", "",
              f"Stripped to what code reads today ({len(gone)} fields removed): {len(sd.errors(found))} errors.", "",
              "| Section | Field | Source | Finding |", "|---|---|---|---|"]
        by_path = {}
        for f in found:
            by_path.setdefault(f.path, []).append(f.message)
        for p in sorted(gone):
            parent = p.rsplit("/", 1)[0] or "/"
            msgs = by_path.get(p, []) + by_path.get(parent, [])
            hit = next((m for m in msgs if repr(p.rsplit("/", 1)[1]) in m), "")
            L.append(f"| {SECTION[p.split('/')[1]]} | `{p}` | {src[p]} | {hit or 'optional: the check passes without it'} |")
        L.append("")
    (FORMS / "fill-report.md").write_text("\n".join(L) + "\n")
    print((FORMS / "fill-report.md").read_text())


if __name__ == "__main__":
    main()
