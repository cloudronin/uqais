"""Check of the rebuild against the paper's printed frozen rows (appendix D, table 8), at matched surrogate error.

    python check_rebuild.py DATA_FOLDER       a few minutes on 4 cores; writes results/rebuild-check.json

DATA_FOLDER holds three files that are not in this repository. README.md says where to download them and
data.sha256 pins them. The paper's own networks cannot be rerun here, so our small network is stopped at the epoch
whose mean error on held-out cases is nearest the paper's. "Inside" means our mean lies in the printed plus or minus range."""
import csv
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PRINTED = {"airfrans": dict(gmae=.07931, plain=(21.3, 2.4), uniform=(18.2, 3.4), tacr=(15.2, 3.6)),
           "ahmedml": dict(gmae=.01782, plain=(33.1, 3.5), uniform=(33.5, 4.2), tacr=(33.1, 5.0))}
SEEDS = (42, 123, 456, 789, 1011)       # the paper's


def cases(name, data):
    """Inputs, answer, training size, calibration size. The paper's table 15 sizes."""
    if name == "airfrans":
        a = np.genfromtxt(data / "airfrans_forces.csv", delimiter=",")
        return np.nan_to_num(a[:, :7]), a[:, 10], 600, 200
    f = {int(float(r["run"])): float(r[" cd"]) for r in csv.DictReader((data / "ahmedml_force_mom_all.csv").open())}
    geo = list(csv.DictReader((data / "ahmedml_geo_parameters_all.csv").open()))
    keep = [r for r in geo if int(float(r["run"])) in f]
    X = np.array([[float(r[k]) for k in geo[0] if k != "run"] for r in keep])
    return X, np.array([f[int(float(r["run"]))] for r in keep]), 298, 99


def one(job):
    import jax
    import jax.numpy as jnp
    import tacr
    name, seed, data = job
    pr = PRINTED[name]; X, y, ntr, ncal = cases(name, data)
    idx = np.random.default_rng(seed).permutation(len(y))
    tr, rest = idx[:ntr], idx[ntr:]
    mu, sd = X[tr].mean(0), X[tr].std(0); sd[sd == 0] = 1
    Z = (X - mu) / sd
    m, s = y[tr].mean(), y[tr].std()
    best = None
    for ep in (*range(1, 20), *range(20, 201, 10)):
        p = tacr.fit_mlp(Z[tr], (y[tr] - m) / s, seed, ep)
        gh = np.asarray(tacr.predict(p, jnp.asarray(Z))) * s + m
        e = np.abs(gh - y)[rest].mean()
        if best is None or abs(e - pr["gmae"]) < abs(best[0] - pr["gmae"]):
            best = (e, ep, p, gh)
    e, ep, p, gh = best
    tau, res = np.quantile(y[tr], .7), np.abs(gh - y)
    H = np.asarray(tacr.trunk(p, jnp.asarray(Z)))
    near = tacr.prox(gh, tau, s)
    sig = {"plain": np.ones(len(y))}
    for tag, b in (("uniform", 0.0), ("tacr", tacr.BETA)):
        q = tacr.fit_scale(H[tr][None], res[tr][None], near[tr][None], b, jax.random.PRNGKey(seed)[None], tacr.E2)
        sig[tag] = np.asarray(tacr.apply_scale(q, H[None]))[0]
    row = dict(epochs=ep, gmae=e, needs=100 * np.mean((gh > tau)[rest] != (y > tau)[rest]))
    for tag, sg in sig.items():          # 100 deals of calibration and test, mean per seed
        sims, miss = [], []
        for d in range(100):
            r = np.random.default_rng([seed, d]).permutation(rest)
            c, t = r[:ncal], r[ncal:]
            h = tacr.conformal(res[c] / sg[c]) * sg[t]
            sim = np.abs(gh[t] - tau) <= h
            sims.append(sim.mean()); miss.append((~sim & ((gh[t] > tau) != (y[t] > tau))).mean())
        row[tag] = 100 * np.mean(sims); row["miss_" + tag] = 100 * np.mean(miss)
    return row


def main(data):
    for line in (HERE / "data.sha256").read_text().splitlines():
        want, f = line.split()
        if hashlib.sha256((data / f).read_bytes()).hexdigest() != want:
            sys.exit(f"{f} is not the file this check was run on")
    jobs = [(n, s, data) for n in PRINTED for s in SEEDS]
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        rows = list(pool.map(one, jobs))
    out = {}
    for name, pr in PRINTED.items():
        mine = [r for r, j in zip(rows, jobs) if j[0] == name]
        out[name] = {k: dict(mean=float(np.mean([r[k] for r in mine])), sd=float(np.std([r[k] for r in mine])),
                             values=[float(r[k]) for r in mine]) for k in mine[0]}
        for t in ("plain", "uniform", "tacr"):
            c, w = pr[t]; v = out[name][t]
            v["printed"] = [c, w]; v["inside"] = bool(c - w <= v["mean"] <= c + w)
            print(f"{name:9}{t:8} ours {v['mean']:7.3f}   printed {c} +- {w}   {'inside' if v['inside'] else 'OUTSIDE'}")
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/rebuild-check.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
