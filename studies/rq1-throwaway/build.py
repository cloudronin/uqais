"""Three throwaway surrogates for the RQ1 hand-walk. See README.md in this folder.

    python -I studies/rq1-throwaway/build.py            # rebuild every table, note number and figure
    python -I studies/rq1-throwaway/build.py --check    # rebuild into a temp folder, compare to the committed files
    python -I studies/rq1-throwaway/build.py --rerun-xfoil   # also rerun XFOIL (needs xfoil on PATH)

These examples sit outside the shared split. Nothing here reads or writes studies/splits/.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

HERE = Path(__file__).resolve().parent
POLARS = HERE / "airfoil" / "polars"

# Draft tolerances, one per example. These are placeholders for the hand-walk, not decisions.
TOL_SPHERE_REL = 0.10   # |Cd error| / Cd
TOL_AIRFOIL_ABS = 0.10  # |Cl error|
TOL_HEAT_REL = 0.15     # |Nu error| / Nu


# ---------------------------------------------------------------- shared pieces

def fit_gp(x_train: np.ndarray, y_train: np.ndarray):
    """A small smooth surrogate: a Gaussian process on standardized inputs. Deterministic (no restarts)."""
    mu, sd = x_train.mean(axis=0), x_train.std(axis=0)
    sd[sd == 0] = 1.0
    kernel = ConstantKernel(1.0, (1e-3, 1e3)) * RBF(np.ones(x_train.shape[1]), (0.3, 1e2)) \
        + WhiteKernel(1e-6, (1e-10, 1e-2))
    gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, n_restarts_optimizer=0, random_state=0)
    gp.fit((x_train - mu) / sd, y_train)

    def predict(x):
        m, s = gp.predict((x - mu) / sd, return_std=True)
        return m, s

    return predict, str(gp.kernel_)


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        for r in rows:
            out = []
            for c in columns:
                v = r[c]
                if isinstance(v, (bool, np.bool_)):
                    out.append("yes" if v else "no")
                elif isinstance(v, (float, np.floating)):
                    out.append(f"{float(v):.6g}")
                else:
                    out.append(str(v))
            w.writerow(out)


def logspace(a, b, n):
    return np.logspace(math.log10(a), math.log10(b), n)


def group_stats(rows, group_key, err_key, exceeds_key, missed_key):
    out = {}
    for g in sorted({r[group_key] for r in rows}):
        rs = [r for r in rows if r[group_key] == g]
        e = np.array([abs(r[err_key]) for r in rs])
        out[g] = {
            "cases": len(rs),
            "max_abs_" + err_key: round(float(e.max()), 4),
            "median_abs_" + err_key: round(float(np.median(e)), 4),
            "over_draft_tolerance": int(sum(r[exceeds_key] for r in rs)),
            "over_tolerance_missed_by_both_defaults": int(sum(r[missed_key] for r in rs)),
        }
    return out


# ---------------------------------------------------------------- 1. sphere drag crisis

NU_AIR = 1.516e-5    # m^2/s, air at 20 C and 1 atm
NU_WATER = 1.004e-6  # m^2/s, water at 20 C


def cd_morrison(re):
    """Smooth-sphere drag coefficient, Morrison (2013) correlation, stated valid for Re up to 1e6.
    F. A. Morrison, An Introduction to Fluid Mechanics, Cambridge University Press, 2013;
    'Data Correlation for Drag Coefficient for Sphere', Michigan Technological University note."""
    re = np.asarray(re, dtype=float)
    return (24.0 / re
            + 2.6 * (re / 5.0) / (1.0 + (re / 5.0) ** 1.52)
            + 0.411 * (re / 2.63e5) ** -7.94 / (1.0 + (re / 2.63e5) ** -8.00)
            + 0.25 * (re / 1e6) / (1.0 + re / 1e6))


def sphere_regime_edges():
    re = logspace(1e4, 1e6, 20001)
    cd = cd_morrison(re)
    i_max = int(np.argmax(cd))
    i_min = int(np.argmin(cd))
    after = np.where(cd[i_max:] < 0.9 * cd[i_max])[0]
    onset = float(re[i_max + after[0]])
    return {"cd_peak": float(cd[i_max]), "re_peak": float(re[i_max]),
            "re_onset": onset, "re_minimum": float(re[i_min]), "cd_minimum": float(cd[i_min])}


def build_sphere(out: Path) -> dict:
    edges = sphere_regime_edges()

    def regime(re):
        if re < edges["re_onset"]:
            return "subcritical"
        if re <= edges["re_minimum"]:
            return "drag_crisis"
        return "supercritical"

    cases = []
    # Training: air only, diameters 1 to 10 cm, speeds 1 to 25 m/s. Every training Re is subcritical.
    for d in logspace(0.01, 0.10, 8):
        for u in logspace(1.0, 25.0, 8):
            cases.append(("train", "air", d, u, NU_AIR))
    # Test A: air, wider diameters and speeds, so Re runs through the crisis. Outside the visible box.
    for d in logspace(0.01, 0.5, 12):
        for u in logspace(1.0, 30.0, 12):
            if u * d / NU_AIR <= 1e6:
                cases.append(("test_air_wider", "air", d, u, NU_AIR))
    # Test B: water, diameters and speeds inside the training box. The visible inputs look familiar;
    # the fluid the surrogate cannot see puts Re 15 times higher.
    for d in logspace(0.01, 0.10, 8):
        for u in logspace(1.0, 10.0, 8):
            cases.append(("test_water_in_box", "water", d, u, NU_WATER))

    x = np.array([[math.log(d), math.log(u)] for _, _, d, u, _ in cases])
    re = np.array([u * d / nu for _, _, d, u, nu in cases])
    cd = cd_morrison(re)
    is_train = np.array([c[0] == "train" for c in cases])
    predict, kernel = fit_gp(x[is_train], cd[is_train])
    pred, std = predict(x)

    dmin, dmax = min(c[2] for c in cases if c[0] == "train"), max(c[2] for c in cases if c[0] == "train")
    umin, umax = min(c[3] for c in cases if c[0] == "train"), max(c[3] for c in cases if c[0] == "train")
    rows = []
    for i, (grp, fluid, d, u, nu) in enumerate(cases):
        rel = (pred[i] - cd[i]) / cd[i]
        in_box = bool(dmin * (1 - 1e-9) <= d <= dmax * (1 + 1e-9) and umin * (1 - 1e-9) <= u <= umax * (1 + 1e-9))
        band_rel = 2 * std[i] / max(abs(pred[i]), 1e-12)
        exceeds = abs(rel) > TOL_SPHERE_REL
        rows.append({
            "case_id": f"sphere-{i:03d}", "group": grp,
            "diameter_m": d, "speed_m_s": u,
            "fluid_hidden": fluid, "nu_m2_s_hidden": nu, "re_hidden": re[i], "regime_true": regime(re[i]),
            "cd_true": cd[i], "cd_pred": pred[i], "gp_std": std[i],
            "err": pred[i] - cd[i], "rel_err": rel,
            "inside_train_box": in_box, "gp_2sigma_over_tol": bool(band_rel > TOL_SPHERE_REL),
            "exceeds_draft_tol": bool(exceeds),
            "missed_by_both_defaults": bool(exceeds and in_box and band_rel <= TOL_SPHERE_REL),
        })
    cols = list(rows[0].keys())
    write_csv(out / "sphere" / "table.csv", rows, cols)

    train_re = re[is_train]
    water = [r for r in rows if r["group"] == "test_water_in_box"]
    worst_water = max(water, key=lambda r: abs(r["rel_err"]))
    summary = {
        "truth": "Morrison (2013) smooth-sphere Cd(Re) correlation, Re <= 1e6",
        "surrogate": "Gaussian process on (ln D, ln U), target Cd",
        "kernel_fitted": kernel,
        "regime_edges": {k: round(v, 4) if v < 10 else round(v, -2) for k, v in edges.items()},
        "train_re_range": [round(float(train_re.min()), 0), round(float(train_re.max()), -2)],
        "draft_tolerance_rel": TOL_SPHERE_REL,
        "groups": group_stats(rows, "group", "rel_err", "exceeds_draft_tol", "missed_by_both_defaults"),
        "worst_water_case": {k: worst_water[k] for k in ("case_id", "diameter_m", "speed_m_s", "re_hidden",
                                                       "cd_true", "cd_pred", "rel_err")},
    }
    _plot_sphere(out, rows, edges)
    return summary


def _plot_sphere(out, rows, edges):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(7, 4.2))
    re = logspace(5e2, 1e6, 400)
    ax.plot(re, cd_morrison(re), color="0.2", lw=1.5, label="truth (Morrison 2013)")
    style = {"train": ("o", "C0", "training, air"), "test_air_wider": ("^", "C1", "test, air, wider D and U"),
             "test_water_in_box": ("s", "C3", "test, water, D and U inside training box")}
    for g, (m, c, lab) in style.items():
        rs = [r for r in rows if r["group"] == g]
        ax.scatter([r["re_hidden"] for r in rs], [r["cd_pred"] for r in rs], marker=m, s=14, color=c,
                   alpha=0.7, label=lab + " (surrogate)")
    for k in ("re_onset", "re_minimum"):
        ax.axvline(edges[k], color="0.6", ls=":", lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("Re (the surrogate never sees it)")
    ax.set_ylabel("Cd")
    ax.set_ylim(0, 0.8)
    ax.legend(fontsize=7, loc="lower left")
    ax.set_title("Sphere drag: surrogate predictions against the truth curve")
    fig.tight_layout()
    fig.savefig(out / "sphere" / "sphere.png", dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------- 2. airfoil lift through stall

AIRFOIL = "NACA 2412"
RE_LIST = [200000, 500000, 1000000, 2000000, 3000000]
CONDITIONS = {"clean": None, "tripped": (0.05, 0.05)}  # tripped: transition forced at 5 % chord, both sides


def _xfoil_env(tmp: Path):
    """Some packaged XFOIL builds trap floating-point exceptions and die on the first viscous point.
    A one-line shim turns the trap off, as the reference builds run. Used only if a C compiler is present."""
    env = dict(os.environ)
    cc = shutil.which("gcc") or shutil.which("cc")
    if cc:
        src, lib = tmp / "nofpe.c", tmp / "nofpe.so"
        src.write_text("void _gfortran_set_fpe(int v){ (void)v; }\n")
        if subprocess.run([cc, "-shared", "-fPIC", "-o", str(lib), str(src)], capture_output=True).returncode == 0:
            env["LD_PRELOAD"] = str(lib)
    return env


def run_xfoil(dest: Path) -> None:
    exe = shutil.which("xfoil")
    if not exe:
        sys.exit("--rerun-xfoil: xfoil is not on PATH. Leave the flag off to use the committed polars.")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        env = _xfoil_env(tmp)
        for cond, trip in CONDITIONS.items():
            for re in RE_LIST:
                files = []
                for sweep, (a0, a1, da) in (("up", (0, 22, 0.25)), ("down", (0, -4, -0.25))):
                    pf = tmp / f"{cond}_{re}_{sweep}.txt"
                    vpar = f"VPAR\nXTR {trip[0]} {trip[1]}\n\n" if trip else "VPAR\nN 9\n\n"
                    cmds = (f"PLOP\nG F\n\nNACA 2412\nPANE\nOPER\nVISC {re}\nITER 300\n{vpar}"
                            f"PACC\n{pf}\n\nASEQ {a0} {a1} {da}\nPACC\n\nQUIT\n")
                    subprocess.run([exe], input=cmds, text=True, capture_output=True, env=env, cwd=tmp, timeout=600)
                    files.append(pf)
                pts = {}
                for pf in files:
                    for a, cl, cd, cm in _parse_polar(pf):
                        pts[a] = (a, cl, cd, cm)
                lines = [f"# XFOIL 6.99, {AIRFOIL}, Re {re}, Mach 0, {cond}"
                         + (f", transition forced at x/c {trip[0]} top and {trip[1]} bottom" if trip else ", Ncrit 9"),
                         "alpha,cl,cd,cm"]
                lines += [f"{a:.2f},{cl:.4f},{cd:.5f},{cm:.4f}" for a, cl, cd, cm in sorted(pts.values())]
                (dest / f"naca2412_{cond}_re{re}.csv").write_text("\n".join(lines) + "\n")


def _parse_polar(pf: Path):
    if not pf.exists():
        return []
    rows, started = [], False
    for line in pf.read_text().splitlines():
        if line.strip().startswith("------"):
            started = True
            continue
        if started and line.strip():
            p = line.split()
            rows.append((float(p[0]), float(p[1]), float(p[2]), float(p[4])))
    return rows


def load_polars(src: Path):
    data = {}
    for cond in CONDITIONS:
        for re in RE_LIST:
            f = src / f"naca2412_{cond}_re{re}.csv"
            arr = np.loadtxt(f, delimiter=",", comments="#", skiprows=2)
            data[(cond, re)] = arr
    return data


def airfoil_regimes(arr):
    """Per polar: fit a line to Cl over alpha -2 to 4 degrees. 'nonlinear' once Cl falls 0.05 below the
    line; 'post_stall' past the angle of maximum Cl."""
    a, cl = arr[:, 0], arr[:, 1]
    m = (a >= -2) & (a <= 4)
    slope, icept = np.polyfit(a[m], cl[m], 1)
    a_clmax = float(a[np.argmax(cl)])
    dev = (slope * a + icept) - cl
    labels = []
    for ai, di in zip(a, dev):
        if ai > a_clmax:
            labels.append("post_stall")
        elif ai > 0 and di > 0.05:
            labels.append("nonlinear_prestall")
        else:
            labels.append("attached_linear")
    return labels, {"lift_slope_per_deg": round(float(slope), 4), "alpha_clmax_deg": a_clmax,
                    "clmax": round(float(cl.max()), 4)}


def build_airfoil(out: Path) -> dict:
    data = load_polars(POLARS)
    cases = []
    polar_facts = {}
    for (cond, re), arr in data.items():
        labels, facts = airfoil_regimes(arr)
        polar_facts[f"{cond} Re {re:.0e}"] = facts
        for (a, cl, cd, cm), lab in zip(arr, labels):
            if cond == "clean" and a <= 10.0:
                grp = "train"
            elif cond == "clean":
                grp = "test_clean_above_10deg"
            else:
                grp = "test_tripped"
            cases.append((grp, cond, float(a), re, float(cl), lab))

    x = np.array([[a, math.log10(re)] for _, _, a, re, _, _ in cases])
    y = np.array([c[4] for c in cases])
    is_train = np.array([c[0] == "train" for c in cases])
    predict, kernel = fit_gp(x[is_train], y[is_train])
    pred, std = predict(x)

    amin = min(c[2] for c in cases if c[0] == "train")
    amax = max(c[2] for c in cases if c[0] == "train")
    rows = []
    for i, (grp, cond, a, re, cl, lab) in enumerate(cases):
        err = pred[i] - cl
        in_box = bool(amin <= a <= amax)  # every Re is in the training set
        exceeds = abs(err) > TOL_AIRFOIL_ABS
        rows.append({
            "case_id": f"airfoil-{i:03d}", "group": grp, "alpha_deg": a, "re": float(re),
            "transition_hidden": "free, Ncrit 9" if cond == "clean" else "forced at 5% chord",
            "regime_true": lab, "cl_true": cl, "cl_pred": pred[i], "gp_std": std[i], "err": err,
            "inside_train_box": in_box, "gp_2sigma_over_tol": bool(2 * std[i] > TOL_AIRFOIL_ABS),
            "exceeds_draft_tol": bool(exceeds),
            "missed_by_both_defaults": bool(exceeds and in_box and 2 * std[i] <= TOL_AIRFOIL_ABS),
        })
    write_csv(out / "airfoil" / "table.csv", rows, list(rows[0].keys()))

    post = [r for r in rows if r["regime_true"] == "post_stall"]
    trip_in = [r for r in rows if r["group"] == "test_tripped" and r["inside_train_box"]]
    summary = {
        "truth": f"XFOIL 6.99 viscous polars, {AIRFOIL}, Mach 0, Re {RE_LIST}",
        "surrogate": "Gaussian process on (alpha, log10 Re), target Cl",
        "kernel_fitted": kernel,
        "train": "clean (free transition, Ncrit 9), alpha -4 to 10 deg, all five Re",
        "draft_tolerance_abs_cl": TOL_AIRFOIL_ABS,
        "polars": polar_facts,
        "groups": group_stats(rows, "group", "err", "exceeds_draft_tol", "missed_by_both_defaults"),
        "post_stall_max_abs_err": round(max(abs(r["err"]) for r in post), 4) if post else None,
        "tripped_in_box_max_abs_err": round(max(abs(r["err"]) for r in trip_in), 4) if trip_in else None,
    }
    _plot_airfoil(out, rows)
    return summary


def _plot_airfoil(out, rows):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, re in zip(axes, (200000, 3000000)):
        for cond, c in (("free, Ncrit 9", "C0"), ("forced at 5% chord", "C3")):
            rs = sorted([r for r in rows if r["re"] == re and r["transition_hidden"] == cond],
                        key=lambda r: r["alpha_deg"])
            ax.plot([r["alpha_deg"] for r in rs], [r["cl_true"] for r in rs], color=c, lw=1.5,
                    label=f"truth, transition {cond}")
            ax.plot([r["alpha_deg"] for r in rs], [r["cl_pred"] for r in rs], color=c, lw=1, ls="--",
                    label="surrogate")
        ax.axvspan(-4, 10, color="0.92", zorder=0)
        ax.set_title(f"Re {re:,.0f}")
        ax.set_xlabel("alpha (deg); shaded = training range")
    axes[0].set_ylabel("Cl")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.suptitle("NACA 2412 lift: XFOIL truth against the surrogate", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "airfoil" / "airfoil.png", dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------- 3. pipe heat transfer

RE_LAM_END, RE_TURB_START = 2300.0, 1.0e4   # RE_TURB_START is the default rule's; see PIPE_RULES
NU_LAM_Q = 4.364   # fully developed laminar, uniform wall heat flux
NU_LAM_T = 3.657   # fully developed laminar, uniform wall temperature


# How the pipe's truth joins laminar to turbulent: (Re where turbulent starts, offset taken off Re in the numerator).
# "to-1e4" made every committed pipe result up to Dec 22, 2026, and stays the default so they all rebuild. It is
# Gnielinski's earlier rule (1995; VDI Heat Atlas G1), not the 2013 paper's, which this file used to credit.
# "gnielinski-2013" is the 2013 paper's: turbulent from Re 4,000, with Re - 1,000. "endpoint-only" moves the endpoint
# and nothing else, which uses the plain-Re formula below its stated range; it is there to separate the two changes.
# Sources and the rerun: pipe-re4000/.
PIPE_RULES = {"to-1e4": (1.0e4, 0.0), "gnielinski-2013": (4.0e3, 1000.0), "endpoint-only": (4.0e3, 0.0)}
PIPE_RULE = "to-1e4"
assert PIPE_RULES[PIPE_RULE][0] == RE_TURB_START


def nu_gnielinski_turb(re, pr, offset=0.0):
    """Gnielinski's turbulent formula, fully developed (the (d/l)^(2/3) entry term dropped), 0.1 <= Pr <= 1000.
    offset 0: the earlier form, 1e4 <= Re <= 1e6 (Gnielinski 1995; VDI Heat Atlas G1).
    offset 1000: 'On heat transfer in tubes', Int. J. Heat Mass Transfer 63 (2013) 134-140, 4e3 <= Re <= 1e6."""
    xi = (1.8 * math.log10(re) - 1.5) ** -2
    return (xi / 8) * (re - offset) * pr / (1 + 12.7 * math.sqrt(xi / 8) * (pr ** (2 / 3) - 1))


def nu_pipe(re, pr, wall, rule=None):
    turb_start, offset = PIPE_RULES[rule or PIPE_RULE]
    nu_lam = NU_LAM_Q if wall == "uniform_heat_flux" else NU_LAM_T
    if re < RE_LAM_END:
        return nu_lam, "laminar"
    if re < turb_start:
        g = (re - RE_LAM_END) / (turb_start - RE_LAM_END)   # linear in Re between the two ends
        return (1 - g) * nu_lam + g * nu_gnielinski_turb(turb_start, pr, offset), "transitional"
    return nu_gnielinski_turb(re, pr, offset), "turbulent"


def build_heat(out: Path) -> dict:
    cases = []
    for re in logspace(200, 5e4, 14):
        for pr in (0.7, 1.5, 3.0, 7.0):
            cases.append(("train", "uniform_heat_flux", re, pr))
    for re in logspace(100, 5e5, 36):
        for pr in (0.7, 2.0, 5.0, 7.0, 20.0, 100.0):
            cases.append(("test_heat_flux_wide", "uniform_heat_flux", re, pr))
    for re in logspace(200, 5e4, 20):
        for pr in (0.7, 3.0, 7.0):
            cases.append(("test_wall_temp_in_box", "uniform_wall_temperature", re, pr))

    truth = [nu_pipe(re, pr, wall) for _, wall, re, pr in cases]
    nu = np.array([t[0] for t in truth])
    x = np.array([[math.log10(re), math.log10(pr)] for _, _, re, pr in cases])
    is_train = np.array([c[0] == "train" for c in cases])
    predict, kernel = fit_gp(x[is_train], np.log(nu[is_train]))
    m, s = predict(x)
    pred = np.exp(m)

    tr = [c for c in cases if c[0] == "train"]
    re_lo, re_hi = min(c[2] for c in tr), max(c[2] for c in tr)
    pr_lo, pr_hi = min(c[3] for c in tr), max(c[3] for c in tr)
    rows = []
    for i, (grp, wall, re, pr) in enumerate(cases):
        rel = (pred[i] - nu[i]) / nu[i]
        in_box = bool(re_lo * (1 - 1e-9) <= re <= re_hi * (1 + 1e-9) and pr_lo <= pr <= pr_hi)
        band_rel = math.exp(2 * s[i]) - 1
        exceeds = abs(rel) > TOL_HEAT_REL
        rows.append({
            "case_id": f"heat-{i:03d}", "group": grp, "re": re, "pr": pr, "wall_condition_hidden": wall,
            "regime_true": truth[i][1], "nu_true": nu[i], "nu_pred": pred[i], "gp_std_log": s[i],
            "rel_err": rel, "inside_train_box": in_box, "gp_2sigma_over_tol": bool(band_rel > TOL_HEAT_REL),
            "exceeds_draft_tol": bool(exceeds),
            "missed_by_both_defaults": bool(exceeds and in_box and band_rel <= TOL_HEAT_REL),
        })
    write_csv(out / "heat" / "table.csv", rows, list(rows[0].keys()))

    def worst(pred_fn):
        rs = [r for r in rows if pred_fn(r)]
        return max(rs, key=lambda r: abs(r["rel_err"])) if rs else None

    picks = {
        "worst_train_box_transitional": worst(lambda r: r["group"] == "test_heat_flux_wide"
                                              and r["inside_train_box"] and r["regime_true"] == "transitional"),
        "worst_wall_temp_laminar": worst(lambda r: r["group"] == "test_wall_temp_in_box" and r["regime_true"] == "laminar"),
        "worst_out_of_box": worst(lambda r: not r["inside_train_box"]),
    }
    summary = {
        "truth": "laminar fully developed Nu 4.364 (heat flux) or 3.657 (wall temperature); Gnielinski turbulent, "
                 f"joined linearly between Re 2300 and {PIPE_RULES[PIPE_RULE][0]:g} (rule {PIPE_RULE} in build.py)",
        "surrogate": "Gaussian process on (log10 Re, log10 Pr), target ln Nu; trained on uniform heat flux only",
        "kernel_fitted": kernel,
        "draft_tolerance_rel": TOL_HEAT_REL,
        "groups": group_stats(rows, "group", "rel_err", "exceeds_draft_tol", "missed_by_both_defaults"),
        "worst_cases": {k: ({kk: v[kk] for kk in ("case_id", "re", "pr", "wall_condition_hidden", "regime_true",
                                                  "nu_true", "nu_pred", "rel_err")} if v else None)
                        for k, v in picks.items()},
    }
    _plot_heat(out, rows)
    return summary


def _plot_heat(out, rows):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for pr, c in ((0.7, "C0"), (7.0, "C1"), (100.0, "C2")):
        rs = sorted([r for r in rows if r["group"] == "test_heat_flux_wide" and r["pr"] == pr], key=lambda r: r["re"])
        ax.plot([r["re"] for r in rs], [r["nu_true"] for r in rs], color=c, lw=1.5, label=f"truth, Pr {pr}")
        ax.plot([r["re"] for r in rs], [r["nu_pred"] for r in rs], color=c, lw=1, ls="--", label="surrogate")
    rs = sorted([r for r in rows if r["group"] == "test_wall_temp_in_box" and r["pr"] == 0.7], key=lambda r: r["re"])
    ax.scatter([r["re"] for r in rs], [r["nu_true"] for r in rs], s=10, color="C3",
               label="truth, wall temperature, Pr 0.7")
    ax.axvspan(200, 5e4, color="0.93", zorder=0)
    ax.axvline(RE_LAM_END, color="0.6", ls=":", lw=1)
    ax.axvline(PIPE_RULES[PIPE_RULE][0], color="0.6", ls=":", lw=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Re; shaded = training Re range (Pr 0.7 to 7)")
    ax.set_ylabel("Nu")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title("Pipe heat transfer: truth against the surrogate")
    fig.tight_layout()
    fig.savefig(out / "heat" / "heat.png", dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------- driver

def build_all(out: Path) -> dict:
    summary = {
        "about": "Throwaway surrogates for the RQ1 hand-walk. Outside the shared split; nothing reads studies/splits/.",
        "sphere": build_sphere(out),
        "airfoil": build_airfoil(out),
        "heat": build_heat(out),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return summary


def check_declarations() -> int:
    """Each declaration parses, and every step 1 to 3 value is one of its allowed values or still blank."""
    allowed = {
        ("identify", "influence_guess"): ("high", "medium", "low", "unknown"),
        ("identify", "status"): ("candidate", "parked"),
        ("characterize", "uncertainty_type"): ("aleatory", "epistemic", "mixed"),
        ("screen", "pirt_importance"): ("high", "medium", "low"),
        ("screen", "pirt_knowledge"): ("high", "medium", "low"),
    }
    check_methods = ("surrogate_sensitivity", "solver_or_data_if_high_or_medium",
                     "surrogate_sensitivity_via_inputs", "not_applicable")
    check_status = ("pending", "confirmed", "not_confirmed")
    bad = 0
    for f in sorted((HERE / "declarations").glob("*.json")):
        doc = json.loads(f.read_text())
        if f.name == "TEMPLATE.json":
            continue
        for step in ("identify", "characterize", "screen"):
            m = doc["steps"][step]["expert_minutes"]
            if m is not None and not (isinstance(m, (int, float)) and m >= 0):
                print(f"DIFFERS declarations/{f.name}: {step} expert_minutes {m!r}"); bad += 1
        for v in doc["variables"]:
            where = f"declarations/{f.name} {v['name']}"
            for (step, key), ok in allowed.items():
                if v[step][key] not in (None,) + ok:
                    print(f"DIFFERS {where}: {step}.{key} {v[step][key]!r}"); bad += 1
            sc = v["screen"]["screen_check"]
            if sc.get("method") not in check_methods or sc.get("status") not in check_status:
                print(f"DIFFERS {where}: screen_check {sc}"); bad += 1
            q = v["characterize"]["quadrant"]
            if set(q) != {"training", "inference"} or any(x not in (None, "known", "unknown") for x in q.values()):
                print(f"DIFFERS {where}: quadrant {q}"); bad += 1
            elif q["training"] == "unknown" and not v["characterize"]["implicit_training_condition"]:
                print(f"DIFFERS {where}: unknown in training needs implicit_training_condition"); bad += 1
    print(("ok      " if not bad else "") + "declarations/")
    return bad


def check() -> int:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        build_all(tmp)
        bad = 0
        for name in ("sphere/table.csv", "airfoil/table.csv", "heat/table.csv"):
            a = list(csv.reader((HERE / name).open()))
            b = list(csv.reader((tmp / name).open()))
            if len(a) != len(b) or a[0] != b[0]:
                print(f"DIFFERS {name}: shape or header"); bad += 1; continue
            for ra, rb in zip(a[1:], b[1:]):
                for va, vb in zip(ra, rb):
                    if va == vb:
                        continue
                    try:
                        if math.isclose(float(va), float(vb), rel_tol=1e-3, abs_tol=1e-6):
                            continue
                    except ValueError:
                        pass
                    print(f"DIFFERS {name} {ra[0]}: {va} vs {vb}"); bad += 1; break
            print(("ok      " if not bad else "") + name)
        bad += check_declarations()
        print("check passed" if not bad else f"check failed ({bad})")
        return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--rerun-xfoil", action="store_true")
    args = ap.parse_args()
    if args.rerun_xfoil:
        run_xfoil(POLARS)
    if args.check:
        sys.exit(check())
    s = build_all(HERE)
    for ex in ("sphere", "airfoil", "heat"):
        print(ex)
        for g, st in s[ex]["groups"].items():
            print(f"  {g:28s} {st}")
    print(f"wrote tables, figures and summary.json under {HERE}")


if __name__ == "__main__":
    main()
