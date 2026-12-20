"""Step 4 for work package E: drag error against isolation score, with stated bounds.

    python studies/drivaerml/domain_check_analysis.py --predictions results/predictions.jsonl \
        [--reference DIR/domain_reference.npz] --out DIR

Follows domain-check-prereg.md, fixed 2026-12-10 before any held-out result existed:
large error = |error| > 10 drag counts; order-statistic bound per set; a straight-line trend with a
jackknife+ margin at alpha 0.05; "flat" if the slope's 95% bootstrap interval contains zero; zones
from the scores alone; misses and false flags of the check itself.

Scores: the training-only score from --reference if given, else the authors' published ood_score
(pinned splits/chamfer_metrics.csv). Writes DIR/analysis.json, DIR/analysis.txt and, if matplotlib
is installed, DIR/error_vs_isolation.png.
"""
import argparse
import json
import math
import pathlib
import sys

import numpy as np
from scipy import stats

HERE = pathlib.Path(__file__).resolve().parent
LARGE_COUNTS = 10.0
ALPHA = 0.05
BOOT, BOOT_SEED = 2000, 0
# Coverage stated next to the 99%-confidence figure. The subgroup has none: with 22 cars its real
# strength is 81.11% coverage at 99% confidence, and that is the only figure given for it.
SET_Q = {"in_range": 0.90, "out_of_range": 0.95, "subgroup": None, "all": 0.95}
# Sensitivity: the most isolated car by the authors' score sits far past the rest, so the trend is
# also fitted without it (Vishnu, 2026-12-10, before the data). The all-car trend stays primary.
DROP = "run_393"
IN, BEYOND, NA = "inside the measured range", "beyond the measured range, inside the tested range", "not assessed"


def order_stat(n, q, conf=0.99):
    """Bound = the set's largest value. Chance it covers >= q of the population; coverage at conf."""
    return {"n": n, "coverage": q, "confidence": None if q is None else 1 - q ** n,
            "coverage_at_99": (1 - conf) ** (1 / n),
            "one_new_car": n / (n + 1)}


def fit(x, y):
    b, a = np.polyfit(x, y, 1)
    return a, b


def jackknife_plus(x, y, x0, alpha=ALPHA):
    """Jackknife+ interval (Barber et al. 2021) for a straight-line fit, at each point of x0."""
    x, y, x0 = np.asarray(x, float), np.asarray(y, float), np.atleast_1d(np.asarray(x0, float))
    n = len(x)
    keep = np.ones(n, bool)
    pred0, resid = np.empty((n, len(x0))), np.empty(n)
    for i in range(n):
        keep[i] = False
        a, b = fit(x[keep], y[keep])
        keep[i] = True
        resid[i] = abs(y[i] - (a + b * x[i]))
        pred0[i] = a + b * x0
    k_hi = math.ceil((1 - alpha) * (n + 1))
    k_lo = math.floor(alpha * (n + 1))
    if k_hi > n or k_lo < 1:
        raise ValueError(f"too few cars ({n}) for alpha {alpha}")
    hi = np.sort(pred0 + resid[:, None], axis=0)[k_hi - 1]
    lo = np.sort(pred0 - resid[:, None], axis=0)[k_lo - 1]
    return lo, hi


def slope_ci(x, y, boot=BOOT, seed=BOOT_SEED):
    x, y = np.asarray(x, float), np.asarray(y, float)
    rng = np.random.default_rng(seed)
    s = []
    for _ in range(boot):
        i = rng.integers(0, len(x), len(x))
        if np.ptp(x[i]) > 0:
            s.append(fit(x[i], y[i])[1])
    return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


def zone(score, in_max, tested_max):
    return IN if score <= in_max else BEYOND if score <= tested_max else NA


def failures(score, err, in_max, large=LARGE_COUNTS):
    score, err = np.asarray(score, float), np.abs(np.asarray(err, float))
    inside, big = score <= in_max, err > large
    return {"cars": int(len(score)), "inside": int(inside.sum()), "large": int(big.sum()),
            "misses_inside_and_large": int((inside & big).sum()),
            "false_flags_outside_not_large": int((~inside & ~big).sum())}


def analyze(rows, score, split, score_name):
    """rows: predictions.jsonl lines. score: run ID -> isolation score. split: split.json."""
    err = {r["run"]: abs(float(r["error_counts"])) for r in rows}
    sets = {"in_range": split["in_range"], "out_of_range": split["out_of_range"],
            "subgroup": split["subgroup_outside_parameter_box"]["runs"]}
    sets["all"] = sets["in_range"] + sets["out_of_range"]
    missing = [r for r in sets["all"] if r not in err]
    x = np.array([score[r] for r in sets["all"] if r in err])
    y = np.array([err[r] for r in sets["all"] if r in err])
    in_max = max(score[r] for r in sets["in_range"])
    tested_max = float(x.max())
    out = {"score": score_name, "large_counts": LARGE_COUNTS, "missing_runs": missing,
           "zones": {"inside_up_to": in_max, "tested_up_to": tested_max, "status": "measured"}}
    out["bounds"] = {}
    for name, runs in sets.items():
        e = [err[r] for r in runs if r in err]
        if not e:
            continue
        o = order_stat(len(e), SET_Q[name])
        o.update({"bound_counts": max(e), "median_counts": float(np.median(e)), "large": sum(v > LARGE_COUNTS for v in e),
                  "status": "measured" if name == "in_range" else "measured on these cars; estimate for a new car"})
        out["bounds"][name] = o
    out["trend"] = trend(x, y)
    keep = np.array([r != DROP for r in sets["all"] if r in err])
    out["trend_without_" + DROP[4:]] = trend(x[keep], y[keep]) if (~keep).any() else None
    out["check_failures"] = {name: failures([score[r] for r in runs if r in err], [err[r] for r in runs if r in err],
                                            in_max) for name, runs in sets.items() if name != "in_range"}
    out["check_failures"]["status"] = "measured"
    out["check_failures"]["changed_side"] = sorted(
        [r for r in sets["in_range"] if score[r] > in_max] + [r for r in sets["out_of_range"] if score[r] <= in_max],
        key=lambda r: int(r[4:]))
    return out, x, y, sets, err


def trend(x, y):
    lo, hi = slope_ci(x, y)
    a, b = fit(x, y)
    rho, p = stats.spearmanr(x, y)
    flat = lo <= 0 <= hi
    grid = np.linspace(x.min(), x.max(), 50)
    jl, jh = jackknife_plus(x, y, grid)
    return {"cars": int(len(x)), "intercept": float(a), "slope_counts_per_unit_score": float(b),
            "slope_ci95": [lo, hi], "flat": bool(flat), "spearman_rho": float(rho), "spearman_p": float(p),
            "grid": grid.tolist(), "upper": jh.tolist(), "lower": jl.tolist(), "alpha": ALPHA, "status": "estimate",
            "reading": "the score does not predict error in this data; use the zone's order-statistic bound"
                       if flat else "the score predicts error; the upper line is a new car's bound at its own "
                       "score (estimate)"}


def bound_for(s, result):
    """A new car's zone and bound at score s, from analysis.json."""
    z = result["zones"]
    name = zone(s, z["inside_up_to"], z["tested_up_to"])
    if name == NA:
        return {"zone": NA, "bound_counts": None, "status": "not assessed",
                "why": "more isolated than every car tested"}
    if name == IN:
        b = result["bounds"]["in_range"]
        return {"zone": IN, "bound_counts": b["bound_counts"], "status": "measured",
                "why": f"largest error of the {b['n']} in-range cars: covers {b['coverage']:.0%} of such cars "
                       f"with {b['confidence']:.2%} confidence"}
    t = result["trend"]
    if t["flat"]:
        b = result["bounds"]["out_of_range"]
        return {"zone": BEYOND, "bound_counts": b["bound_counts"], "status": "estimate",
                "why": f"trend is flat; largest error of the {b['n']} out-of-range cars"}
    return {"zone": BEYOND, "bound_counts": float(np.interp(s, t["grid"], t["upper"])), "status": "estimate",
            "why": f"jackknife+ upper line at alpha {t['alpha']} (coverage at least {1 - 2 * t['alpha']:.0%})"}


def report(o):
    L = [f"Step 4, work package E: drag error against isolation score ({o['score']})",
         f"Large error: more than {o['large_counts']:.0f} drag counts (fixed 2026-12-10, before the data)."]
    if o["missing_runs"]:
        L.append(f"Missing from predictions: {len(o['missing_runs'])} cars: {', '.join(o['missing_runs'])}")
    z = o["zones"]
    L.append(f"Zones (measured): inside up to {z['inside_up_to']:.6f}; tested up to {z['tested_up_to']:.6f}; "
             "beyond that, not assessed.")
    L.append("Bound per set: the largest absolute error in the set (order statistics, no distribution assumed).")
    for name, b in o["bounds"].items():
        strength = (f"covers {b['coverage_at_99']:.2%} at 99% confidence" if b["coverage"] is None else
                    f"covers {b['coverage']:.0%} at {b['confidence']:.2%} confidence "
                    f"({b['coverage_at_99']:.2%} at 99%)")
        L.append(f"  {name:13s} n={b['n']:3d}  bound {b['bound_counts']:6.1f} counts  median {b['median_counts']:5.1f}  "
                 f"large {b['large']:3d}  {strength}  [{b['status']}]")
    t0, t1 = o["trend"], o.get("trend_without_" + DROP[4:])
    for title, t in ((f"all {t0['cars']} cars (primary)", t0), (f"without {DROP}", t1)):
        if t is None:
            L.append(f"Trend, {title}: {DROP} not in the predictions.")
            continue
        L.append(f"Trend, {title} (estimate): |error| = {t['intercept']:.2f} + {t['slope_counts_per_unit_score']:.1f}"
                 f" x score; slope 95% bootstrap interval [{t['slope_ci95'][0]:.1f}, {t['slope_ci95'][1]:.1f}]; "
                 f"Spearman rho {t['spearman_rho']:.3f} (p {t['spearman_p']:.3g}).")
        L.append(f"  {'FLAT' if t['flat'] else 'NOT FLAT'}: {t['reading']}.")
        L.append(f"  Jackknife+ upper margin at its most isolated car ({t['grid'][-1]:.6f}): "
                 f"{t['upper'][-1]:.1f} counts (estimate).")
    if t1 is not None and t0["flat"] != t1["flat"]:
        L.append(f"  The two fits disagree on flat: the trend's shape rests on {DROP} alone.")
    L.append("How the check fails (measured):")
    for name, f in o["check_failures"].items():
        if isinstance(f, dict):
            L.append(f"  {name:13s} cars {f['cars']:3d}  placed inside {f['inside']:3d}  "
                     f"misses (inside, large error) {f['misses_inside_and_large']:3d}  "
                     f"false flags (outside, not large) {f['false_flags_outside_not_large']:3d}")
    ch = o["check_failures"]["changed_side"]
    L.append(f"  cars whose side differs from their set: {len(ch)}" + (f": {', '.join(ch)}" if ch else ""))
    return "\n".join(L) + "\n"


def plot(path, o, sets, score, err):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for name, c, m in (("in_range", "#2a6fb0", "o"), ("out_of_range", "#c2552b", "s")):
        rs = [r for r in sets[name] if r in err]
        ax.scatter([score[r] for r in rs], [err[r] for r in rs], s=18, c=c, marker=m, label=f"{name} ({len(rs)})")
    sub = [r for r in sets["subgroup"] if r in err]
    ax.scatter([score[r] for r in sub], [err[r] for r in sub], s=60, facecolors="none", edgecolors="k",
               label=f"outside parameter box ({len(sub)})")
    t = o["trend"]
    ax.plot(t["grid"], t["upper"], "k--", lw=1, label="jackknife+ upper, all cars (estimate)")
    t1 = o.get("trend_without_" + DROP[4:])
    if t1:
        ax.plot(t1["grid"], t1["upper"], "k:", lw=1, label=f"jackknife+ upper, without {DROP} (estimate)")
    ax.axhline(o["large_counts"], color="grey", lw=0.8, ls=":", label=f"large: {o['large_counts']:.0f} counts")
    ax.axvline(o["zones"]["inside_up_to"], color="grey", lw=0.8)
    ax.axvline(o["zones"]["tested_up_to"], color="grey", lw=0.8)
    ax.set_xlabel(f"isolation score ({o['score']})")
    ax.set_ylabel("absolute drag error (counts)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--reference", help="domain_reference.npz; default: the authors' published score")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    split = json.loads((HERE / "split.json").read_text())
    rows = [json.loads(line) for line in open(args.predictions) if line.strip()]
    if args.reference:
        z = np.load(args.reference)
        score = {f"run_{r}": float(s) for r, s in zip(z["all_runs"], z["train_only_scores"])}
        name = "training-only score: 10 nearest of the 339 training cars"
    else:
        sys.path.insert(0, str(HERE))
        from build_domain_reference import authors_scores
        score = {f"run_{r}": float(v["ood_score"]) for r, v in authors_scores().items()}
        name = "authors' ood_score: 10 nearest of all 483 other public cars"
    o, _, _, sets, err = analyze(rows, score, split, name)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "analysis.json").write_text(json.dumps(o, indent=1) + "\n")
    text = report(o)
    (out / "analysis.txt").write_text(text)
    print(text, end="")
    print("plot:", "written" if plot(out / "error_vs_isolation.png", o, sets, score, err) else "matplotlib missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
