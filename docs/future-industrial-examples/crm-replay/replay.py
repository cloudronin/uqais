"""CRM drag replay. Sizing, the NASA Test 197 rehearsal and, once the data may be used, the ONERA run.

    python -B replay.py                    # check: redo the sizing and the rehearsal, compare with results/
    python -B replay.py --write            # regenerate results/
    python -B replay.py --cases T.csv --out DIR --label onera     # the replay itself, on a case table

The plan is README.md in this folder. Read it first. Run from the repository with uqais installed
(python -m pip install -e . scikit-learn). No network, solver or ONERA file is needed for the first two commands.

A case table has one row per case: case_id, mach, alpha (degrees), cd, and optionally p0_pa and std_drag. With
more than one p0_pa value, log10 of it becomes the third surrogate input. A case whose std_drag is not below
0.0001 is marked unresolved: it trains nothing, joins no part and is counted in the summary.

The check replays steps 5 to 7 from the saved predictions, so its counts match exactly on any machine. It also
refits the surrogate and prints how far the new predictions sit from the saved ones.

Every rule below is taken from a file in this repository or a paper named in README.md. None is tuned here.
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import math
import sys
import zipfile
from fractions import Fraction
from functools import cache
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
NASA = HERE.parent / "nasa-ntf197"
COUNT = 1e-4                      # one drag count for an aircraft, in CD
SWEEP = (1, 5, 7, 20)             # tolerances in counts; README.md names the source of each
TRAIN_SALT = "uqais-crm-replay-v1:train:"
RECUT_SALT = "uqais-crm-recut-v1:{rep}:"
TRAIN_SHARE = Fraction(1, 2)      # README.md, "Sizing": the share that leaves room for one derived route
BUILD, BOUND = Fraction(35, 100), Fraction(40, 100)   # docs/shared-split-spec.md; the rest is kept back
RECUTS = 500                      # studies/drivaernet/prereg.md
PAYOFF = Fraction(9, 10)          # same file: fill-in's median at least 10% below the 95% table's median
SCREEN = 1e-4                     # README.md: ONERA's drag standard deviation over the last 20% of iterations
ONERA_PUBLIC = 312                # the 156 competition test cases stay sealed and are never read
SERIES12_WBPN = {69: 35, 71: 21, 72: 22, 73: 26, 74: 35, 76: 32, 77: 32, 78: 13, 79: 13, 80: 13, 81: 13}


BANDS = ("at or under 3 deg", "over 3 and under 10 deg", "10 deg and over")


def band(alpha):
    """ONERA's three quality bands on the size of the angle (README.md)."""
    a = abs(alpha)
    return BANDS[0] if a <= 3 else BANDS[1] if a < 10 else BANDS[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def runner():
    """The repository's steps 4 to 7 code, unchanged, with the rank searches cached as the DrivAerNet++ study does."""
    run = load_module("steps4to7_run", REPO / "studies/rq1-throwaway/steps4to7/run.py")
    run.route_bound.rank = cache(run.route_bound.rank)
    run.route_bound.cases_needed = cache(run.route_bound.cases_needed)
    return run


def half_up(x):
    return math.floor(Fraction(x) + Fraction(1, 2))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


# ---------------------------------------------------------------- sizing: how many cases can carry a bound

def part_sizes(n):
    build, bound = half_up(BUILD * n), half_up(BOUND * n)
    return build, bound, n - build - bound


def sizing():
    """Bound cases each split leaves, beside the cases one route needs under the v0.6 rule (uqais.route_bound)."""
    run = runner()
    rb = run.route_bound
    need = {k: rb.cases_needed(run.COVERAGE, rb.split_confidence(run.CONFIDENCE, 2, k)) for k in (1, 2, 3, 4)}
    rows = []
    for roster, n in (("onera-public", ONERA_PUBLIC), ("nasa-rehearsal", sum(SERIES12_WBPN.values()))):
        for share in (Fraction(1, 2), Fraction(2, 3)):
            train = half_up(share * n)
            build, bound, kept = part_sizes(n - train)
            rows.append([roster, n, f"{share.numerator}/{share.denominator}", train, n - train, build, bound, kept,
                         rb.cases_needed(run.COVERAGE, run.CONFIDENCE), *need.values(),
                         "yes" if bound >= need[1] else "no",
                         "yes" if bound >= need[1] + need[2] else "no", math.ceil(need[1] / BOUND)])
    return ("roster cases surrogate_share surrogate_training method_pool build bound kept_back "
            "needed_at_95 needed_table_or_1_piece needed_2_pieces needed_3_pieces needed_4_pieces "
            "table_can_be_bounded table_and_a_second_route_fit pool_cases_a_band_needs_for_one_route").split(), rows


# ---------------------------------------------------------------- the stand-in case table from NASA Test 197

def nasa_cases():
    """Every series 12 wing/body/pylon/nacelle point, trips on, tail off, in the TWICS columns."""
    for line in (NASA / "SHA256SUMS").read_text().splitlines():
        want, name = line.split()
        require(hashlib.sha256((NASA / name).read_bytes()).hexdigest() == want, name)
    cases, envelope = [], []
    with zipfile.ZipFile(NASA / "NTF197Data.zip") as archive:
        found = {}
        for name in sorted(archive.namelist()):
            if not (name.startswith("TWICSCorr/") and name.endswith(".csv")):
                continue
            rows = list(csv.DictReader(io.StringIO(archive.read(name).decode("ascii"))))
            keys = [{k: float(r[k]) for k in ("TEST", "RUN", "SERIES", "CONFIG", "CONFTS", "CONFT")} for r in rows]
            if all(k["SERIES"] == 12 and k["CONFIG"] == 2 and k["CONFTS"] == 1 and k["CONFT"] == 99 for k in keys):
                require(len({k["RUN"] for k in keys}) == 1 and keys[0]["TEST"] == 197, name)
                found[int(keys[0]["RUN"])] = rows
        require({n: len(r) for n, r in found.items()} == SERIES12_WBPN, "series 12 WBPN runs")
        for n, rows in sorted(found.items()):
            alpha = [float(r["AWALL"]) for r in rows]
            mach = [float(r["MWALL"]) for r in rows]
            rey = [float(r["CREYN"]) for r in rows]
            require(len({r["POINT"] for r in rows}) == len(rows), "point IDs")
            for r in rows:
                cases.append({"case_id": f"t197-r{n}-p{int(float(r['POINT']))}", "mach": float(r["MWALL"]),
                              "alpha": float(r["AWALL"]), "cd": float(r["CDWALL"])})
            bands = [sum(band(a) == b for a in alpha) for b in BANDS]
            envelope.append([n, len(rows), f"{np.mean(mach):.4f}", f"{min(alpha):.3f}", f"{max(alpha):.3f}",
                             f"{min(rey):.3f}", f"{max(rey):.3f}", *bands])
    require(all(math.isfinite(v) for c in cases for v in (c["mach"], c["alpha"], c["cd"])), "nonfinite data")
    return cases, ("run points mean_mwall awall_min_deg awall_max_deg reynolds_min_million reynolds_max_million "
                   "points_at_or_under_3_deg points_over_3_under_10_deg points_10_deg_and_over").split(), envelope


# ---------------------------------------------------------------- steps 2 and 4: split off the training cases, fit, predict

def inputs_of(cases):
    """The surrogate's input columns. Pressure joins only when the table varies it."""
    names = ["mach", "alpha"]
    if len({c.get("p0_pa") for c in cases}) > 1:
        for c in cases:
            c["log10_p0"] = math.log10(float(c["p0_pa"]))
        names.append("log10_p0")
    return names


def assign_training(cases):
    """Half of the screened cases, in SHA-256 order of the salt plus the ID, train the surrogate. Nobody picks one."""
    for c in cases:
        c["role"] = "unresolved" if "std_drag" in c and not c["std_drag"] < SCREEN else None
    ordered = sorted((c for c in cases if c["role"] is None), key=lambda c: digest(TRAIN_SALT + c["case_id"]))
    cut = half_up(TRAIN_SHARE * len(ordered))
    for i, c in enumerate(ordered):
        c["role"] = "train" if i < cut else "method"


def fit_gp(x_train, y_train):
    """The repository's small surrogate, copied from studies/rq1-throwaway/build.py fit_gp: a Gaussian process
    on standardized inputs, RBF with one length per input plus a noise term, no restarts, fixed seed."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    mu, sd = x_train.mean(axis=0), x_train.std(axis=0)
    sd[sd == 0] = 1.0
    kernel = ConstantKernel(1.0, (1e-3, 1e3)) * RBF(np.ones(x_train.shape[1]), (0.3, 1e2)) \
        + WhiteKernel(1e-6, (1e-10, 1e-2))
    gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, n_restarts_optimizer=0, random_state=0)
    gp.fit((x_train - mu) / sd, y_train)
    return (lambda x: gp.predict((x - mu) / sd)), str(gp.kernel_)


def predict(cases, names):
    x = np.array([[c[k] for k in names] for c in cases])
    y = np.array([c["cd"] for c in cases])
    train = np.array([c["role"] == "train" for c in cases])
    require(train.any(), "no training case")
    model, kernel = fit_gp(x[train], y[train])
    for c, p in zip(cases, model(x)):
        c["pred"] = float(p)
    return kernel


# ---------------------------------------------------------------- steps 1 to 3: the declaration the router reads

def contract_for(cases, names):
    """contract.json plus the table's range: the box of the training cases on each surrogate input."""
    contract = json.loads((HERE / "contract.json").read_text())
    train = [c for c in cases if c["role"] == "train"]
    contract["surrogate_inputs"] = names
    contract["variables"] = [v for v in contract["variables"] if v["column"] in names]
    contract["validity"] = {k: [min(c[k] for c in train), max(c[k] for c in train)] for k in names}
    # ONERA states its bands closed at 3 degrees and at -10 and 10 (README.md). The runner puts a case that
    # sits on a cut in the upper cell. Moving the two lower-closed edges up by one float keeps ONERA's reading.
    lo10, lo3, hi3, hi10 = contract["regimes"]["alpha"]
    contract["regimes"]["alpha"] = [math.nextafter(lo10, math.inf), lo3, math.nextafter(hi3, math.inf), hi10]
    return contract


# ---------------------------------------------------------------- steps 5 to 7 on one cut

def parts(pool, rep):
    ordered = sorted(pool, key=lambda c: digest(RECUT_SALT.format(rep=rep) + c["case_id"]))
    build, bound, _ = part_sizes(len(ordered))
    return ordered[:build], ordered[build:build + bound], ordered[build + bound:]


def tally(route_of, results, accepted, kept, bound):
    """Cases sent to the solver, and how often a kept case sat at or under its route's bound."""
    def to_solver(rows):
        return sum(x not in accepted for x in route_of(rows))
    hits = [(r["err"], results[x]["bound"]) for r, x in zip(kept, route_of(kept)) if x in accepted]
    return {"kept_to_solver": to_solver(kept), "judged_to_solver": to_solver(bound), "kept_on_surrogate": len(hits),
            "kept_within_bound": sum(e <= b for e, b in hits),
            "bounds_counts": sorted(round(results[x]["bound"] / COUNT, 6) for x in accepted)}


def measure(contract, coords, pool, rep, names):
    run = runner()
    build, bound, kept = parts(pool, rep)
    route_of, results, accepted, route_names, log, sel = run.select_router(build, bound, kept, contract, "crm", coords)
    require(sel["rule"] == "fill-in", "selection rule")
    out = {"fill": tally(route_of, results, accepted, kept, bound)}
    out["fill"]["judged_worse_than_table"] = bool(sel["judged_cost"]["kept"] > sel["judged_cost"]["table"])
    box = run.one_entry_router(contract, "crm")
    routers = [("box_95", box, run.CONFIDENCE), ("box_975", box, run.route_bound.split_confidence(run.CONFIDENCE, 2, 1)),
               ("cart_95", run.cart_router(build, names, contract["tolerance"]), run.CONFIDENCE)]
    for tag, router, confidence in routers:
        res, acc = run.bound_and_check(router, bound, kept, contract, confidence)
        out[tag] = tally(router, res, acc, kept, bound)
    detail = {"parts": [len(build), len(bound), len(kept)], "selection": sel["chosen"],
              "routes": {str(k): {"route": route_names.get(k, str(k)), **{f: v for f, v in r.items()}}
                         for k, r in results.items()}, "log": log}
    return out, detail


def replay(cases, label, saved=None):
    """Steps 2 to 7 on a case table. Returns the predictions, the per-cut ledger and the summary.

    saved maps case_id to (role, prediction) from an earlier run. Then steps 5 to 7 use those predictions, after
    the roles are checked against the hash rule, and the refit is only compared with them."""
    run = runner()
    require(len({c["case_id"] for c in cases}) == len(cases), "case IDs repeat")
    names = inputs_of(cases)
    assign_training(cases)
    kernel = predict(cases, names)
    refit_gap = None
    if saved is not None:
        require(saved.keys() == {c["case_id"] for c in cases}, "saved predictions cover other cases")
        require(all(saved[c["case_id"]][0] == c["role"] for c in cases), "saved roles differ from the hash rule")
        refit_gap = max(abs(c["pred"] - saved[c["case_id"]][1]) for c in cases) / COUNT
        for c in cases:
            c["pred"] = saved[c["case_id"]][1]
    contract = contract_for(cases, names)
    coords, _ = run.readable(contract)
    pool = [c for c in cases if c["role"] == "method"]
    for c in pool:
        c["truth"] = c["cd"]
        c["err"] = run.error(c, contract["error"])
        c["cell"] = run.cell_of(c, coords, contract)
    errors = np.array([c["err"] for c in pool]) / COUNT
    unresolved = [c for c in cases if c["role"] == "unresolved"]
    summary = {"label": label, "cases": len(cases),
               "unresolved_by_band": {b: sum(band(c["alpha"]) == b for c in unresolved) for b in BANDS},
               "surrogate_training": sum(c["role"] == "train" for c in cases), "method_pool": len(pool),
               "parts": list(part_sizes(len(pool))), "surrogate_inputs": names,
               "fitted_kernel": kernel, "table_range": contract["validity"],
               "router_reads": [[n, k, str(h), list(c)] for n, k, h, c in coords],
               "pool_error_counts": {"median": float(np.median(errors)), "q90": float(run.q90(errors)),
                                     "max": float(errors.max())},
               "pool_error_by_band_counts": {}, "recuts": RECUTS, "tolerances": {}}
    for b in BANDS:
        e = [c["err"] / COUNT for c in pool if band(c["alpha"]) == b]
        summary["pool_error_by_band_counts"][b] = {"cases": len(e), "median": float(np.median(e)) if e else None,
                                                   "q90": float(run.q90(e)) if e else None,
                                                   "max": float(max(e)) if e else None}
    in_bound = {b: [sum(band(c["alpha"]) == b for c in parts(pool, rep)[1]) for rep in range(1, RECUTS + 1)]
                for b in BANDS}
    summary["bound_cases_by_band_over_cuts"] = {b: {"least": min(v), "median": median(v), "most": max(v)}
                                                for b, v in in_bound.items()}
    ledger = []
    for counts in SWEEP:
        at = dict(contract, tolerance=counts * COUNT)
        recorded, detail = measure(at, coords, pool, 0, names)
        cuts = []
        for rep in range(1, RECUTS + 1):
            m, _ = measure(at, coords, pool, rep, names)
            cuts.append(m)
            for tag, t in m.items():
                ledger.append([counts, rep, tag, t["kept_to_solver"], t["kept_on_surrogate"], t["kept_within_bound"],
                               t["judged_to_solver"]])
        n_kept = summary["parts"][2]
        stats = {}
        for tag in cuts[0]:
            kept_cfd = [c[tag]["kept_to_solver"] for c in cuts]
            cover = [c[tag]["kept_within_bound"] / c[tag]["kept_on_surrogate"] for c in cuts if c[tag]["kept_on_surrogate"]]
            stats[tag] = {"median_kept_to_solver": median(kept_cfd), "mean_kept_to_solver": float(np.mean(kept_cfd)),
                          "cuts_keeping_a_case": len(cover),
                          "median_kept_coverage": median(cover) if cover else None,
                          "cuts_with_kept_coverage_under_90": sum(v < run.COVERAGE for v in cover)}
        fill, table = stats["fill"]["median_kept_to_solver"], stats["box_95"]["median_kept_to_solver"]
        duel = [(c["fill"]["kept_to_solver"], c["box_95"]["kept_to_solver"]) for c in cuts]
        summary["tolerances"][str(counts)] = {
            "kept_back_cases": n_kept, "methods": stats,
            "fill_against_box_95": {"fewer": sum(a < b for a, b in duel), "same": sum(a == b for a, b in duel),
                                    "more": sum(a > b for a, b in duel)},
            "judged_worse_than_table_candidate": sum(c["fill"]["judged_worse_than_table"] for c in cuts),
            "payoff": bool(table and Fraction(fill) <= PAYOFF * Fraction(table)),
            "recorded_cut": {"methods": recorded, **detail}}
    header = "case_id role mach alpha cd pred".split() + (["p0_pa"] if "log10_p0" in names else [])
    table = [[c[k] if k in ("case_id", "role") else repr(float(c[k])) for k in header]
             for c in sorted(cases, key=lambda c: c["case_id"])]
    return (header, table), ("tolerance_counts rep method kept_to_solver kept_on_surrogate kept_within_bound "
                             "judged_to_solver").split(), ledger, summary, refit_gap


# ---------------------------------------------------------------- files

def as_csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


def read_cases(path):
    rows = list(csv.DictReader(Path(path).open()))
    require(rows and {"case_id", "mach", "alpha", "cd"} <= set(rows[0]), "case table columns")
    return [{k: (v if k == "case_id" else float(v)) for k, v in r.items()
             if k in ("case_id", "mach", "alpha", "cd", "p0_pa", "std_drag")} for r in rows]


def outputs(cases, label, saved=None):
    (h1, predictions), h2, ledger, summary, refit_gap = replay(cases, label, saved)
    return {f"{label}-cases.csv": as_csv(h1, predictions), f"{label}-recuts.csv": as_csv(h2, ledger),
            f"{label}.json": json.dumps(summary, indent=1, allow_nan=False) + "\n"}, refit_gap


def same_numbers(a, b, tol=1e-9):
    """Equal text, or equal once numbers are compared with a small allowance for another machine's arithmetic."""
    if a == b:
        return True
    if isinstance(a, str) and isinstance(b, str):
        try:
            return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
        except ValueError:
            return False
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_numbers(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_numbers(x, y, tol) for x, y in zip(a, b))
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--write", action="store_true", help="regenerate results/ instead of checking it")
    parser.add_argument("--cases", help="a case table to replay; needs --out")
    parser.add_argument("--out", help="folder for that replay's files; keep it outside the checkout until the "
                                      "data's licence is read")
    parser.add_argument("--label", default="replay")
    args = parser.parse_args(argv)
    if args.cases:
        require(args.out, "--cases needs --out")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        for name, text in outputs(read_cases(args.cases), args.label)[0].items():
            (out / name).write_text(text)
        return 0
    results = HERE / "results"
    cases, env_header, envelope = nasa_cases()
    saved = None
    if not args.write:
        with (results / "nasa-rehearsal-cases.csv").open() as f:
            saved = {r["case_id"]: (r["role"], float(r["pred"])) for r in csv.DictReader(f)}
    rehearsal, refit_gap = outputs(cases, "nasa-rehearsal", saved)
    files = {"sizing.csv": as_csv(*sizing()), "tunnel-envelope.csv": as_csv(env_header, envelope), **rehearsal}
    for name, text in files.items():
        path = results / name
        if args.write:
            results.mkdir(exist_ok=True)
            path.write_text(text)
            continue
        old = path.read_text()
        if name.endswith(".json"):
            a, b = json.loads(old), json.loads(text)
            a.pop("fitted_kernel"), b.pop("fitted_kernel")      # belongs to the refit, compared below
            ok = same_numbers(a, b)
        else:
            ok = same_numbers([r for r in csv.reader(io.StringIO(old))], [r for r in csv.reader(io.StringIO(text))])
        require(ok, f"result mismatch: {name}")
        print("matches", name)
    if refit_gap is not None:
        print(f"refit on this machine: predictions within {refit_gap:.2e} counts of the saved ones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
