"""UQAIS v0.12, our TACR rebuild and our Available Guardrails rebuild on real data. Needs the files in real-sets.sha256, downloaded by you (README.md).

    python real_sets.py headline DATA [SET ...]    each set's network, 100 deals. drivaerml needs no download
    python real_sets.py vary DATA SET:KIND:PART    another surrogate, trained on one case in PART, 20 deals
    python real_sets.py tables                     prints the tables from results/real-sets.json

SET: wind chf building bwr, each also with +gap (one declared group left out of training). bwr@0.003 and bwr+gap@0.003: a tighter tolerance. KIND: network trees gp. PART: 1 2 4, and 8 16 32 for chf and building.
Scores go to real-out/. Nothing here changes a method: they come from compare.py, tacr.py and ag.py, which are pinned."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

import ag
import compare as C

HERE = Path(__file__).resolve().parent
OUT = HERE / "real-out"
SEEDS = (42, 123, 456, 789, 1011)
POOL, BUILD = 600, 210                 # solved cases, and how many of them build. The other 390 certify
HYPER = 1000                           # most rows used to pick the Gaussian process's settings: a computer limit, no source
SETUPS = [b + g for b in ("wind", "chf", "building", "bwr") for g in ("", "+gap")]
KINDS = ("network", "trees", "gp")
METHODS = ("v0.12", "TACR", "TACR held-out", "AG", "AG 95%", "AG same promise", "trust everything")

# tolerance and its source: README.md. col, edges: the declared groups. log: relative error, worked in log10
INFO = {
    "wind": dict(log=True, tol=.26, col="Vhub", edges=[-1 / 3, 1 / 3], labels=["low wind", "middle wind", "high wind"], train=1500, test=1000),
    "chf": dict(log=True, tol=.10, col="pressure", edges=[100 + 19900 / 3, 100 + 39800 / 3], labels=["low pressure", "middle pressure", "high pressure"], train=None, test=1000),
    "building": dict(log=True, tol=.05, col="HVAC_efficiency", edges=[1.0], labels=["boiler", "heat pump"], train=None, test=1000),
    "bwr": dict(log=False, tol=.006, col="CRD", edges=[47 / 3, 94 / 3], labels=["CRD low", "CRD middle", "CRD high"], train=1000, test=400),
}


# ---------------------------------------------------------------- the data

def pinned(folder, name):
    """The file, after its hash is checked against real-sets.sha256."""
    want = dict(reversed(line.split()) for line in (HERE / "real-sets.sha256").read_text().splitlines())
    path = Path(folder) / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != want[name]:
        raise SystemExit(f"{name} is not the file these results were made with")
    return path


def commented(path):
    """A table whose last '#' line holds the column names."""
    head = [line for line in open(path) if line.startswith("#")][-1]
    return [h.strip().split(" (")[0].split(" [")[0] for h in head[1:].strip().split(",")], np.loadtxt(path, delimiter=",")


def read(name, folder):
    if name == "wind":
        z = np.load(pinned(folder, "NRELwind_testing.npz")); n = str(z["header"]).strip().split(","); a = z["data"]
        return n[1:6], a[:, 1:6], a[:, n.index("rf4_TwrBsMyt")]
    if name == "building":
        c, X = commented(pinned(folder, "building_inputs.csv")); o, Y = commented(pinned(folder, "building_outputs.csv"))
        return c, X, Y[:, o.index("EUI")]
    if name == "bwr":
        a, b = (list(csv.DictReader(open(pinned(folder, f"bwr_{k}.csv"), encoding="utf-8-sig"))) for k in ("input", "output"))
        return list(a[0]), np.array([[float(v) for v in r.values()] for r in a]), np.array([float(r["K-eff"]) for r in b])
    rows = list(csv.DictReader(open(pinned(folder, "chf_public.csv"), encoding="utf-8-sig")))[1:]
    k = ["Tube Diameter", "Heated Length", "Pressure", "Mass Flux", "Inlet Subcooling"]      # inlet conditions only: outlet quality holds the answer
    return (["diameter", "length", "pressure", "mass_flux", "inlet_subcooling"], np.array([[float(r[c]) for c in k] for r in rows]),
            np.array([float(r["CHF"]) for r in rows]))


def load(setup, folder, seed):
    """One surrogate seed's order of the table: the first rows train, the next 600 + test rows are dealt."""
    setup, _, tol = setup.partition("@"); name = setup.removesuffix("+gap"); info = dict(INFO[name]); info["tol"] = float(tol or info["tol"]); cols, X, y = read(name, folder); j = cols.index(info["col"]); X = X.astype(float).copy()
    grp = np.searchsorted(info["edges"], X[:, j], side="right"); edges = list(info["edges"])
    for k in range(X.shape[1]):                          # log10 where a positive input spans more than 10 times
        if X[:, k].min() > 0 and X[:, k].max() / X[:, k].min() > 10:
            X[:, k] = np.log10(X[:, k])
            if k == j: edges = [float(np.log10(e)) for e in edges]
    ok = np.isfinite(X).all(1) & np.isfinite(y) & ((y > 0) | (not info["log"])); X, y, grp = X[ok], y[ok], grp[ok]
    if name == "chf":                                    # a repeated condition keeps its first row
        i = np.sort(np.unique(X, axis=0, return_index=True)[1]); X, y, grp = X[i], y[i], grp[i]
    n = info["train"] or len(y) // 2; i = np.random.default_rng(seed).permutation(len(y))[:n + POOL + info["test"]]; X, y, grp = X[i], y[i], grp[i]
    train = np.arange(n)
    if setup.endswith("+gap"): train = train[grp[train] != len(info["labels"]) - 1]
    return dict(X=X, v=np.log10(y) if info["log"] else y, y=y, grp=grp, col=j, edges=edges, train=train, deal=np.arange(n, n + POOL + info["test"]), info=info, name=name)


# ---------------------------------------------------------------- the surrogates

def published_network(X, y, seed):
    """The network published for the reactor data: 511, 367, 563, 441, 162; 200 epochs, batch 8, rate 0.000966 (arXiv 2504.03913 table 3).
    ReLU, Adam, mean absolute error and min-max scaling as in the pyMAISE notebook. Ours answers k-eff only."""
    import jax
    import jax.numpy as jnp
    lo, hi = X.min(0), X.max(0); d = np.where(hi - lo < 1e-12, 1, hi - lo); a, b = y.min(), y.max() - y.min(); f = lambda x: jnp.asarray((x - lo) / d, jnp.float32)
    k0, k1 = jax.random.split(jax.random.PRNGKey(seed)); sizes = (X.shape[1], 511, 367, 563, 441, 162, 1); r = [np.sqrt(6 / (p + q)) for p, q in zip(sizes, sizes[1:])]
    p = [[jax.random.uniform(k, (m, n), minval=-z, maxval=z), jnp.zeros(n)] for k, m, n, z in zip(jax.random.split(k0, len(r)), sizes, sizes[1:], r)]

    def hidden(p, x):
        for w, c in p[:-1]: x = jax.nn.relu(x @ w + c)
        return x
    out = lambda p, x: (hidden(p, x) @ p[-1][0] + p[-1][1])[..., 0]
    loss = lambda p, x, t: jnp.mean(jnp.abs(out(p, x) - t)); A, t0 = f(X), jnp.asarray((y - a) / b, jnp.float32); n, per = len(y), len(y) // 8

    def step(c, i):
        p, m, v, t = c; g = jax.grad(loss)(p, A[i], t0[i]); t = t + 1
        m = jax.tree.map(lambda a, b: .9 * a + .1 * b, m, g); v = jax.tree.map(lambda a, b: .999 * a + .001 * b * b, v, g)
        return (jax.tree.map(lambda q, a, b: q - .000966 * (a / (1 - .9 ** t)) / (jnp.sqrt(b / (1 - .999 ** t)) + 1e-7), p, m, v), m, v, t), None
    zero = jax.tree.map(jnp.zeros_like, p)
    epoch = lambda c, k: (jax.lax.scan(step, c, jax.random.permutation(k, n)[:per * 8].reshape(per, 8))[0], None)
    p = jax.jit(lambda c, k: jax.lax.scan(epoch, c, jax.random.split(k, 200))[0][0])((p, zero, zero, 0.), k1)
    return lambda x: (np.asarray(out(p, f(x))).astype(float) * b + a, np.asarray(hidden(p, f(x))))


def gaussian_process(Z, t, seed):
    """This repository's recipe (../rq1-throwaway/build.py, fit_gp): constant x RBF, one length per input, + white noise, one start. Use one core: some maths
    libraries crash on matrices this large with more."""
    from scipy.linalg import cho_factor, cho_solve
    from scipy.spatial.distance import cdist
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    n, d = Z.shape; k = ConstantKernel(1.0, (1e-3, 1e3)) * RBF(np.ones(d), (0.3, 1e2)) + WhiteKernel(1e-6, (1e-10, 1e-2))
    pick = np.arange(n) if n <= HYPER else np.random.default_rng([seed, 9]).permutation(n)[:HYPER]
    k = GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=0, random_state=0).fit(Z[pick], t[pick]).kernel_
    ell, m, s = k.k1.k2.length_scale, t.mean(), t.std(); A = Z / ell

    def cov(P):
        K = cdist(P, A, "sqeuclidean"); K *= -.5; np.exp(K, out=K); K *= k.k1.k1.constant_value; return K
    K = cov(A); K[np.diag_indices(n)] += k.k2.noise_level + 1e-10
    a = cho_solve(cho_factor(K, lower=True, overwrite_a=True, check_finite=False), (t - m) / s, check_finite=False); del K
    return lambda Q: np.concatenate([cov(P / ell) @ a for P in np.array_split(Q, max(1, len(Q) // 2000))]) * s + m


def surrogate(d, kind, train, rows, seed):
    """Predictions for the rows, in the units the error is worked in, and the last hidden layer (none for trees and the Gaussian process)."""
    X, v = d["X"], d["v"]; mu, sd = X[train].mean(0), X[train].std(0); sd[sd < 1e-12] = 1; Z = (X - mu) / sd; none = np.zeros((len(rows), 0))
    if kind == "trees":
        from sklearn.ensemble import HistGradientBoostingRegressor
        return HistGradientBoostingRegressor(random_state=seed).fit(X[train], v[train]).predict(X[rows]), none
    if kind == "gp": return gaussian_process(Z[train], v[train], seed)(Z[rows]), none
    if d["name"] == "bwr": return published_network(X[train], v[train], seed)(X[rows])
    import jax.numpy as jnp
    import tacr
    m, s = v[train].mean(), v[train].std(); p = tacr.fit_mlp(Z[train], (v[train] - m) / s, seed); A = jnp.asarray(Z[rows])
    return np.asarray(tacr.predict(p, A)).astype(float) * s + m, np.asarray(tacr.trunk(p, A))


# ---------------------------------------------------------------- the methods on one surrogate

def cells(X, lo, hi, regimes):
    """Each input's place among its training range and its declared edges. A case at the top edge is inside."""
    out = []
    for j in range(X.shape[1]):
        edge = set(regimes.get(j, []))
        if lo[j] is not None: edge |= {lo[j], hi[j] + 1e-9 * max(1., abs(hi[j]))}
        out.append(np.searchsorted(sorted(edge), X[:, j], side="right"))
    return [tuple(map(int, c)) for c in np.array(out).T]


def scale(F, res, near, fits, seed):
    """TACR's scale for every row, one head per list of fitting rows."""
    import jax
    import jax.numpy as jnp
    import tacr
    q = tacr.fit_scale(jnp.asarray(np.array([A[i] for A, i in zip(F, fits)])), jnp.asarray(np.array([res[i] for i in fits])), jnp.asarray(near), tacr.BETA,
                       jax.random.split(jax.random.PRNGKey(seed), len(fits)), tacr.E2)
    return np.array([np.asarray(tacr.apply_scale(jax.tree.map(lambda a: a[k:k + 1], q), jnp.asarray(A[None])))[0] for k, A in enumerate(F)]).astype(float)


def standard(F, fit):
    m, s = F[fit].mean(0), F[fit].std(0); s = np.where(s < 1e-12, 1, s); return np.clip((F - m) / s, -1e6, 1e6)


def score(t, cuts, tests, T, bars):
    """Net gain and counts by declared group for every method. bars: {name: function(cut) -> half-width of TACR's bar on the test cases}."""
    bad, J = t["err"] > T, len(set(t["group"])); num = {c: i for i, c in enumerate(sorted(set(t["cell"])))}; cls = np.array([num[c] for c in t["cell"]]); tally = {}
    for c, ((b, k), te) in enumerate(zip(cuts, tests)):
        use = np.r_[b, k, te]; nb, n = len(b), len(b) + len(k); at = dict(build=np.arange(nb), certify=np.arange(nb, n), test=np.arange(n, len(use)), train=[])
        u = dict(p=t["p"][use], err=t["err"][use], X=t["X"][use], group=t["group"][use], cell=[t["cell"][i] for i in use], at=at); F = np.column_stack([u["X"], u["p"]])
        guard = lambda units, delta: ag.run(F, ~bad[use], cls[use], at["build"], at["certify"], units, delta, c, ag.logistic)[0][at["test"]]
        on = {"v0.12": C.v012(u, T, c), **{m: C.narrow(f(c), T, t["log"]) for m, f in bars.items()}, "AG": guard(J, .10), "AG 95%": guard(J, .05),
              "AG same promise": guard(len(num), .05), "trust everything": np.ones(len(te), bool)}
        for m, z in on.items():
            q = tally.setdefault(m, dict(gain=0., g={})); q["gain"] += float((z.sum() - 10 * (z & bad[te]).sum()) / len(te)) / len(cuts)
            for G in np.unique(t["group"]):
                i = t["group"][te] == G; w = q["g"].setdefault(str(G), [0, 0, 0]); w[0] += int(i.sum()); w[1] += int((i & z).sum()); w[2] += int((i & z & bad[te]).sum())
    return tally


def one(folder, setup, kind, part, seed, deals):
    import tacr
    d = load(setup, folder, seed); train = d["train"][:len(d["train"]) // part]; n = len(train); rows = np.r_[train, d["deal"]]; p, hidden = surrogate(d, kind, train, rows, seed)
    log = d["info"]["log"]; g, y, X = d["v"][rows], d["y"][rows], d["X"][rows]; pred = 10 ** p if log else p; err = np.abs(pred - y) / (y if log else 1); p = np.log10(pred) if log else p
    group = np.array([d["info"]["labels"][k] for k in d["grp"][rows]]); deal = np.arange(n, len(rows)); cuts, tests = [], []
    for k in range(deals): r = np.random.default_rng([seed, k]).permutation(deal); cuts.append((r[:BUILD], r[BUILD:POOL])); tests.append(r[POOL:])
    t = dict(p=p, err=err, X=X, group=group, log=log, cell=cells(X, X[:n].min(0), X[:n].max(0), {d["col"]: d["edges"]}))
    res = np.abs(g - p); near = tacr.prox(p, np.quantile(g[:n], .7), g[:n].std()); si = SEEDS.index(seed); F = hidden if hidden.shape[1] else np.column_stack([X, p]); fix = (lambda i: F) if hidden.shape[1] else (lambda i: standard(F, i))
    a = np.arange(n); paper = scale([fix(a)], res, near[a][None], [a], si)[0]; B = [b for b, _ in cuts]; bar = lambda s, cal, te: tacr.conformal(res[cal] / s[cal]) * s[te]
    held = scale([fix(b) for b in B], res, near[np.array(B)], B, 1000 + si)
    bars = {"TACR": lambda c: bar(paper, np.r_[cuts[c]], tests[c]), "TACR held-out": lambda c: bar(held[c], cuts[c][1], tests[c])}
    return dict(seed=seed, train=n, bad=float((err[deal] > d["info"]["tol"]).mean()), train_error=float(res[:n].mean() / res[deal].mean()), tally=score(t, cuts, tests, d["info"]["tol"], bars))


def drivaerml(T=.02):
    """DoMINO's answers on 145 held-out cars, already in this repository (../drivaerml). 150 cuts: 50 cars build, 60 certify, 35 test. No hidden layer, so TACR's held-out form."""
    import tacr
    D = HERE.parent / "drivaerml/remit-v05"; form = json.loads((D / "reference.remit.json").read_text()); rows = list(csv.DictReader((D / "cases/drivaerml.csv").open())); names = form["surrogate"]["inputs"] + ["isolation"]
    X = np.array([[float(r[k]) for k in names] for r in rows]); y, p = (np.array([float(r[k]) for r in rows]) for k in ("truth", "pred")); group = np.array([r["stratum"] for r in rows]); box = {v["coordinate"]: v for v in form["range"]["validity"]}
    side = lambda k: [box[n][k] if n in box else None for n in names]; lo, hi = side("min"), side("max"); cuts, tests = [], []
    edge = {len(names) - 1: [form["edges"]["regimeEdges"][0]["value"]]}; cell = [tuple(int(np.searchsorted(sorted({*edge.get(j, []), *([lo[j], hi[j]] if lo[j] is not None else [])}), x[j], side="right")) for j in range(len(names))) for x in X]
    for seed in range(1, 151):                           # the cuts of ../drivaerml/remit-v05/steps4to7.py
        r = np.random.default_rng(seed); parts = [[], [], []]
        for st, c in (("in_range", (17, 20, 11)), ("out_of_range", (33, 40, 24))):
            i = np.flatnonzero(group == st); o = r.permutation(len(i)); a = 0
            for q, k in zip(parts, c): q += sorted(i[o[a:a + k]]); a += k
        cuts.append(tuple(map(np.array, parts[:2]))); tests.append(np.array(parts[2]))
    err = np.abs(p - y); B = [b for b, _ in cuts]; F = np.column_stack([X, p]); near = np.array([tacr.prox(p[b], np.quantile(y[b], .7), y[b].std()) for b in B]); s = scale([standard(F, b) for b in B], err, near, B, 0)
    t = dict(p=p, err=err, X=X, group=group, log=False, cell=cell); bars = {"TACR": lambda c: tacr.conformal(err[cuts[c][1]] / s[c][cuts[c][1]]) * s[c][tests[c]]}
    return dict(seed=0, train=339, bad=float((err > T).mean()), train_error=None, tally=score(t, cuts, tests, T, bars))


# ---------------------------------------------------------------- printing

def summary(runs, method, proof):
    """Gain on each surrogate, the groups over 10% bad among trusted (at least one trusted case per deal on average), share trusted, share bad."""
    G = {}
    for r in runs:
        for g, v in r["tally"][method]["g"].items(): G[g] = [a + b for a, b in zip(G.get(g, [0, 0, 0]), v)]
    n, t, b = np.sum(list(G.values()), 0); need = runs[0]["deals"] * len(runs)
    return dict(gain=np.array([r["tally"][method]["gain"] for r in runs]), fail=[g for g, v in G.items() if v[1] >= need and v[2] > .1 * v[1]], trusted=t / n, bad=b / max(t, 1), proof=0 if method == "trust everything" else proof)


def net(s, M, train=0): return 100 * (s["gain"].mean() - (s["proof"] + train) / M)


def verdict(a, b):
    """1: a beats b. -1: it loses. 0: unclear. Failing the group check loses; otherwise the sign must be the same on every surrogate."""
    if bool(a["fail"]) != bool(b["fail"]): return -1 if a["fail"] else 1
    d = np.sign(np.round(a["gain"] - b["gain"], 12)); return int(d[0]) if (d == d[0]).all() else 0


def tables():
    R = json.loads((HERE / "results/real-sets.json").read_text())
    print("Net runs saved per 100 new cases at 5,000 of them. F: fails the group check\n\n| Set | Bad answers | " + " | ".join(METHODS) + " |\n" + "| --- " * (len(METHODS) + 2) + "|")
    for k, runs in R["headline"].items():
        f = lambda m: "" if m not in runs[0]["tally"] else (lambda s: f"{net(s, 5000):.1f}{' F' if s['fail'] else ''}")(summary(runs, m, 110 if k == "drivaerml" else POOL))
        print(f"| {k} | {100 * np.mean([r['bad'] for r in runs]):.1f}% | " + " | ".join(map(f, METHODS)) + " |")
    print("\nOther surrogates: without / with the training cases counted\n\n| Set | Surrogate | Training cases | Bad answers | Training error over new error | " + " | ".join(METHODS) + " |\n" + "| --- " * (len(METHODS) + 5) + "|"); W = {}
    for k, runs in R["vary"].items():
        n, kind, _ = k.split(":"); S = {m: summary(runs, m, POOL) for m in METHODS if m in runs[0]["tally"]}; tr = np.mean([r["train"] for r in runs])
        f = lambda m: "not run" if m not in S else f"{net(S[m], 5000):.1f} / {net(S[m], 5000, tr):.1f}{' F' if S[m]['fail'] else ''}"
        print(f"| {n} | {kind} | {tr:,.0f} | {100 * np.mean([r['bad'] for r in runs]):.1f}% | {np.mean([r['train_error'] for r in runs]):.2f} | " + " | ".join(map(f, METHODS)) + " |")
        for m in S:
            if m != "v0.12": W.setdefault(m, [0, 0, 0])[{1: 0, -1: 1, 0: 2}[verdict(S["v0.12"], S[m])]] += 1
    print("\n| v0.12 against | Ahead | Behind | Unclear or level |\n| --- | --- | --- | --- |"); [print(f"| {m} | {a} | {b} | {c} |") for m, (a, b, c) in W.items()]


if __name__ == "__main__":
    what, *z = sys.argv[1:] or ["help"]
    if what == "tables": tables()
    elif what in ("headline", "vary") and z:
        for h, want in C.PINS.items():
            if hashlib.sha256(h.read_bytes()).hexdigest() != want: raise SystemExit(f"{h.name} has changed")
        OUT.mkdir(exist_ok=True)
        for name in z[1:] or ["drivaerml", *SETUPS, "bwr@0.003", "bwr+gap@0.003"]:
            deals = 150 if name == "drivaerml" else 100 if what == "headline" else 20; setup, kind, part = (name + ":network:1").split(":")[:3]
            runs = [drivaerml()] if name == "drivaerml" else [one(z[0], setup, kind, int(part), s, deals) for s in SEEDS]
            for r in runs: r["deals"] = deals
            (OUT / f"{what}-{name.replace(':', '-')}.json").write_text(json.dumps(runs)); print(name, "done", flush=True)
    else: print(__doc__)
