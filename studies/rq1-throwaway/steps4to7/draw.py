"""Draw random cases for steps 4 to 7 on the three throwaway examples, with fixed seeds.

    python -I studies/rq1-throwaway/steps4to7/draw.py            # every example (airfoil needs xfoil on PATH)
    python -I studies/rq1-throwaway/steps4to7/draw.py sphere pipe

The surrogates are the ones build.py trains (same training sets, same Gaussian process). This file only draws
new cases, computes their truth, and records the surrogate's prediction. It writes cases/<example>.csv.

Pools, per example (counts are cases with a truth; airfoil cases where XFOIL does not converge are dropped
and counted, which is the declared truth limit "XFOIL is not a valid truth past max lift"):

- method pool: 1,450 cases = ten times DrivAerML's split v1, same strata and parts.
  in_range 170 build, 200 bound, 110 kept_back; out_of_range 330 build, 400 bound, 240 kept_back.
  The 145-case budget is a random subset of this pool with DrivAerML's exact counts (run.py does that).
- audit pool: fresh cases the method never sees, same strata mix, used only to measure true coverage.

in_range means: inside the surrogate's training domain and at its training condition. out_of_range is split
evenly between the example's known out-of-range families (build.py's test groups, drawn at random).
"""
from __future__ import annotations

import csv
import importlib.util
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("rq1_build", HERE.parent / "build.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

SEEDS = {"sphere": 20261221, "airfoil": 20261222, "pipe": 20261223}
METHOD_COUNTS = {"in_range": {"build": 170, "bound": 200, "kept_back": 110},
                 "out_of_range": {"build": 330, "bound": 400, "kept_back": 240}}
AUDIT_COUNTS = {"sphere": 3000, "pipe": 3000, "airfoil": 1000}   # total; split 48:97 like the method pool
IN_SHARE = 48 / 145


def logu(rng, a, b):
    return float(math.exp(rng.uniform(math.log(a), math.log(b))))


# ---------------------------------------------------------------- surrogates (same as build.py)

def sphere_surrogate():
    x, y = [], []
    for d in B.logspace(0.01, 0.10, 8):
        for u in B.logspace(1.0, 25.0, 8):
            x.append([math.log(d), math.log(u)])
            y.append(float(B.cd_morrison(u * d / B.NU_AIR)))
    predict, _ = B.fit_gp(np.array(x), np.array(y))
    return lambda rows: predict(np.array([[math.log(r["D"]), math.log(r["U"])] for r in rows]))[0]


def airfoil_surrogate():
    data = B.load_polars(B.POLARS)
    x, y = [], []
    for (cond, re), arr in data.items():
        for a, cl, cd, cm in arr:
            if cond == "clean" and a <= 10.0:
                x.append([float(a), math.log10(re)])
                y.append(float(cl))
    predict, _ = B.fit_gp(np.array(x), np.array(y))
    return lambda rows: predict(np.array([[r["alpha"], math.log10(r["Re"])] for r in rows]))[0]


def pipe_surrogate():
    x, y = [], []
    for re in B.logspace(200, 5e4, 14):
        for pr in (0.7, 1.5, 3.0, 7.0):
            x.append([math.log10(re), math.log10(pr)])
            y.append(math.log(B.nu_pipe(re, pr, "uniform_heat_flux")[0]))
    predict, _ = B.fit_gp(np.array(x), np.array(y))
    return lambda rows: np.exp(predict(np.array([[math.log10(r["Re"]), math.log10(r["Pr"])] for r in rows]))[0])


# ---------------------------------------------------------------- samplers: one case's inputs, by stratum/family

def sphere_case(rng, stratum):
    if stratum == "in_range":
        return {"family": "air_in_box", "fluid": "air", "nu": B.NU_AIR,
                "D": logu(rng, 0.01, 0.10), "U": logu(rng, 1.0, 25.0)}
    if rng.uniform() < 0.5:
        while True:   # air, wider D and U, outside the training box, Re within the truth's 1e6 limit
            d, u = logu(rng, 0.01, 0.5), logu(rng, 1.0, 30.0)
            if not (d <= 0.10 and u <= 25.0) and u * d / B.NU_AIR <= 1e6:
                return {"family": "air_wider", "fluid": "air", "nu": B.NU_AIR, "D": d, "U": u}
    return {"family": "water_in_box", "fluid": "water", "nu": B.NU_WATER,
            "D": logu(rng, 0.01, 0.10), "U": logu(rng, 1.0, 10.0)}


def sphere_truth(c):
    re = c["U"] * c["D"] / c["nu"]
    return {**c, "Re_hidden": re, "truth": float(B.cd_morrison(re))}


def pipe_case(rng, stratum):
    if stratum == "in_range":
        return {"family": "heat_flux_in_box", "wall": "uniform_heat_flux",
                "Re": logu(rng, 200, 5e4), "Pr": logu(rng, 0.7, 7.0)}
    if rng.uniform() < 0.5:
        while True:
            re, pr = logu(rng, 100, 5e5), logu(rng, 0.7, 100.0)
            if not (200 <= re <= 5e4 and 0.7 <= pr <= 7.0):
                return {"family": "heat_flux_wide", "wall": "uniform_heat_flux", "Re": re, "Pr": pr}
    return {"family": "wall_temp_in_box", "wall": "uniform_wall_temperature",
            "Re": logu(rng, 200, 5e4), "Pr": logu(rng, 0.7, 7.0)}


def pipe_truth(c):
    return {**c, "truth": float(B.nu_pipe(c["Re"], c["Pr"], c["wall"])[0])}


def airfoil_case(rng, stratum):
    re = logu(rng, 2e5, 3e6)
    if stratum == "in_range":
        return {"family": "clean_in_box", "transition": "free", "alpha": float(rng.uniform(-4, 10)), "Re": re}
    if rng.uniform() < 0.5:
        return {"family": "clean_above_10", "transition": "free", "alpha": float(rng.uniform(10, 16)), "Re": re}
    return {"family": "tripped", "transition": "forced", "alpha": float(rng.uniform(-4, 16)), "Re": re}


_XFOIL_ENV = None


def _xfoil_env():
    global _XFOIL_ENV
    if _XFOIL_ENV is None:
        _XFOIL_ENV = B._xfoil_env(Path(tempfile.mkdtemp()))
    return _XFOIL_ENV


def xfoil_point(re, alpha, forced):
    """Cl at one (Re, alpha), reached by an alpha sweep from 0 so XFOIL starts from a converged solution.
    Returns None when XFOIL does not converge at that alpha (or hangs past 20 s)."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        pf = t / "p.txt"
        n = max(1, math.ceil(abs(alpha) / 0.5))
        vpar = "VPAR\nXTR 0.05 0.05\n\n" if forced else "VPAR\nN 9\n\n"
        cmds = (f"PLOP\nG F\n\nNACA 2412\nPANE\nOPER\nVISC {re:.1f}\nITER 150\n{vpar}PACC\n{pf}\n\n"
                f"ASEQ 0 {alpha:.4f} {alpha / n:.6f}\nPACC\n\nQUIT\n")
        try:
            subprocess.run(["xfoil"], input=cmds, text=True, capture_output=True, env=_xfoil_env(), cwd=t,
                           timeout=20)
        except subprocess.TimeoutExpired:
            return None
        hits = [cl for a, cl, _, _ in B._parse_polar(pf) if abs(a - alpha) < 0.006]
        return hits[-1] if hits else None


def airfoil_truth(c):
    cl = xfoil_point(c["Re"], c["alpha"], c["transition"] == "forced")
    return None if cl is None else {**c, "truth": float(cl)}


EXAMPLES = {
    "sphere": (sphere_case, sphere_truth, sphere_surrogate, ["family", "fluid", "nu", "D", "U", "Re_hidden"]),
    "pipe": (pipe_case, pipe_truth, pipe_surrogate, ["family", "wall", "Re", "Pr"]),
    "airfoil": (airfoil_case, airfoil_truth, airfoil_surrogate, ["family", "transition", "alpha", "Re"]),
}


def draw(example):
    sampler, truth_fn, surrogate, cols = EXAMPLES[example]
    rng = np.random.default_rng(SEEDS[example])
    wanted = []   # (pool, stratum, part) slots, in a fixed order
    for stratum, parts in METHOD_COUNTS.items():
        for part, k in parts.items():
            wanted += [("method", stratum, part)] * k
    n_audit = AUDIT_COUNTS[example]
    n_in = round(n_audit * IN_SHARE)
    wanted += [("audit", "in_range", "audit")] * n_in + [("audit", "out_of_range", "audit")] * (n_audit - n_in)

    rows, dropped = [], {}
    workers = os.cpu_count() or 2
    # Draw inputs for each slot in order; replace a case whose truth fails (airfoil only) with the next draw
    # from the same stratum, so the pool is "random cases with a valid truth", and count what was dropped.
    pending = [(slot, sampler(rng, slot[1])) for slot in wanted]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        while pending:
            results = list(ex.map(lambda p: truth_fn(p[1]), pending))
            retry = []
            for (slot, c), r in zip(pending, results):
                if r is None:
                    key = f"{slot[1]}/{c['family']}"
                    dropped[key] = dropped.get(key, 0) + 1
                    retry.append((slot, sampler(rng, slot[1])))
                else:
                    rows.append((slot, r))
            pending = retry
            if pending:
                print(f"  {example}: redrawing {len(pending)} cases with no truth", flush=True)
    order = {s: i for i, s in enumerate(dict.fromkeys(wanted))}
    rows.sort(key=lambda sr: order[sr[0]])   # keep slots grouped; within a slot, draw order is kept
    pred = surrogate()([r for _, r in rows])
    out = HERE / "cases" / f"{example}.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case_id", "pool", "stratum", "part"] + cols + ["truth", "pred"])
        for i, ((pool, stratum, part), r) in enumerate(rows):
            w.writerow([f"{example}-{i:05d}", pool, stratum, part]
                       + [f"{r[c]:.8g}" if isinstance(r[c], float) else r[c] for c in cols]
                       + [f"{r['truth']:.8g}", f"{float(pred[i]):.8g}"])
    print(f"{example}: {len(rows)} cases -> {out.relative_to(HERE.parent.parent.parent)}; "
          f"dropped for no truth: {dropped or 'none'}")
    return dropped


def check_surrogates():
    """The rebuilt surrogates reproduce build.py's committed predictions."""
    t = list(csv.DictReader((HERE.parent / "sphere" / "table.csv").open()))
    p = sphere_surrogate()([{"D": float(r["diameter_m"]), "U": float(r["speed_m_s"])} for r in t])
    a = np.max(np.abs(p - np.array([float(r["cd_pred"]) for r in t])))
    t = list(csv.DictReader((HERE.parent / "heat" / "table.csv").open()))
    p = pipe_surrogate()([{"Re": float(r["re"]), "Pr": float(r["pr"])} for r in t])
    b = np.max(np.abs(p / np.array([float(r["nu_pred"]) for r in t]) - 1))
    t = list(csv.DictReader((HERE.parent / "airfoil" / "table.csv").open()))
    p = airfoil_surrogate()([{"alpha": float(r["alpha_deg"]), "Re": float(r["re"])} for r in t])
    c = np.max(np.abs(p - np.array([float(r["cl_pred"]) for r in t])))
    print(f"surrogate check against build.py tables: sphere max |dCd| {a:.2e}, pipe max rel {b:.2e}, "
          f"airfoil max |dCl| {c:.2e}")
    assert a < 1e-4 and b < 1e-4 and c < 1e-4


if __name__ == "__main__":
    check_surrogates()
    for ex in (sys.argv[1:] or ["sphere", "pipe", "airfoil"]):
        if ex == "airfoil" and not __import__("shutil").which("xfoil"):
            sys.exit("airfoil needs xfoil on PATH (Debian/Ubuntu: apt install xfoil). The committed "
                     "cases/airfoil.csv is used by run.py without it.")
        draw(ex)
