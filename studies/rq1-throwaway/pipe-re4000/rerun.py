"""Rerun the pipe example with the transition ending at Re 4,000. Settings and the verdict rule: plan.md.

    python -I studies/rq1-throwaway/pipe-re4000/rerun.py cases      # truth, surrogate and cases per rule
    python -I studies/rq1-throwaway/pipe-re4000/rerun.py route      # steps 4 to 7, every size and re-cut
    python -I studies/rq1-throwaway/pipe-re4000/rerun.py v05        # the 145-case and full-pool runs, v0.5 and v0.6 rules
    python -I studies/rq1-throwaway/pipe-re4000/rerun.py report     # tables.md and figure
    ... --rule to-1e4        # only one truth rule (cases, route)
    ... --check              # with --rule to-1e4: compare with the committed 10,000 results

Nothing outside this folder is written. The 10,000 results stay where they are, as the record. No paid API.
"""
from __future__ import annotations

import copy
import csv
import gzip
import importlib.util
import io
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
RQ1 = HERE.parent
S47 = RQ1 / "steps4to7"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RUN = _load("steps4to7_run", S47 / "run.py")
from uqais import remit  # noqa: E402

RULES = ("gnielinski-2013", "endpoint-only", "to-1e4")
DECLARATIONS = {"gnielinski-2013": ("as-written", "edge-4000"), "endpoint-only": ("as-written", "edge-4000"),
                "to-1e4": ("as-written",)}
SCALES = (1, 2, 3, 4, 6)
RESPLITS = 500
OLD_EDGE, NEW_EDGE = 10000, 4000
FIXES = RQ1 / "blind-runs" / "v0.5-pipe-held" / "results" / "fixes"
METHODS = ("fill_in", "table_95", "table_975", "cart")
COLS = ["run", "cases", "seed", *METHODS, "judged_fill_in", "judged_table_975", "kept_back_fill_in",
        "kept_back_table_975", "over_tol_fill_in", "over_tol_table_95", "over_tol_cart", "short_pieces", "chosen"]


# ---------------------------------------------------------------- truth, surrogate, cases

def make_cases(rule):
    """The committed pipe cases' inputs (same seed, same draws), with this rule's truth and a surrogate trained on it."""
    D = _load("steps4to7_draw", S47 / "draw.py")
    D.B.PIPE_RULE = rule
    rng = np.random.default_rng(D.SEEDS["pipe"])
    slots = [("method", s, p) for s, parts in D.METHOD_COUNTS.items() for p, k in parts.items() for _ in range(k)]
    n = D.AUDIT_COUNTS["pipe"]
    n_in = round(n * D.IN_SHARE)
    slots += [("audit", "in_range", "audit")] * n_in + [("audit", "out_of_range", "audit")] * (n - n_in)
    rows = [D.pipe_truth(D.pipe_case(rng, s[1])) for s in slots]
    pred = D.pipe_surrogate()(rows)
    out = HERE / "cases" / f"{rule}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case_id", "pool", "stratum", "part", "family", "wall", "Re", "Pr", "truth", "pred"])
        for i, (s, r) in enumerate(zip(slots, rows)):
            w.writerow([f"pipe-{i:05d}", *s, r["family"], r["wall"], f"{r['Re']:.8g}", f"{r['Pr']:.8g}",
                        f"{r['truth']:.8g}", f"{float(pred[i]):.8g}"])
    # build.py's own table, figure and summary for this truth: the numbers the pipe note quotes
    dst = HERE / "surrogate" / rule
    (dst / "heat").mkdir(parents=True, exist_ok=True)
    summary = D.B.build_heat(dst)
    (dst / "summary.json").write_text(json.dumps(summary, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    print(rule, len(rows), "cases")


def load_cases(rule):
    path = S47 / "cases" / "pipe.csv" if rule == "to-1e4" else HERE / "cases" / f"{rule}.csv"
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        for k in ("Re", "Pr", "truth", "pred"):
            r[k] = float(r[k])
    return rows


# ---------------------------------------------------------------- declarations

def forms(declaration):
    """[(run id, REMIT)] from the five runs' fixed copies; edge-4000 moves the declared 10,000 edge, nothing else."""
    out = []
    for p in sorted(FIXES.glob("*.remit.json")):
        form = remit.load_form(p)
        if declaration == "edge-4000":
            form = copy.deepcopy(form)
            hit = [e for e in form["edges"]["regimeEdges"] if e["coordinate"] == "Re" and e["value"] == OLD_EDGE]
            assert len(hit) == 1, p.name
            hit[0]["value"] = NEW_EDGE
            hit[0]["why"] = "Hand fix, Dec 22, 2026: the 2013 paper's transition ends at Re 4,000. Was 10000: " + hit[0].get("why", "")
            assert not remit.errors(remit.check(form)), p.name
        out.append((p.name.removesuffix(".remit.json"), form))
    return out


def contract_of(run, form):
    return remit.to_contract(form, example="pipe", contract=run, about=f"Built from {run} by uqais.remit.to_contract.")


# ---------------------------------------------------------------- steps 4 to 7

def prepared(rule, contract):
    coords, _ = RUN.readable(contract)
    rows = load_cases(rule)
    for r in rows:
        r["err"] = RUN.error(r, contract["error"])
        r["cell"] = RUN.cell_of(r, coords, contract)
    return coords, [r for r in rows if r["pool"] == "method"], [r for r in rows if r["pool"] == "audit"]


def one_cut(contract, parts, audit, coords):
    m = {n: RUN.run_method(n, contract, "pipe", parts, audit, coords, "fill-in") for n in ("derived", "one_entry", "cart")}
    d, sel = m["derived"], m["derived"]["selection"]
    need = sel["derived"]["cases_needed"]
    a = {n: v["audit"] for n, v in m.items()}
    row = {"fill_in": a["derived"]["to_full_calculation"], "table_95": a["one_entry"]["to_full_calculation"],
           "table_975": sel["table"]["audit_to_full_calculation"], "cart": a["cart"]["to_full_calculation"],
           "judged_fill_in": sel["judged_cost"]["kept"], "judged_table_975": sel["judged_cost"]["table"],
           "kept_back_fill_in": d["kept_back"]["to_full_calculation"],
           "kept_back_table_975": sel["table"]["kept_back_to_full_calculation"],
           "over_tol_fill_in": a["derived"]["accepted_over_tolerance"],
           "over_tol_table_95": a["one_entry"]["accepted_over_tolerance"],
           "over_tol_cart": a["cart"]["accepted_over_tolerance"],
           "short_pieces": sum(0 < r["n_bound"] < need for r in sel["derived"]["routes"].values()),
           "chosen": sel["chosen"].split()[0]}
    routes = {k: {kk: v.get(kk) for kk in ("n_bound", "bound", "status", "route")} for k, v in d["routes"].items()}
    return row, {"routes": routes, "log": d["log"], "cases_needed": need,
                 "table": sel["table"]["routes"], "table_95": m["one_entry"]["routes"]}


def route_job(job):
    rule, declaration, run, form, scale = job
    contract = contract_of(run, form)
    coords, pool, audit = prepared(rule, contract)
    rows, fixed = [], None
    seeds = [RUN.SUBSAMPLE_SEED] + ([] if scale == 10 else list(range(2, 2 + RESPLITS)))
    for s in seeds:
        row, detail = one_cut(contract, RUN.subsample(pool, s, scale), audit, coords)
        rows.append({"run": run, "cases": 145 * scale, "seed": s, **row})
        fixed = fixed or detail
    return rule, declaration, rows, {"run": run, "cases": 145 * scale, **fixed}


def write_cuts(path, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, COLS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})
    with path.open("wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
        g.write(buf.getvalue().encode())


def route(rules):
    (HERE / "cuts").mkdir(exist_ok=True)
    (HERE / "fixed-cuts").mkdir(exist_ok=True)
    jobs = [(rule, dec, run, form, sc) for rule in rules for dec in DECLARATIONS[rule] for run, form in forms(dec)
            for sc in (*SCALES, 10)]
    got = {}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for rule, dec, rows, fixed in ex.map(route_job, jobs):
            a = got.setdefault((rule, dec), ([], []))
            a[0].extend(rows)
            a[1].append(fixed)
    for (rule, dec), (rows, fixed) in got.items():
        write_cuts(HERE / "cuts" / f"{rule}--{dec}.csv.gz", rows)
        (HERE / "fixed-cuts" / f"{rule}--{dec}.json").write_text(json.dumps(fixed, indent=1, default=str) + "\n")
        print("wrote", rule, dec, len(rows), "rows")


def v05_job(job):
    rule, declaration, run, contract, selection = job
    RUN.load_cases = lambda ex: load_cases(rule)
    dst = HERE / "at-145-and-full-pool" / f"{rule}--{declaration}" / RUN.VERSION[selection]
    dst.mkdir(parents=True, exist_ok=True)
    out = RUN.run_contract({**contract, "contract": run}, dst, selection)
    return rule, declaration, run, selection, {b: {m: out["budgets"][b][m]["audit"]["to_full_calculation"] for m in out["budgets"][b]}
                                               for b in out["budgets"]}


def v05():
    jobs = []
    for dec in DECLARATIONS["gnielinski-2013"]:
        for run, form in forms(dec):
            jobs += [("gnielinski-2013", dec, run, contract_of(run, form), s) for s in ("derived-only", "fill-in")]
    for p in sorted((S47 / "contracts").glob("pipe-*.json")):   # the Dec 20 hand contracts, as written
        jobs += [("gnielinski-2013", "as-written", p.stem, json.loads(p.read_text()), s) for s in ("derived-only", "fill-in")]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for r in ex.map(v05_job, jobs):
            print(*r)


# ---------------------------------------------------------------- the old rule rebuilds the committed numbers

def check_cases():
    a = list(csv.DictReader((S47 / "cases" / "pipe.csv").open()))
    b = list(csv.DictReader((HERE / "cases" / "to-1e4.csv").open()))
    assert len(a) == len(b)
    worst = 0.0
    for x, y in zip(a, b):
        assert all(x[k] == y[k] for k in ("case_id", "pool", "stratum", "part", "family", "wall", "Re", "Pr", "truth")), x["case_id"]
        worst = max(worst, abs(float(x["pred"]) / float(y["pred"]) - 1))
    assert worst < 1e-4, worst
    print(f"cases: the old rule rebuilds steps4to7/cases/pipe.csv (inputs and truth exact, predictions within {worst:.1e})")


def read_cuts(rule, dec):
    with gzip.open(HERE / "cuts" / f"{rule}--{dec}.csv.gz", "rt") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in COLS[1:-1]:
            r[k] = float(r[k])
    return rows


def check_route():
    rows = read_cuts("to-1e4", "as-written")
    bad = 0
    for p in sorted((RQ1 / "blind-runs" / "v0.6-grown" / "pipe").glob("*.json")):
        old = json.loads(p.read_text())
        for sc, v in old["scales"].items():
            mine = [r for r in rows if r["run"] == old["run"] and r["cases"] == v["cases"]]
            fx = [r for r in mine if r["seed"] == 1][0]
            re = [r for r in mine if r["seed"] > 1]
            t = v["recuts"]
            pairs = [(fx["fill_in"], v["fixed_cut"]["fill_in"]), (fx["table_95"], v["fixed_cut"]["table_95"]),
                     (np.median([r["fill_in"] for r in re]), t["median_fill_in"]),
                     (sum(r["fill_in"] <= 0.9 * r["table_95"] + 1e-9 for r in re), t["payoff_vs_table_95"]),
                     (sum(r["fill_in"] > r["table_95"] + 1e-9 for r in re), t["audit_worse_than_table_95"])]
            for i, (x, y) in enumerate(pairs):
                if abs(x - y) > (1e-4 if i < 3 else 0):
                    bad += 1
                    print("DIFFERS", old["run"], sc, i, x, y)
    print("route: the old rule rebuilds blind-runs/v0.6-grown/pipe" if not bad else f"route: {bad} differences")
    return bad


def main(argv):
    rules = (argv[argv.index("--rule") + 1],) if "--rule" in argv else RULES
    if "cases" in argv:
        for r in rules:
            make_cases(r)
        if "--check" in argv:
            check_cases()
    if "route" in argv:
        route(rules)
        if "--check" in argv:
            sys.exit(bool(check_route()))
    if "v05" in argv:
        v05()
    if "report" in argv:
        _load("pipe_re4000_report", HERE / "report.py").main()


if __name__ == "__main__":
    main(sys.argv[1:])
