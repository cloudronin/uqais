"""Steps 4 to 7 read each blind run's REMIT straight through, raw and hand-fixed, and the v0.5 verdict.

    python -I studies/rq1-throwaway/steps4to7/run_rounds.py ROUND_RESULTS [ROUND_RESULTS ...] [--report FILE]
        [--selection fill-in|table-first|keep-cheaper|derived-only]

--selection picks step 6's rule (run.py): a v0.6 rule (fill-in is the default) writes ROUND_RESULTS/steps4to7-<version>/
and compares with run.py's results-<version>/ hand results; derived-only (v0.5) writes ROUND_RESULTS/steps4to7/
and reproduces the committed v0.5 numbers.

ROUND_RESULTS is a v0.5 round's results folder (the round's `results/` after `uqais-blind round`, or the --out
folder). It holds `remit/<run>.remit.json`, each the owner's part merged with the run's reviewer part, exactly as
the harness wrote it, and, after `fix_remit.py apply`, `fixes/<run>.remit.json`, the hand-fixed copy. For each
run and each of the two (raw, fixed) this script:

1. checks the REMIT with uofa_cli.remit (a REMIT that fails is reported and not run);
2. builds the contract with uqais.remit.to_contract, the same function `run.py --forms` uses;
3. runs steps 4 to 7 on the committed cases (cases/<example>.csv) with run.py's own code, both budgets;
4. sets the result beside the hand-typed contract's result for the same example (Dec 20, 2026).

Writes ROUND_RESULTS/steps4to7/{raw,fixed}/<run>-<kind>.json and ROUND_RESULTS/steps4to7/summary.md. With
--report, also writes the v0.5 write-up (verdict first, by the rule in v0.5-results-template.md) across all the
rounds given. No paid API is called. The raw REMIT is never changed.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("steps4to7_run", HERE / "run.py")
RUN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RUN)

from uqais import remit  # noqa: E402  (needs a uofa with uofa_cli.remit)

EXAMPLE = {"rq1-sphere-gp": "sphere", "rq1-airfoil-gp": "airfoil", "rq1-heat-gp": "pipe"}
BY_PREFIX = {"S": "sphere", "A": "airfoil", "P": "pipe"}
HAND = {"sphere": "sphere-fluid-known", "airfoil": "airfoil", "pipe": "pipe-wall-known"}
ORDER = ["sphere", "airfoil", "pipe"]
# The verdict rule, fixed before any live result (Dec 21, 2026). Labeled guesses, the owner's to change.
PAYOFF_BUDGET = "drivaerml"   # the 145-case budget (DrivAerML's held-out size); "plenty" is reported beside it
PAYOFF_MARGIN = 0.10          # at least 10% fewer audit cases to the full calculation than the one-entry table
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


def full(result, budget, method="derived"):
    return result["budgets"][budget][method]["audit"]["to_full_calculation"]


def one(form_path, out_dir, kind, selection=RUN.DEFAULT_SELECTION):
    run_id = form_path.name.removesuffix(".remit.json")
    form = remit.load_form(form_path)
    found = remit.check(form)
    if remit.errors(found):
        return {"run": run_id, "kind": kind, "remit_check": "fail",
                "errors": [f.as_dict() for f in remit.errors(found)]}
    ex = EXAMPLE[form["surrogate"]["id"]]
    contract = remit.to_contract(form, example=ex, contract=f"{run_id}-{kind}",
                                 about=f"Built from the {kind} {form_path.name} by uqais.remit.to_contract.")
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        result = RUN.run_contract(contract, out_dir, selection)
    except Exception as e:  # noqa: BLE001  a REMIT that passes the check but breaks a step is a finding
        return {"run": run_id, "kind": kind, "remit_check": "pass", "example": ex, "contract": contract,
                "steps_error": f"{type(e).__name__}: {e}"}
    hand = json.loads((HERE / results_folder(selection) / f"{HAND[ex]}.json").read_text())
    return {"run": run_id, "kind": kind, "remit_check": "pass", "example": ex, "contract": contract,
            "result": result, "hand": hand, "population": population_check(contract, RUN.load_cases(ex)),
            "open": [o["message"] for o in contract["open"]]}


def results_folder(selection):
    return "results" if selection == "derived-only" else "results-" + RUN.VERSION[selection]


def ran(it):
    return it is not None and it.get("remit_check") == "pass" and "result" in it


def routes_line(result, budget):
    rs = result["budgets"][budget]["derived"]["routes"]
    acc = [r for r in rs.values() if r["status"] == "accepted"]
    other = [r for r in rs.values() if r["status"] != "accepted"]
    bits = [(f"{len(acc)} bounded (90% bound " + ", ".join(f"{r['bound']:.3g}" for r in acc) + ")") if acc
            else "0 bounded"]
    if other:
        bits.append(f"{len(other)} named unbounded and sent to the full calculation ("
                    + ", ".join(sorted({r['status'] for r in other})) + ")")
    return "; ".join(bits)


def run_folder(d, selection=RUN.DEFAULT_SELECTION):
    d = Path(d)
    raws = {p.name for p in (d / "remit").glob("*.remit.json")} if (d / "remit").exists() else set()
    fixed = {p.name for p in (d / "fixes").glob("*.remit.json")} if (d / "fixes").exists() else set()
    counts_path = d / "fixes" / "counts.json"
    counts = {c["run"]: c["fixes"] for c in json.loads(counts_path.read_text())} if counts_path.exists() else {}
    names = sorted(raws | fixed)
    if not names:
        print(f"{d}: no remit/*.remit.json and no fixes/*.remit.json; is this a v0.5 round's results folder?")
        return []
    out = d / ("steps4to7" if selection == "derived-only" else "steps4to7-" + RUN.VERSION[selection])
    items = []
    for name in names:
        run_id = name.removesuffix(".remit.json")
        print("steps 4 to 7 on", run_id, flush=True)
        raw = one(d / "remit" / name, out / "raw", "raw", selection) if name in raws else \
            {"run": run_id, "kind": "raw", "remit_check": "none", "errors": []}
        fx = one(d / "fixes" / name, out / "fixed", "fixed", selection) if name in fixed else None
        items.append({"run": run_id, "example": BY_PREFIX[run_id[0]], "raw": raw, "fixed": fx,
                      "fixes": counts.get(run_id)})
    out.mkdir(exist_ok=True)
    (out / "summary.md").write_text(summary(items))
    print(f"wrote {out / 'summary.md'}")
    return items


def _cell(it, budget):
    if it is None:
        return "not fixed"
    if it.get("remit_check") == "none":
        return "no REMIT"
    if it["remit_check"] != "pass":
        return f"REMIT failed ({len(it['errors'])} errors)"
    if "steps_error" in it:
        return "a step broke"
    return pct(full(it["result"], budget))


def summary(items):
    L = ["# Steps 4 to 7 on each run's REMIT, raw and hand-fixed", "",
         "Written by `run_rounds.py`. Raw is the REMIT exactly as the harness wrote it (the agent-path result). "
         "Fixed is the copy with the hand fixes logged in `fixes/log.md`. Each was checked by uofa_cli.remit and "
         "turned into the contract by uqais.remit.to_contract. Each number is the share of the fresh audit pool "
         "sent to the full calculation; lower is cheaper. Hand is the Dec 20 hand-typed contract.", "",
         "| Run | Fixes | Raw, plenty | Fixed, plenty | Hand, plenty | Raw, 145 | Fixed, 145 | Hand, 145 | "
         "One-entry, 145 | Draws certifying a route at 145 (of 500) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for it in items:
        ref = it["fixed"] if ran(it["fixed"]) else it["raw"] if ran(it["raw"]) else None
        hand = (lambda b: pct(full(ref["hand"], b))) if ref else (lambda b: "")
        one_e = pct(full(ref["result"], "drivaerml", "one_entry")) if ref else ""
        draws = ref["result"]["drivaerml_spread"]["derived"]["draws_with_any_route_accepted"] if ref else ""
        L.append(f"| {it['run']} | {'' if it['fixes'] is None else it['fixes']} | {_cell(it['raw'], 'plenty')} | "
                 f"{_cell(it['fixed'], 'plenty')} | {hand('plenty')} | {_cell(it['raw'], 'drivaerml')} | "
                 f"{_cell(it['fixed'], 'drivaerml')} | {hand('drivaerml')} | {one_e} | {draws} |")
    L += ["", "## Per run", ""]
    for it in items:
        for kind in ("raw", "fixed"):
            x = it[kind]
            if x is None:
                continue
            L += [f"### {it['run']}, {kind}", ""]
            if x["remit_check"] == "none":
                L += ["- The harness wrote no REMIT for this run.", ""]
                continue
            if x["remit_check"] != "pass":
                L += ["- REMIT failed the check, so steps 4 to 7 did not run:"]
                L += [f"  - {e['code']} {e['path']}: {e['message']}" for e in x["errors"]] + [""]
                continue
            if "steps_error" in x:
                L += [f"- REMIT passed, but a step broke: {x['steps_error']}", ""]
                continue
            c, r = x["contract"], x["result"]
            L += ["- **router reads:** " + ("; ".join(f"{n} ({k})" for n, k, _, _ in r["router_reads"]) or "nothing")]
            L += [f"- **routes, plenty:** {routes_line(r, 'plenty')}", f"- **routes, 145:** {routes_line(r, 'drivaerml')}"]
            L += [f"- **{name}:** {fn(c)}" for name, fn in GAPS]
            L += ["- **router may not read:** " + ("; ".join(f"{n}: {w}" for n, w in r["router_may_not_read"])
                                                    or "nothing refused")]
            L += ["- **population check:** " + "; ".join(f"{p['stratum']} ({p['share']:.2f}) matches {p['cases']} cases"
                                                        for p in x["population"])]
            if x["open"]:
                L += ["- **open:** " + "; ".join(x["open"])]
            L.append("")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- the v0.5 verdict


def verdict(all_items):
    """The rule in v0.5-results-template.md, fixed before any live result.

    Steps hold for an example when every run's REMIT (fixed where fixed, raw otherwise) runs steps 4 to 7.
    Payoff holds for an example when the median routed share at the 145-case budget is at most 90% of the
    one-entry table's share. Steps 6 and 7 bound every accepted route (90% at 95% on kept-back cases) and send
    every other route to the full calculation, so the bounded-or-named condition holds by construction; the
    routes are listed so a reader can see it."""
    per = {}
    for ex in ORDER:
        its = [it for it in all_items if it["example"] == ex]
        if not its:
            per[ex] = {"runs": 0, "steps": False, "payoff": False}
            continue
        use = [it["fixed"] if it["fixed"] is not None else it["raw"] for it in its]
        p = {"runs": len(its), "raw_ran": sum(ran(it["raw"]) for it in its),
             "fixes": [it["fixes"] or 0 for it in its], "steps": all(ran(u) for u in use), "payoff": False}
        ok = [u for u in use if ran(u)]
        if ok:
            med = statistics.median(full(u["result"], PAYOFF_BUDGET) for u in ok)
            one_e = full(ok[0]["result"], PAYOFF_BUDGET, "one_entry")
            p.update(derived_median=med, one_entry=one_e, hand=full(ok[0]["hand"], PAYOFF_BUDGET),
                     derived_plenty=statistics.median(full(u["result"], "plenty") for u in ok),
                     one_entry_plenty=full(ok[0]["result"], "plenty", "one_entry"),
                     routes=[f"{u['run']}: {routes_line(u['result'], PAYOFF_BUDGET)}" for u in ok])
            p["payoff"] = p["steps"] and med <= (1 - PAYOFF_MARGIN) * one_e
        per[ex] = p
    steps_all = all(per[ex]["steps"] for ex in ORDER)
    payoff_any = any(per[ex]["payoff"] for ex in ORDER)
    return ("something" if steps_all and payoff_any else "not yet" if steps_all else "no"), per


def report(all_items):
    word, per = verdict(all_items)
    held1 = sum(per[e]["steps"] for e in ORDER)
    held2 = [e for e in ORDER if per[e]["payoff"]]
    L = [f"Verdict: {word}. Steps 1 to 7 held on {held1} of 3 examples; payoff held on "
         + (", ".join(held2) if held2 else "none") + ".", "",
         "# Protocol v0.5: steps 1 to 7 from REMIT on the three worked examples", "",
         "The verdict rule is in `steps4to7/v0.5-results-template.md`, fixed before any live result (Dec 21, 2026). "
         "It is a labeled guess, the owner's to change.", "",
         "| Example | Runs | Raw REMIT ran | Hand fixes (per run) | Steps held | Routed, 145 | One-entry, 145 | "
         "Hand, 145 | Routed, plenty | One-entry, plenty | Payoff held |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for ex in ORDER:
        p = per[ex]
        if not p["runs"]:
            L.append(f"| {ex} | 0 | | | no | | | | | | no |")
            continue
        g = lambda k: pct(p[k]) if k in p else ""  # noqa: E731
        L.append(f"| {ex} | {p['runs']} | {p['raw_ran']} of {p['runs']} | {sum(p['fixes'])} "
                 f"({', '.join(map(str, p['fixes']))}) | {'yes' if p['steps'] else 'no'} | {g('derived_median')} | "
                 f"{g('one_entry')} | {g('hand')} | {g('derived_plenty')} | {g('one_entry_plenty')} | "
                 f"{'yes' if p['payoff'] else 'no'} |")
    L += ["", "Routed is the median, over the example's runs, of the share of the audit pool sent to the full "
          "calculation, read from the fixed REMIT (the raw one where no fix was made). Payoff holds when routed is at "
          f"most {100 * (1 - PAYOFF_MARGIN):.0f}% of one-entry at the 145-case budget. Hand is the Dec 20 hand-typed "
          "contract.", "", "## Routes at 145 cases", ""]
    for ex in ORDER:
        L += [f"- **{ex}:** " + ("; ".join(per[ex].get("routes", [])) or "did not run")]
    L += ["", "## What still needed a hand step", "",
          "Every hand fix is in each round's `results/fixes/log.md`, with the agent's value, the fixed value and its "
          "source.", ""]
    L += [f"- **{ex}:** (filled in by hand from the fix log: the kinds of fix, and whether the REMIT check caught "
          "them)" for ex in ORDER]
    return word, "\n".join(L) + "\n"


def main(argv):
    rep = None
    selection = RUN.DEFAULT_SELECTION
    if "--selection" in argv:
        i = argv.index("--selection")
        selection = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
        if selection not in RUN.SELECTIONS:
            sys.exit(f"--selection must be one of {RUN.SELECTIONS}")
    if "--report" in argv:
        i = argv.index("--report")
        rep = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if not argv:
        sys.exit(__doc__)
    all_items = []
    for d in argv:
        all_items += run_folder(d, selection)
    if rep:
        word, text = report(all_items)
        rep.write_text(text)
        print(f"verdict: {word}; wrote {rep}")


if __name__ == "__main__":
    main(sys.argv[1:])
