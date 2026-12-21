"""Steps 4 to 7 read each blind run's REMIT straight through: no hand step between step 3 and step 4.

    python -I studies/rq1-throwaway/steps4to7/run_rounds.py ROUND_RESULTS [ROUND_RESULTS ...]

ROUND_RESULTS is a v0.5 round's results folder (the round's `results/` after `uqais-blind round`, or the --out
folder). It holds `remit/<run>.remit.json`, each the owner's part merged with the run's reviewer part. For
each run this script:

1. checks the REMIT with uofa_cli.remit (a REMIT that fails is reported and not run, never fixed);
2. builds the contract with uqais.remit.to_contract, the same function `run.py --forms` uses;
3. runs steps 4 to 7 on the committed cases (cases/<example>.csv) with run.py's own code, both budgets;
4. sets the result beside the hand-typed contract's result for the same example.

Writes ROUND_RESULTS/steps4to7/<run>.json and ROUND_RESULTS/steps4to7/summary.md. No paid API is called.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("steps4to7_run", HERE / "run.py")
RUN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RUN)

from uqais import remit  # noqa: E402  (needs a uofa with uofa_cli.remit)

EXAMPLE = {"rq1-sphere-gp": "sphere", "rq1-airfoil-gp": "airfoil", "rq1-heat-gp": "pipe"}
HAND = {"sphere": "sphere-fluid-known", "airfoil": "airfoil", "pipe": "pipe-wall-known"}
GAPS = [
    ("1 prose edges, validity, held values, formulas", lambda c: f"{len(c['regimes'])} coordinate(s) with edges, "
     f"{len(c['validity'])} with validity, {len(c['groups'])} group formula(s), "
     f"{sum('held_value' in v for v in c['variables'])} held value(s)"),
    ("2 names to data columns", lambda c: ", ".join(f"{v['name']}={v['column']}" for v in c["variables"])),
    ("3 and 8 known at use", lambda c: ", ".join(f"{v['name']}: {v['known_at_use_basis']}" for v in c["variables"])),
    ("4 held match rule", lambda c: ", ".join(f"{v['name']}: {v['held_match']}" for v in c["variables"]
                                               if "held_match" in v) or "none declared"),
    ("5 tolerance", lambda c: f"{c['tolerance']:g} {c['error']} (the owner's)"),
    ("6 solver error", lambda c: "open: not declared" if c["solver_numerical_error"] is None
     else f"{c['solver_numerical_error']:g}"),
    ("7 population", lambda c: f"{len(c['population']['strata'])} strata from REMIT; cases still from draw.py "
                               "(see the population check)"),
]


def population_check(contract, rows):
    """How many cases in the case file each declared stratum matches. Steps 4 to 7 still draw from the
    committed case file, so this checks the file against the owner's declared population; it does not draw."""
    out = []
    for s in contract["population"]["strata"]:
        def hit(r, where=s["where"]):
            for col, d in where.items():
                v = r.get(col)
                if "min" in d and not (isinstance(v, float) and d["min"] <= v <= d["max"]):
                    return False
                if "value" in d and v != d["value"]:
                    return False
                if "values" in d and v not in d["values"]:
                    return False
            return True
        out.append({"stratum": s["name"], "share": s["share"], "cases": sum(hit(r) for r in rows)})
    return out


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def one(form_path, out_dir):
    form = remit.load_form(form_path)
    run_id = form_path.name.removesuffix(".remit.json")
    found = remit.check(form)
    if remit.errors(found):
        return {"run": run_id, "remit_check": "fail", "errors": [f.as_dict() for f in remit.errors(found)]}
    ex = EXAMPLE[form["surrogate"]["id"]]
    contract = remit.to_contract(form, example=ex, contract=run_id,
                                 about=f"Built from {form_path.name} by uqais.remit.to_contract; no hand step.")
    result = RUN.run_contract(contract, out_dir)
    rows = RUN.load_cases(ex)
    hand = json.loads((HERE / "results" / f"{HAND[ex]}.json").read_text())
    return {"run": run_id, "remit_check": "pass", "example": ex, "contract": contract, "result": result,
            "hand": hand, "population": population_check(contract, rows),
            "open": [o["message"] for o in contract["open"]]}


def summary(items):
    L = ["# Steps 4 to 7 on each run's REMIT", "",
         "Written by `run_rounds.py`. Each run's REMIT was checked by uofa_cli.remit and turned into the contract "
         "by uqais.remit.to_contract; nothing was typed by hand between step 3 and step 4. Full calc is the share "
         "of the fresh audit pool sent to the full calculation; lower is cheaper. Hand is the hand-typed contract "
         "for the same example (Dec 20, 2026).", ""]
    L += ["| Run | REMIT | Router reads | Plenty: derived full calc | Plenty: hand | 145: derived full calc | "
          "145: hand | 145: draws certifying a route (of 500) | One-entry (145) |", "|---|---|---|---|---|---|---|---|---|"]
    for it in items:
        if it["remit_check"] != "pass":
            L.append(f"| {it['run']} | FAIL ({len(it['errors'])} errors) | not run | | | | | | |")
            continue
        r, h = it["result"], it["hand"]
        reads = "; ".join(f"{n} ({k})" for n, k, _, _ in r["router_reads"]) or "nothing"

        def full(o, b, m="derived"):
            return pct(o["budgets"][b][m]["audit"]["to_full_calculation"])
        L.append(f"| {it['run']} | pass | {reads} | {full(r, 'plenty')} | {full(h, 'plenty')} | "
                 f"{full(r, 'drivaerml')} | {full(h, 'drivaerml')} | "
                 f"{r['drivaerml_spread']['derived']['draws_with_any_route_accepted']} | {full(r, 'drivaerml', 'one_entry')} |")
    L += ["", "## Where each of the eight gaps came from, per run", ""]
    for it in items:
        if it["remit_check"] != "pass":
            L += [f"### {it['run']}: REMIT failed the check, so steps 4 to 7 did not run", ""]
            L += [f"- {e['code']} {e['path']}: {e['message']}" for e in it["errors"]] + [""]
            continue
        c = it["contract"]
        L += [f"### {it['run']} ({it['example']})", ""]
        L += [f"- **{name}:** {fn(c)}" for name, fn in GAPS]
        L += [f"- **router may not read:** " + ("; ".join(f"{n}: {w}" for n, w in it["result"]["router_may_not_read"])
                                                 or "nothing refused")]
        L += [f"- **population check:** " + "; ".join(f"{p['stratum']} ({p['share']:.2f}) matches {p['cases']} cases"
                                                     for p in it["population"])]
        if it["open"]:
            L += [f"- **open:** " + "; ".join(it["open"])]
        L.append("")
    return "\n".join(L) + "\n"


def main(dirs):
    for d in map(Path, dirs):
        forms = sorted((d / "remit").glob("*.remit.json"))
        if not forms:
            print(f"{d}: no remit/*.remit.json; is this a v0.5 round's results folder?")
            continue
        out_dir = d / "steps4to7"
        out_dir.mkdir(exist_ok=True)
        items = []
        for f in forms:
            print("steps 4 to 7 on", f.name, flush=True)
            items.append(one(f, out_dir))
        (out_dir / "summary.md").write_text(summary(items))
        print(f"wrote {out_dir / 'summary.md'}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
