"""Why Available Guardrails and v0.12 differ on the made-up problems. Written AFTER the scores in results/made-up.md were read, to test the reasons given
in the README. Not part of the comparison: no row here replaces a row there.

    python why.py        about three minutes on 4 cores

The same draws. Available Guardrails at 95% confidence with one part changed at a time: one certified unit for everything, or v0.12's random forest as its
score in place of the logistic regression. The forest's guesses are put on the paper's 0 to 1 grid by their rank among the build cases."""
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

import ag
import compare as C
import problems as P

DEALS = 100
RUNS = [("many small groups", n) for n in (300, 1000, 3000)] + [(q, n) for q in ("undeclared bad patch", "errors can be ranked", "errors cannot be ranked") for n in (300, 1000)]


def forest(err, seed):
    def score(F, right, cls, K, fit):
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import KFold, cross_val_predict
        make = lambda: RandomForestRegressor(40, min_samples_leaf=5, random_state=seed)
        own = cross_val_predict(make(), F[fit], err[fit], cv=KFold(5, shuffle=True, random_state=seed)); e = make().fit(F[fit], err[fit]).predict(F); e[fit] = own
        return 1 - np.searchsorted(np.sort(own), e, side="left") / len(own)
    return score


def one(job):
    name, n, deal = job; k = [q.name for q in P.PROBLEMS].index(name); t, law, _ = P.draw(P.PROBLEMS[k], n, deal); at = t["at"]; te = at["test"]
    num = {z: i for i, z in enumerate(sorted(set(t["group"])))}; cls = np.array([num[z] for z in t["group"]]); F = np.column_stack([t["X"], t["p"]]); right = t["err"] <= P.T
    p = P.chance_outside([(w[te], s[te]) for w, s in law], P.T); out = {}
    for label, units, score in (("as scored, 95%", len(num), ag.logistic), ("one unit for all", 1, ag.logistic), ("forest score", len(num), forest(t["err"], deal))):
        on = ag.run(F, right, cls, at["build"], at["certify"], units, .05, deal, score)[0][te]; out[label] = (on.mean(), (p * on).mean(), any(p[on & (cls[te] == z)].mean() > .1 for z in np.unique(cls[te][on])))
    on = C.v012(t, P.T, deal); out["UQAIS v0.12"] = (on.mean(), (p * on).mean(), False)
    return out


if __name__ == "__main__":
    os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"); jobs = [(*r, d) for r in RUNS for d in range(DEALS)]
    with ProcessPoolExecutor(os.cpu_count(), mp_context=get_context("spawn")) as pool:
        res = list(pool.map(one, jobs, chunksize=5))
    print("Net per 100 at 5,000 new cases (share trusted, bad among trusted; draws with a declared group truly over 10% bad)\n\n| Problem | Solved | UQAIS v0.12 | Avail. Guard. at 95% | one unit for all | forest score |\n| --- | --- | --- | --- | --- | --- |")
    for i, (q, n) in enumerate(RUNS):
        R = res[i * DEALS:(i + 1) * DEALS]; c = []
        for m in ("UQAIS v0.12", "as scored, 95%", "one unit for all", "forest score"):
            a, b, g = np.mean([r[m] for r in R], 0); c.append(f"{100 * (a - 10 * b - n / 5000):.1f} ({100 * a:.0f}%, {'-' if not a else f'{100 * b / a:.1f}%'}; {100 * g:.0f}%)")
        print(f"| {q} | {n:,} | " + " | ".join(c) + " |")
