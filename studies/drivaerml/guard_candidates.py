"""Four candidate guards for E against the current score, as fixed in guard-candidates-prerun.md.

    python studies/drivaerml/guard_candidates.py --predictions results/predictions.jsonl \
        --cache ~/uqais-drivaerml-clouds --out DIR

$0, CPU only. Reads the 145 predictions, two small pinned DrivAerML tables (hash-checked), and the
sampled clouds and distance table made by build_domain_reference.py. Writes DIR/guards.json and
DIR/guards.txt.
"""
import argparse
import csv
import io
import json
import math
import pathlib
import sys

import numpy as np
from scipy import stats
from scipy.spatial import cKDTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import domain_check as dc  # noqa: E402

REV = "5d448b209bf654503c64ce7261c34fa125f46392"
HF = f"https://huggingface.co/datasets/neashton/drivaerml/resolve/{REV}"
TABLES = {"geo": ("geo_parameters_all.csv", "2d4e8b3f166d1facab2a38821af2c3cc1dbba47cfbb7bf0814e3e0bf1fe3e829"),
          "force": ("force_mom_constref_all.csv", "4e9e003da38ccdcacad359451079888361eae221d3c8dad7fd5682250d257865")}
LARGE = 10.0
K = 10
REAR_X = 2.0  # metres, STL frame, before scaling
CLEAR_MORE, ALPHA = 3, 0.05


def table(name):
    import hashlib
    from build_domain_reference import get
    fname, sha = TABLES[name]
    raw = get(f"{HF}/{fname}")
    if hashlib.sha256(raw).hexdigest() != sha:
        raise SystemExit(f"{fname} does not match its pinned SHA-256")
    lines = [x for x in raw.decode().splitlines() if x.strip()]
    return list(csv.DictReader(io.StringIO("\n".join(lines)), skipinitialspace=True))


def pick_threshold(score, large):
    """t maximizing (share of large flagged) - (share of others flagged); flag = score > t. Ties: higher t."""
    score, large = np.asarray(score, float), np.asarray(large, bool)
    s = np.unique(score)
    cands = np.concatenate([[s[0] - 1.0], (s[:-1] + s[1:]) / 2, [s[-1]]])  # s[-1]: flag nothing
    npos, nneg = max(large.sum(), 1), max((~large).sum(), 1)
    best, best_t = -math.inf, None
    for t in sorted(cands, reverse=True):
        f = score > t
        j = (f & large).sum() / npos - (f & ~large).sum() / nneg
        if j > best + 1e-12:
            best, best_t = j, float(t)
    return best_t


def judge(score, large, t):
    score, large = np.asarray(score, float), np.asarray(large, bool)
    f = score > t
    return {"flagged": f, "caught": int((f & large).sum()), "missed": int((~f & large).sum()),
            "false_alarms": int((f & ~large).sum()), "large": int(large.sum()), "cars": int(len(score))}


def _p_greater(b, c):
    return 1.0 if b + c == 0 else float(stats.binomtest(b, b + c, 0.5, alternative="greater").pvalue)


def mcnemar_greater(cand_caught, base_caught):
    """Exact one-sided McNemar on paired catches: is the candidate better? (b, c, p)."""
    a, b_ = np.asarray(cand_caught, bool), np.asarray(base_caught, bool)
    b, c = int((a & ~b_).sum()), int((~a & b_).sum())
    return b, c, _p_greater(b, c)


def extra_needed(b, c, alpha=ALPHA):
    """How many more cars caught only by the candidate would make p < alpha."""
    n = 0
    while _p_greater(b + n, c) >= alpha:
        n += 1
    return n


def knn_mean(d, k=K):
    return float(np.mean(np.sort(np.asarray(d, float))[:k]))


def z_scaler(train_rows):
    x = np.asarray(train_rows, float)
    return x.mean(axis=0), x.std(axis=0, ddof=1)


def rear(points, x_cut=REAR_X):
    return points[points[:, 0] >= x_cut]


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.empty_like(p)
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (len(p) - i) * p[j]))
        adj[j] = run
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--cache", required=True, help="folder from build_domain_reference.py (clouds, matrix)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    split = json.loads((HERE / "split.json").read_text())
    halves = json.loads((HERE / "guard-candidates-halves.json").read_text())
    rows = {r["run"]: r for r in (json.loads(x) for x in open(args.predictions) if x.strip())}
    train = split["train"]
    held = halves["selection"] + halves["test"]
    assert sorted(held) == sorted(rows), "halves and predictions name different cars"
    err = {r: abs(float(rows[r]["error_counts"])) for r in held}
    sgn = {r: float(rows[r]["error_counts"]) for r in held}
    large = {r: err[r] > LARGE for r in held}

    geo_rows = table("geo")
    pkeys = [k for k in geo_rows[0] if k.strip().lower() != "run"]
    geo = {f"run_{int(r['Run'])}": np.array([float(r[k]) for k in pkeys]) for r in geo_rows}
    force = {f"run_{int(r['run'])}": float(r["cd"]) for r in table("force")}
    mean, sd = z_scaler([geo[r] for r in train])
    z = {r: (geo[r] - mean) / sd for r in geo}

    guards, notes = {}, {}
    # Baseline: training-only Chamfer score, from the 484 x 484 table.
    runs = sorted(int(p.stem[4:]) for p in pathlib.Path(args.cache, "clouds").glob("run_*.npz"))
    idx = {f"run_{r}": i for i, r in enumerate(runs)}
    mat = np.load(pathlib.Path(args.cache) / f"matrix_{len(runs)}.npy")
    tr_i = [idx[r] for r in train]
    guards["current: Chamfer, training-only"] = {r: knn_mean(mat[idx[r], tr_i]) for r in held}

    # 1. Predicted drag: distance from the training median, in counts.
    med = float(np.median([force[r] for r in train]))
    guards["1: |predicted Cd - training median|"] = {r: abs(float(rows[r]["cd_predicted"]) - med) * 1000 for r in held}
    ref = np.array([float(rows[r]["cd_reference"]) * 1000 for r in held])
    pred = np.array([float(rows[r]["cd_predicted"]) * 1000 for r in held])
    se = np.array([sgn[r] for r in held])
    desc1 = {}
    for name, x in (("reference Cd", ref), ("predicted Cd", pred)):
        res = stats.linregress(x, se)
        rho, p = stats.spearmanr(x, se)
        desc1[name] = {"slope_signed_error_per_count": float(res.slope), "slope_ci95":
                       [float(res.slope - 1.977 * res.stderr), float(res.slope + 1.977 * res.stderr)],
                       "spearman": float(rho), "p": float(p)}
    desc1["training median Cd counts"] = med * 1000
    notes["1"] = desc1

    # 2. Each parameter: description on all 145; guard = best |z| picked on the selection half.
    ae = np.array([err[r] for r in held])
    d2 = []
    for j, k in enumerate(pkeys):
        rho, p = stats.spearmanr([geo[r][j] for r in held], ae)
        d2.append((k.strip(), float(rho), float(p)))
    adj = holm([x[2] for x in d2])
    notes["2"] = [{"parameter": k, "spearman_abs_error_vs_value": rho, "p": p, "p_holm": float(a)}
                  for (k, rho, p), a in zip(d2, adj)]
    sel = halves["selection"]
    pick = max(range(len(pkeys)), key=lambda j: stats.spearmanr([abs(z[r][j]) for r in sel], [err[r] for r in sel])[0])
    notes["2_picked_on_selection_half"] = pkeys[pick].strip()
    guards[f"2: |z| of {pkeys[pick].strip()}"] = {r: abs(float(z[r][pick])) for r in held}

    # 3. Distance in the 16-parameter space, mean of the 10 nearest training cars.
    zt = np.array([z[r] for r in train])
    tree = cKDTree(zt)
    guards["3: 16-parameter distance"] = {r: float(np.mean(tree.query(z[r], k=K)[0])) for r in held}

    # 4. Rear-only Chamfer, training-only.
    scale = float(np.median([float(np.load(pathlib.Path(args.cache, "clouds", f"run_{r}.npz"))["bbox_diag"])
                             for r in runs]))
    rc = {}
    for r in train + held:
        p = np.load(pathlib.Path(args.cache, "clouds", f"{r}.npz"))["points"]
        rc[r] = rear(p) / np.float32(scale)
    rt = {r: cKDTree(rc[r]) for r in rc}
    notes["4"] = {"rear_cut_x_m": REAR_X, "scale": scale,
                  "rear_points_median": int(np.median([len(rc[r]) for r in rc]))}
    guards["4: rear-only Chamfer, training-only"] = {
        r: knn_mean([dc.chamfer_rms(rc[r], rc[t], rt[r], rt[t]) for t in train]) for r in held}

    # Judge every guard the same way.
    test = halves["test"]
    lt = np.array([large[r] for r in test])
    base_name = "current: Chamfer, training-only"
    out = {"large_counts": LARGE, "halves_seed": halves["seed"], "notes": notes, "guards": {}}
    base_flag = None
    for name, g in guards.items():
        t = pick_threshold([g[r] for r in sel], [large[r] for r in sel])
        jt = judge([g[r] for r in test], lt, t)
        rho_t, p_t = stats.spearmanr([g[r] for r in test], [err[r] for r in test])
        rho_a, p_a = stats.spearmanr([g[r] for r in held], [err[r] for r in held])
        flag = jt.pop("flagged")
        if name == base_name:
            base_flag = flag & lt
        out["guards"][name] = {"threshold": t, **jt, "spearman_test": float(rho_t), "p_test": float(p_t),
                               "spearman_all145": float(rho_a), "p_all145": float(p_a),
                               "_caught": (flag & lt).tolist()}
    b0 = out["guards"][base_name]
    for name, g in out["guards"].items():
        caught = np.array(g.pop("_caught"))
        if name == base_name:
            continue
        b, c, p = mcnemar_greater(caught, base_flag)
        clear = (g["caught"] - b0["caught"] >= CLEAR_MORE and g["false_alarms"] <= b0["false_alarms"] and p < ALPHA)
        g.update({"vs_current": {"caught_only_by_candidate": b, "caught_only_by_current": c, "mcnemar_p": p,
                                 "more_cars_needed_for_p_below_0.05": extra_needed(b, c),
                                 "clearly_better": bool(clear)}})
    out["stop"] = not any(g.get("vs_current", {}).get("clearly_better") for g in out["guards"].values())
    pathlib.Path(args.out).mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out, "guards.json").write_text(json.dumps(out, indent=1) + "\n")
    text = report(out)
    pathlib.Path(args.out, "guards.txt").write_text(text)
    print(text, end="")
    return 0


def report(o):
    L = [f"Guard candidates for E (pre-run: guard-candidates-prerun.md). Large: > {o['large_counts']:.0f} counts.",
         f"Thresholds picked on the selection half (72 cars), judged on the test half (73 cars). All measured.", ""]
    L.append(f"{'guard':42s} {'caught':>6s} {'missed':>6s} {'false al.':>9s} {'rho test':>8s} {'rho 145':>8s}  vs current")
    for name, g in o["guards"].items():
        v = g.get("vs_current")
        vs = ("baseline" if v is None else f"+{v['caught_only_by_candidate']}/-{v['caught_only_by_current']} cars, "
              f"McNemar p {v['mcnemar_p']:.2f}, {'CLEARLY BETTER' if v['clearly_better'] else 'not clearly better'}")
        L.append(f"{name:42s} {g['caught']:3d}/{g['large']:<2d} {g['missed']:6d} {g['false_alarms']:5d}/{g['cars'] - g['large']:<3d} "
                 f"{g['spearman_test']:8.2f} {g['spearman_all145']:8.2f}  {vs}")
    n1 = o["notes"]["1"]
    L += ["", "Candidate 1, description on all 145 (measured): signed error against drag"]
    for k in ("reference Cd", "predicted Cd"):
        d = n1[k]
        L.append(f"  vs {k}: slope {d['slope_signed_error_per_count']:+.3f} counts per count "
                 f"(95% [{d['slope_ci95'][0]:+.3f}, {d['slope_ci95'][1]:+.3f}]), Spearman {d['spearman']:+.2f} (p {d['p']:.2g})")
    L += ["", "Candidate 2, description on all 145 (measured): Spearman of |error| with each parameter"]
    for d in sorted(o["notes"]["2"], key=lambda d: d["p"]):
        L.append(f"  {d['parameter']:22s} {d['spearman_abs_error_vs_value']:+.2f}  p {d['p']:.3f}  Holm p {d['p_holm']:.3f}")
    L.append(f"  guard parameter, picked on the selection half: {o['notes']['2_picked_on_selection_half']}")
    L += ["", f"Stop rule: {'no candidate is clearly better than the current score. Stop.' if o['stop'] else 'a candidate is clearly better.'}"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
