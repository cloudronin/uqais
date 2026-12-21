"""Tables for v0.6 (keep the one-entry table as a candidate) beside v0.5, from saved outputs only.

    python -I studies/rq1-throwaway/steps4to7/compare_v06.py [--out FILE]

Run first, for each rule (fill-in, table-first, keep-cheaper):
    run_rounds.py <each v0.5 round's results folder> --selection RULE
    studies/drivaerml/remit-v05/steps4to7.py studies/drivaerml/remit-v05/round/results --selection RULE

Reads each round's steps4to7/ (v0.5, committed) and steps4to7-<version>/ (v0.6) outputs, the fixed REMIT of each
run (all 15 worked-example runs and all 5 DrivAerML runs were fixed or needed no fix, so this is the copy the v0.5
verdict used), and writes the comparison tables (default: blind-runs/v0.6-tables.md). No step is rerun here.

Terms. "Full calc" is the share of cases sent to the full calculation (lower is cheaper). "Table at 95%" is the
v0.5 one-entry table (one route, 29 bound cases). "Table candidate" is the same table inside v0.6, bounded at
97.5% (36 bound cases) because the miss chance is split. "Judged" cases are the bound cases the choice was made
on. Worked examples: new cases are the audit pool (fresh cases the method never saw). DrivAerML: new cars are
the 85 build and kept-back cars of each cut (the cost over all 145 is reported too).
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BLIND = REPO / "studies" / "rq1-throwaway" / "blind-runs"
DRIV = REPO / "studies" / "drivaerml" / "remit-v05" / "round" / "results"
RULES = {"fill-in": "v0.6", "table-first": "v0.6-table-first", "keep-cheaper": "v0.6-keep-cheaper"}
EXAMPLES = {"sphere": "S5H", "airfoil": "A5H", "pipe": "P5H"}


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def load_example(ex, folder):
    d = BLIND / f"v0.5-{ex}-held" / "results" / folder / "fixed"
    return {p.name.split("-fixed")[0]: json.loads(p.read_text()) for p in sorted(d.glob("*-fixed.json"))}


def worked():
    L = []
    for budget, label in (("drivaerml", "145 cases (DrivAerML size)"), ("plenty", "plenty (1,450 cases)")):
        L += [f"### Worked examples, budget {label}", "",
              "Median over the example's 5 runs of the audit share sent to the full calculation.", "",
              "| Example | v0.5 | Fill-in | Table-first | Keep-cheaper | Table at 95% | Table candidate (97.5%) | "
              "v0.5 bounded routes, total | Fill-in derived routes bounded | Routes unbounded with 29 or more bound cases (fill-in) | "
              "Fill-in worse than table at 95% (runs) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for ex in EXAMPLES:
            old = load_example(ex, "steps4to7")
            new = {r: load_example(ex, f"steps4to7-{v}") for r, v in RULES.items()}
            g = lambda o, m="derived": med(x["budgets"][budget][m]["audit"]["to_full_calculation"] for x in o.values())  # noqa: E731
            fi = new["fill-in"]
            sel = [x["budgets"][budget]["derived"]["selection"] for x in fi.values()]
            tcand = med(s["table"]["audit_to_full_calculation"] for s in sel)
            old_acc = sum(len(x["budgets"][budget]["derived"]["accepted"]) for x in old.values())
            new_acc = sum(len(s["derived"]["accepted"]) for s in sel)
            unb = sum(s["derived"]["unbounded_with_29_or_more"] for s in sel)
            worse = sum(x["budgets"][budget]["derived"]["audit"]["to_full_calculation"]
                        > x["budgets"][budget]["one_entry"]["audit"]["to_full_calculation"] for x in fi.values())
            L.append(f"| {ex} | {pct(g(old))} | {pct(g(fi))} | {pct(g(new['table-first']))} | "
                     f"{pct(g(new['keep-cheaper']))} | {pct(g(old, 'one_entry'))} | {pct(tcand)} | {old_acc} | {new_acc} | "
                     f"{unb} | {worse} of {len(fi)} |")
        L.append("")
    L += ["### Worked examples, 500 re-cuts at 145 cases per run (2,500 per example)", "",
          "Counts of cuts. Judged: the kept router sent more bound cases to the full calculation than the table "
          "candidate (0 by construction). Audit: the fresh pool.", "",
          "| Example | Rule | Kept the table (inside) | Judged worse than table candidate | Kept-back worse than table candidate | "
          "Audit worse than table candidate | Audit worse than table at 95% | Audit better than table at 95% |",
          "|---|---|---|---|---|---|---|---|"]
    for ex in EXAMPLES:
        for rule, v in RULES.items():
            runs = load_example(ex, f"steps4to7-{v}")
            t = {}
            for x in runs.values():
                for k, n in x["never_worse"].items():
                    t[k] = t.get(k, 0) + n
            L.append(f"| {ex} | {rule} | {t['chose_table']} of {t['draws']} | {t['judged_worse_than_table_candidate']} | "
                     f"{t['kept_back_worse_than_table_candidate']} | {t['audit_worse_than_table_candidate']} | "
                     f"{t['audit_worse_than_one_entry_at_95']} | {t['audit_better_than_one_entry_at_95']} |")
    return L + [""]


def driv_load(folder):
    d = DRIV / folder / "fixed"
    return {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("*.json"))}


def drivaerml():
    old = driv_load("steps4to7")
    new = {r: driv_load(f"steps4to7-{v}") for r, v in RULES.items()}
    L = ["### DrivAerML, split v1 (145 held-out cars), median over the 5 runs", "",
         "Share of all 145 cars sent to the full CFD, at the owner's 10 counts and across the sweep.", "",
         "| Tolerance (drag counts) | v0.5 | Fill-in | Table-first | Keep-cheaper | Table at 95% | Table candidate (97.5%) |",
         "|---|---|---|---|---|---|---|"]
    for key, counts in (("0.005", 5), ("0.01", 10), ("0.02", 20), ("0.03", 30)):
        g = lambda o, m="derived": med(x["sweep"][key][m] for x in o.values())  # noqa: E731
        tc = med(x["sweep_selection"][key]["table_candidate_to_full_cfd_145"] for x in new["fill-in"].values())
        L.append(f"| {counts} | {pct(g(old))} | {pct(g(new['fill-in']))} | {pct(g(new['table-first']))} | "
                 f"{pct(g(new['keep-cheaper']))} | {pct(g(old, 'one_entry'))} | {pct(tc)} |")
    L += ["", "### DrivAerML, 500 re-cuts of the same 145 cars per run (2,500 per rule and tolerance)", "",
          "New cars: the 85 build and kept-back cars of each cut. Judged worse is 0 by construction.", "",
          "| Tolerance | Rule | Kept the table (inside) | Judged worse than table candidate | New cars worse than table candidate | "
          "All 145 worse than table at 95% | All 145 better than table at 95% |", "|---|---|---|---|---|---|---|"]
    for key, counts in (("0.005", 5), ("0.01", 10), ("0.02", 20), ("0.03", 30)):
        for rule in RULES:
            t = {}
            for x in new[rule].values():
                w = x["sweep_never_worse"][key]
                for k, n in w.items():
                    if not isinstance(n, list):
                        t[k] = t.get(k, 0) + n
            L.append(f"| {counts} | {rule} | {t['chose_table']} of {t['cuts']} | {t['judged_worse_than_table_candidate']} | "
                     f"{t['outside_judged_worse_than_table_candidate']} | {t['all_145_worse_than_one_entry_at_95']} | "
                     f"{t['all_145_better_than_one_entry_at_95']} |")
    return L + [""]


def main(argv):
    out = BLIND / "v0.6-tables.md"
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
    text = "\n".join(["# v0.6 beside v0.5: tables", "", "Written by `steps4to7/compare_v06.py` from saved outputs. "
                      "See its docstring for the terms.", ""] + worked() + drivaerml())
    out.write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
