# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The learning curve (D-111): how well a small drag and downforce model predicts cases it has not
seen, as the batch's finished cases land. It answers one question early: is the error still falling
with more cases, or has it stalled, and how far is it from the CFD's own noise?

It reads forces only, no fields, so it is light: seconds on a laptop, and it needs none of the
geometry packages.

    python -m cfd.learning_curve collect <root> <cases.json>
        # on the machine that runs the batch. Reads <root>/dataset/<case>/summary.json as the batch
        # keeps them and writes one small file: each planned case's state, and, for training cases
        # only, its parameters, average drag and downforce and their error bars. Needs Python and
        # numpy only (what the batch itself needs). The file holds no path and no name.
    python -m cfd.learning_curve curve <root or cases.json> <out_dir> [--step 30]
        # anywhere with numpy, scikit-learn and matplotlib. Prints a short summary and writes
        # learning-curve.txt, learning-curve.json and learning-curve.png in <out_dir>.
    python -m cfd.learning_curve send <root> <folder>
        # both at once, for the batch's own machine: writes cases.json into <folder> (a synced
        # folder), and, only when the finished training cases have changed since the curve there
        # was written, the three learning-curve files beside it. Where scikit-learn or matplotlib
        # is missing it writes cases.json alone and says so; it installs nothing.
    python -m cfd.learning_curve made-up <root> --first 120
        # stand-in cases with made-up forces, in the batch's own summary.json layout, to try the
        # two commands above. Refuses a folder that holds a real case.

What it does, and where each choice comes from:

- **Cases.** The plan's training rows (design.csv, split "train") that are finished and not marked
  excluded (batch.py done and excluded; D-105), in run order. A reserve case that replaced a
  rejected one takes its place (rejected.json, as cfd/field_model.py slot_case does). The held-out
  rows (test_in, test_out) stay closed: their forces are never read here, only whether they are
  finished (docs/shared-split-spec.md).
- **Model.** The repository's own: one Gaussian process per force, kernel a constant times Matern
  5/2 with one length per input plus white noise, inputs scaled by the training ranges
  (cfd/field_model.py _kernel and unit; field-model.md calls these two "forces alone").
- **Held-out error.** At each size n the first n training cases in run order are split into
  CV_FOLDS folds; each fold is predicted by a model fitted to the others, so every case is
  predicted once by a model that never saw it (cfd/field_model.py cv_ratio does the same). Because
  the sizes are the first n cases, a point on the curve does not move when later cases land.
- **Beside it.** (1) The error of predicting the mean of the other folds: a model no better than
  that has learned nothing. (2) The CFD's own noise: the root mean square of the cases' standard
  errors under the average rule (D-105). Held-out error cannot go below it, since the answers it
  is scored against carry that noise. (3) The tier T of the study's primary quantity, downforce
  area (studies/domains/racecar.json, a labeled default), and the share of held-out cases whose
  error is inside it. Drag has no tier and is shown without one.
- **No pass line.** Nothing here says "enough". The numbers are set beside the noise and the tier
  for a reader to judge.
- **Marked sizes.** A size under 10 cases per input is marked: that is the informal rule for a
  first computer experiment that Loeppky, Sacks and Welch (2009) examine (L-16). It marks, it does
  not stop.
- **Projection.** With three sizes or more, a power law through the model's error gives a
  projected error at the plan's full training count. Learning curves often follow a power law but
  not always (Viering and Loog, L-17), and this one cannot know about the noise floor, so it is
  printed as a projection and never as a result.
"""

import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from carscript.dims import PARAMS  # noqa: E402
from cfd.speed import U_INF  # noqa: E402

NAMES = list(PARAMS)
CV_FOLDS = 5                 # as cfd/field_model.py CV_FOLDS (scikit-learn's own default)
STEP = 30                    # sizes 30, 60, 90, ...: where the curve is read, not a limit
PER_INPUT = 10               # L-16: about ten runs per input for a first computer experiment
RHO = 1.2                    # kg/m^3, cfd/case.py RHO (read here without the case writer's imports)
DOMAIN = HERE.parent / "domains" / "racecar.json"
SCHEMA = "racecar-learning-curve-cases@1"
FORCES = (("downforce", "CLA_m2", "downforce area"), ("drag", "CDA_m2", "drag area"))
HELD_OUT_NOTE = "state only: the forces of test_in and test_out cases are not read (docs/shared-split-spec.md)"


# ---------------------------------------------------------------------------------- collect ---
def plan(design=None):
    """design.csv in run order."""
    with open(design or HERE / "design.csv") as f:
        return sorted(csv.DictReader(f), key=lambda r: int(r["run_order"]))


def _json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def slot_case(data_root, cid):
    """The case that fills a planned case's place: itself, or the reserve case the batch ran
    instead (rejected.json, replaced_by), followed to the end. As cfd/field_model.py slot_case."""
    seen = set()
    while cid not in seen:
        seen.add(cid)
        nxt = (_json(Path(data_root) / cid / "rejected.json") or {}).get("replaced_by")
        if not nxt:
            break
        cid = nxt
    return cid


def collect(root, design=None):
    """One record per planned case. Training cases that are finished carry their numbers; held-out
    cases carry their state only."""
    data_root = Path(root) / "dataset"
    cases = []
    for r in plan(design):
        cid = slot_case(data_root, r["case_id"])
        s = _json(data_root / cid / "summary.json")
        rec = {"run_order": int(r["run_order"]), "plan_case": r["case_id"], "case_id": cid, "split": r["split"]}
        if s and s.get("kept_files_verified"):                       # batch.py done
            rec["state"] = "excluded" if s.get("excluded") else "finished"
        elif (data_root / cid / "failed.json").exists():
            rec["state"] = "failed"
        elif (data_root / cid / "rejected.json").exists():
            rec["state"] = "rejected, no replacement"
        else:
            rec["state"] = "not run"
        if rec["state"] in ("finished", "excluded") and r["split"] == "train":
            av, f = s.get("average") or {}, (s.get("forces") or {}).get("all") or {}
            rec.update(
                params={n: float(s["params"][n]) for n in NAMES}, h0_m=s.get("h0_m"),
                speed=float(s.get("freestream_speed", U_INF)), made_up="made_up" in s,
                excluded=s.get("excluded"), iterations=av.get("last_iteration"),
                CLA_m2=f.get("CLA_m2"), CDA_m2=f.get("CDA_m2"),
                se_CLA_m2=(av.get("downforce") or {}).get("se_m2"), se_CDA_m2=(av.get("drag") or {}).get("se_m2"),
                checks_failed=sorted(k for k, v in (s.get("checks") or {}).items() if k != "all_pass" and not v))
        cases.append(rec)
    return {"schema": SCHEMA, "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "planned": len(cases), "planned_training": sum(c["split"] == "train" for c in cases),
            "held_out": HELD_OUT_NOTE, "cases": cases}


def write_whole(path, text):
    """Replace a file in one step, so a syncing folder never sees half of it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load(source):
    """The cases file, or a batch root read on the spot."""
    source = Path(source)
    if source.is_dir():
        return collect(source)
    d = json.loads(source.read_text())
    if d.get("schema") != SCHEMA:
        raise ValueError(f"{source.name} is not a cases file written by 'collect' ({SCHEMA})")
    return d


# ------------------------------------------------------------------------------------ curve ---
def unit(params):
    """Each parameter as -1..1 over its training range. As cfd/field_model.py unit."""
    return [(float(params[n]) - sum(PARAMS[n]["train"]) / 2) / ((PARAMS[n]["train"][1] - PARAMS[n]["train"][0]) / 2)
            for n in NAMES]


def _kernel(d):
    """As cfd/field_model.py _kernel, the kernel of this repository's other surrogates."""
    import numpy as np
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
    return ConstantKernel() * Matern(length_scale=np.ones(d), nu=2.5) + WhiteKernel()


def tier():
    """(T in m^2, its name) of the study's primary quantity, or (None, None) where the file is absent."""
    d = _json(DOMAIN)
    if not d or d.get("quantity") != "downforce area":
        return None, None
    return float(d["tiers"][d["primary_tier"]]), d["primary_tier"]


def sizes_for(n, step=STEP):
    """step, 2 step, ... up to n, and n itself: the newest read always uses every case there is."""
    out = list(range(step, n + 1, step))
    return out if out and out[-1] == n else out + [n]


def held_out(x, y):
    """(prediction of each case by a model fitted without its fold, the mean of the other folds,
    number of fits that raised a convergence warning). Folds as cfd/field_model.py cv_ratio."""
    import warnings

    import numpy as np
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.model_selection import KFold
    pred, mean, warned = np.empty(len(y)), np.empty(len(y)), 0
    for tr, te in KFold(CV_FOLDS, shuffle=True, random_state=0).split(x):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always", ConvergenceWarning)
            gp = GaussianProcessRegressor(_kernel(x.shape[1]), normalize_y=True, random_state=0).fit(x[tr], y[tr])
            pred[te] = gp.predict(x[te])
        warned += bool(w)
        mean[te] = y[tr].mean()
    return pred, mean, warned


def _rms(v):
    import numpy as np
    return float(np.sqrt(np.mean(np.square(v))))


def projection(ns, errs, at):
    """A power law through (n, error), read at `at`; None with fewer than three sizes."""
    import numpy as np
    pts = [(n, e) for n, e in zip(ns, errs) if e > 0]
    if len(pts) < 3:
        return None
    b, a = np.polyfit(np.log([p[0] for p in pts]), np.log([p[1] for p in pts]), 1)
    return {"at_cases": at, "error_m2": float(math.exp(a) * at**b), "exponent": float(b),
            "note": "a power law through the sizes above (L-17): a projection, not a result; it knows nothing of the noise floor"}


def curve(cases_file, step=STEP):
    """The whole report as a dictionary."""
    import numpy as np
    cases = cases_file["cases"]
    train = [c for c in cases if c["split"] == "train"]
    use = [c for c in train if c["state"] == "finished"]
    held = [c for c in cases if c["split"] != "train"]
    t, t_name = tier()
    rep = {
        "what": "cfd/learning_curve.py curve", "cases_written_utc": cases_file.get("written_utc"),
        "planned": len(cases), "planned_training": len(train), "training_usable": len(use),
        "training_excluded": [c["case_id"] for c in train if c["state"] == "excluded"],
        "training_failed": [c["case_id"] for c in train if c["state"] == "failed"],
        "training_rejected_no_replacement": [c["case_id"] for c in train if c["state"].startswith("rejected")],
        "held_out_finished_left_closed": sum(c["state"] in ("finished", "excluded") for c in held),
        "model": "Gaussian process per force: constant x Matern 5/2 (one length per input) + white noise, inputs "
                 "scaled by the training ranges (cfd/field_model.py)",
        "check": f"{CV_FOLDS}-fold, each case predicted by a model fitted without its fold",
        "tier_m2": t, "tier_name": t_name, "tier_source": "studies/domains/racecar.json (labeled default); downforce area only",
        "marked_below_cases": PER_INPUT * len(NAMES),
        "made_up": any(c.get("made_up") for c in use), "status": "ok", "sizes": [],
    }
    if use and not all(c.get("made_up") for c in use) and rep["made_up"]:
        rep["status"] = "stopped: made-up and real cases are mixed in this folder"
        return rep
    meshes = sorted({c.get("h0_m") for c in use}, key=lambda v: (v is None, v))
    speeds = sorted({c.get("speed") for c in use})
    rep["mesh_h0_m"], rep["speed_m_s"] = meshes, speeds
    if len(meshes) > 1 or len(speeds) > 1:
        rep["status"] = f"stopped: the finished cases mix mesh sizes {meshes} or speeds {speeds}; one model must not mix them"
        return rep
    if len(use) < CV_FOLDS:
        rep["status"] = (f"too few cases: {len(use)} training case{'s' if len(use) != 1 else ''} finished, and "
                         f"{CV_FOLDS} are the fewest the {CV_FOLDS}-fold check can split")
        return rep
    q = 0.5 * RHO * speeds[0] ** 2
    rep["newtons_per_m2"] = q
    x_all = np.array([unit(c["params"]) for c in use])
    for n in sizes_for(len(use), step):
        row = {"cases": n, "fitted_on": n - math.ceil(n / CV_FOLDS), "marked": n < PER_INPUT * len(NAMES)}
        for name, key, _ in FORCES:
            y = np.array([c[key] for c in use[:n]], float)
            pred, mean, warned = held_out(x_all[:n], y)
            err = pred - y
            se = [c.get("se_" + key) for c in use[:n]]
            f = {"model_error_m2": _rms(err), "mean_only_error_m2": _rms(mean - y),
                 "noise_m2": _rms(se) if all(v is not None for v in se) else None,
                 "largest_error_m2": float(np.abs(err).max()), "spread_of_the_cases_m2": float(y.std(ddof=1)),
                 "fits_with_a_warning": warned}
            if name == "downforce" and t is not None:
                f["share_within_tier"] = float((np.abs(err) <= t).mean())
            row[name] = f
        rep["sizes"].append(row)
    ns = [r["cases"] for r in rep["sizes"]]
    for name, _, _ in FORCES:
        rep["projection_" + name] = projection(ns, [r[name]["model_error_m2"] for r in rep["sizes"]], len(train))
    return rep


def summary(rep):
    """The short text a person reads."""
    out = []
    if rep["made_up"]:
        out.append("MADE-UP CASES: not CFD, not a result about any car.")
    left = [f"{len(rep[k])} {w}" for k, w in (("training_excluded", "excluded"), ("training_failed", "failed"),
                                              ("training_rejected_no_replacement", "rejected with no replacement")) if rep[k]]
    out.append(f"Training cases usable: {rep['training_usable']} of {rep['planned_training']} planned"
               + (f" ({', '.join(left)} left out)" if left else "") + ".")
    if rep["held_out_finished_left_closed"]:
        out.append(f"Held-out cases finished: {rep['held_out_finished_left_closed']}. Left closed, forces not read.")
    if rep["status"] != "ok":
        out.append(rep["status"][0].upper() + rep["status"][1:] + ". No curve yet.")
        return "\n".join(out)
    out.append(f"Mesh {rep['mesh_h0_m'][0]} m. Errors are areas in m² (1 m² = {rep['newtons_per_m2']:.0f} N here).")
    star = False
    for name, _, label in FORCES:
        t = rep["tier_m2"] if name == "downforce" else None
        out.append("")
        out.append(f"{label[0].upper()}{label[1:]}" + (f"  (tier T = {t:.2f} m², a labeled default)" if t else "  (no tier set)"))
        out.append("  cases   model error   mean-only error   CFD noise" + ("   inside T" if t else ""))
        for r in rep["sizes"]:
            f = r[name]
            star |= r["marked"]
            noise = f"{f['noise_m2']:9.3f}" if f["noise_m2"] is not None else "  unknown"
            out.append(f"  {r['cases']:4d}{'*' if r['marked'] else ' '}  {f['model_error_m2']:11.3f}   {f['mean_only_error_m2']:15.3f}   {noise}"
                       + (f"   {100 * f['share_within_tier']:7.0f}%" if t else ""))
        p = rep["projection_" + name]
        noise = rep["sizes"][-1][name]["noise_m2"]
        if p and noise is not None and p["error_m2"] < noise:
            out.append(f"  Projected at {p['at_cases']} cases: at the CFD noise, {noise:.3f} m² (the power law alone says "
                       f"{p['error_m2']:.3f}, which the noise does not allow). A projection, not a result.")
        elif p:
            out.append(f"  Projected at {p['at_cases']} cases: {p['error_m2']:.3f} m². A power-law projection, not a result.")
    out.append("")
    out.append("Model error: root mean square error on cases left out of the fit. Mean-only error: the same for a "
               "model that always answers the average. CFD noise: the cases' own error bars; model error cannot go below it.")
    if star:
        out.append(f"* Under {rep['marked_below_cases']} cases, {PER_INPUT} per input (Loeppky, Sacks and Welch 2009): read with care.")
    return "\n".join(out)


BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"


def plot(rep, path):
    """One picture: a panel per force, error against cases, with the noise and the tier beside it."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator, NullLocator

    ns = [r["cases"] for r in rep["sizes"]]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharex=True)
    for ax, (name, _, label) in zip(axes, FORCES):
        rows = [r[name] for r in rep["sizes"]]
        ax.plot(ns, [f["mean_only_error_m2"] for f in rows], color=ORANGE, lw=2, marker="o", ms=5, label="Always answer the average")
        ax.plot(ns, [f["model_error_m2"] for f in rows], color=BLUE, lw=2, marker="o", ms=6, label="Model, on cases left out")
        refs = []
        if all(f["noise_m2"] is not None for f in rows):
            ax.plot(ns, [f["noise_m2"] for f in rows], color=MUTED, lw=1.5, ls="--")
            refs.append((rows[-1]["noise_m2"], "CFD noise"))
        if name == "downforce" and rep["tier_m2"]:
            ax.axhline(rep["tier_m2"], color=MUTED, lw=1.5, ls=":")
            refs.append((rep["tier_m2"], f"Tier T = {rep['tier_m2']:.2f} m²"))
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(subs=(1.0, 2.0, 5.0)))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        for y, text in refs:                       # named at the line's right end, outside the plot
            ax.annotate(text, (1, y), xycoords=("axes fraction", "data"), xytext=(5, 0), textcoords="offset points",
                        va="center", fontsize=9, color=MUTED)
        mark = rep["marked_below_cases"]
        if ns[0] < mark <= ns[-1]:
            ax.axvline(mark, color="#cccccc", lw=1)
            ax.annotate(f"{PER_INPUT} cases per input", (mark, 0.5), xycoords=("data", "axes fraction"), xytext=(3, 0),
                        textcoords="offset points", va="center", rotation=90, fontsize=8, color=MUTED)
        ax.set_title(f"{label[0].upper()}{label[1:]}", loc="left", fontsize=11, color=INK)
        ax.set_xlabel("Training cases finished", color=INK)
        ax.grid(True, which="major", color="#e6e6e6", lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.margins(x=0.08)
    axes[0].set_ylabel("Error, m² (log scale)", color=INK)
    head = "Race car learning curve: error on cases the model did not see"
    fig.suptitle(("MADE-UP CASES, not CFD.  " if rep["made_up"] else "") + head, x=0.01, ha="left", fontsize=12, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, ncol=2, loc="upper left", bbox_to_anchor=(0.005, 0.94))
    fig.tight_layout(rect=(0, 0, 0.91, 0.87), w_pad=7)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def run(source, out, step=STEP):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rep = curve(load(source), step)
    text = summary(rep)
    write_whole(out / "learning-curve.json", json.dumps(rep, indent=1) + "\n")
    write_whole(out / "learning-curve.txt", text + "\n")
    if rep["sizes"]:
        plot(rep, out / "learning-curve.tmp.png")
        os.replace(out / "learning-curve.tmp.png", out / "learning-curve.png")
    return rep, text


def _counts(rep):
    return [rep.get("training_usable"), len(rep.get("training_excluded") or []), len(rep.get("training_failed") or [])]


def send(root, to):
    """collect, then curve if anything changed; one line on what was done. Never raises for a missing package."""
    import importlib.util
    to = Path(to)
    d = collect(root)
    write_whole(to / "cases.json", json.dumps(d, separators=(",", ":")) + "\n")
    train = [c for c in d["cases"] if c["split"] == "train"]
    now = [sum(c["state"] == "finished" for c in train), sum(c["state"] == "excluded" for c in train),
           sum(c["state"] == "failed" for c in train)]
    if _counts(_json(to / "learning-curve.json") or {}) == now:
        return f"send: cases.json written; the curve is up to date ({now[0]} training cases)"
    missing = [m for m in ("numpy", "sklearn", "matplotlib") if importlib.util.find_spec(m) is None]
    if missing:
        return f"send: cases.json written; no curve on this machine ({', '.join(missing)} not installed)"
    run(to / "cases.json", to)
    return f"send: cases.json and the curve written ({now[0]} training cases)"


# ---------------------------------------------------------------------------- made-up cases ---
def made_up_forces(params):
    """A smooth made-up answer in the five parameters: (downforce area, drag area) in m^2. It has a
    curve, a product of two inputs and a kink-free saturation, so a model has something to learn.
    It says nothing about any car."""
    u = unit(params)
    cla = 1.9 - 0.45 * u[0] + 0.20 * u[1] + 0.30 * u[3] + 0.25 * math.tanh(1.5 * u[4]) - 0.20 * u[0] * u[1] - 0.15 * u[0] ** 2
    cda = 1.10 + 0.05 * u[2] + 0.12 * u[3] + 0.03 * u[4] + 0.04 * u[3] ** 2 - 0.03 * u[0]
    return cla, cda


def make_up(root, first, se=(0.012, 0.004), seed=0, h0=0.25):
    """Write the first `first` planned cases as finished, with made-up forces and made-up error bars
    (se: downforce, drag, m^2; each case's answer is moved by a random draw of that size)."""
    import random
    data_root = Path(root) / "dataset"
    real = [p.parent.name for p in data_root.glob("*/summary.json") if "made_up" not in (_json(p) or {"made_up": 1})]
    if real:
        raise SystemExit(f"made-up: {data_root} holds real cases ({', '.join(sorted(real)[:3])}); nothing written")
    rng = random.Random(seed)
    q = 0.5 * RHO * U_INF**2
    for r in plan()[:first]:
        params = {n: float(r[n]) for n in NAMES}
        cla, cda = made_up_forces(params)
        cla, cda = cla + rng.gauss(0, se[0]), cda + rng.gauss(0, se[1])
        s = {"case_id": r["case_id"], "params": params, "freestream_speed": U_INF, "h0_m": h0, "kept_files_verified": True,
             "made_up": "forces from cfd/learning_curve.py made_up_forces: not CFD, not a result about any car",
             "labels": {"forces": "made up", "CFD against reality": "not assessed"}, "split": r["split"], "excluded": None,
             "forces": {"all": {"drag_N": cda * q, "downforce_N": cla * q, "CDA_m2": cda, "CLA_m2": cla}},
             "average": {"rule": "made up", "passes": True, "last_iteration": 2500,
                         "downforce": {"mean_N": cla * q, "se_N": se[0] * q, "se_m2": se[0]},
                         "drag": {"mean_N": cda * q, "se_N": se[1] * q, "se_m2": se[1]}},
             "checks": {"all_pass": True}}
        (data_root / r["case_id"]).mkdir(parents=True, exist_ok=True)
        (data_root / r["case_id"] / "summary.json").write_text(json.dumps(s, indent=1))
    return first


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="one small file with every case's state and the training cases' numbers")
    c.add_argument("root")
    c.add_argument("out")
    v = sub.add_parser("curve", help="the learning curve: summary, numbers and one picture")
    v.add_argument("source", help="a batch root, or the file 'collect' wrote")
    v.add_argument("out")
    v.add_argument("--step", type=int, default=STEP, help=f"sizes at which the curve is read (default {STEP})")
    z = sub.add_parser("send", help="collect, then curve if the finished training cases changed")
    z.add_argument("root")
    z.add_argument("to")
    m = sub.add_parser("made-up", help="stand-in cases with made-up forces")
    m.add_argument("root")
    m.add_argument("--first", type=int, required=True)
    m.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        d = collect(a.root)
        write_whole(a.out, json.dumps(d, separators=(",", ":")) + "\n")
        n = sum(c["state"] == "finished" and c["split"] == "train" for c in d["cases"])
        print(f"collect: {n} training cases with numbers, {d['planned']} planned cases listed")
    elif a.cmd == "curve":
        print(run(a.source, a.out, a.step)[1])
    elif a.cmd == "send":
        print(send(a.root, a.to))
    else:
        print(f"made-up: {make_up(a.root, a.first, seed=a.seed)} made-up cases written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
