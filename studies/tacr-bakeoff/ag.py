"""Rebuild of Available Guardrails (Priye, Wang, Ling and Chaykowsky, arXiv 2609.22048 v1) from its text. Not the authors' code.

Section, equation and appendix numbers are the paper's. Settings are the paper's unless marked "mine". The paper judges yes-or-no answers of a
classifier. Here "correct" means the error is within the tolerance, and the trust score reads the inputs and the surrogate's answer (mine)."""
from functools import cache

import numpy as np
from scipy.stats import binom

TAU, DELTA = 0.90, 0.10                       # precision target and familywise failure level, the paper's defaults
GRID = np.round(np.arange(51) * .02, 2)       # B.1
RANDOM_ORDERS = 5                             # B.4


@cache
def most_misses(n, gamma, alpha):
    """e*: the most misses among n served cases that still certify, -1 if none do (eq 4 and 5)."""
    c = binom.cdf(np.arange(n + 1), n, alpha)
    return int(np.searchsorted(c, gamma * (1 + 1e-12), side="right")) - 1


def availability(n, r, gamma, alpha=1 - TAU):
    """Chance that n served cases with true miss rate r certify (eq 5)."""
    n, r = np.broadcast_arrays(np.asarray(n), np.asarray(r, float))
    e = np.array([most_misses(int(k), gamma, alpha) if k else -1 for k in n.ravel()]).reshape(n.shape)
    return np.where(e < 0, 0., binom.cdf(e, n, r))


def logistic(F, right, cls, K, fit):
    """The trust score for every row: a logistic regression on the rows in `fit` (appendix D). Beside the features it reads each class's share
    right and log support among those rows. Mine: standardised columns, scikit-learn's default penalty, log(1 + n), share 0 for an empty class."""
    from sklearn.linear_model import LogisticRegression
    if right[fit].all() or not right[fit].any():
        return np.full(len(F), float(right[fit][0]))          # the paper's constant fallback; it has no second score here
    n = np.bincount(cls[fit], minlength=K); k = np.bincount(cls[fit], right[fit], minlength=K)
    A = np.column_stack([F, (k / np.maximum(n, 1))[cls], np.log1p(n)[cls]])
    m, s = A[fit].mean(0), A[fit].std(0); A = np.clip((A - m) / np.where(s < 1e-12, 1, s), -1e6, 1e6)
    return LogisticRegression(max_iter=2000, random_state=0).fit(A[fit], right[fit]).predict_proba(A)[:, 1]


def counts(s, right, cls, K, rows):
    """Served cases and misses per class and grid threshold."""
    on = s[rows][:, None] >= GRID[None]; m = np.zeros((K, len(GRID)), int); e = m.copy()
    np.add.at(m, cls[rows], on); np.add.at(e, cls[rows], on & ~right[rows][:, None])
    return m, e


def worth(m, e, n, N, gamma):
    """Projected coverage of a segment (eq 6): traffic share times availability at the projected support, with the Jeffreys miss rate."""
    return m / n * availability(N * m // n, (e + .5) / (m + 1), gamma)


def best_start(m, e, n, N, gamma):
    """Best grid threshold: worth, then support, then the lower threshold (B.3). Last axis is the grid."""
    v = worth(m, e, n, N, gamma); sup = N * m // n
    top = v == v.max(-1, keepdims=True); sup = np.where(top, sup, -1)
    return v.max(-1), np.argmax(sup == sup.max(-1, keepdims=True), -1)


def cut_best(order, m, e, n, N, J, gamma):
    """The best J runs of the ordered classes, by the exact dynamic program (eq 8)."""
    K = len(order); cm, ce = (np.vstack([np.zeros((1, len(GRID)), int), np.cumsum(a[order], 0)]) for a in (m, e))
    a, b = np.triu_indices(K); w = np.full((K, K + 1), -np.inf)
    w[a, b + 1] = best_start(cm[b + 1] - cm[a], ce[b + 1] - ce[a], n, N, gamma)[0]
    D = np.full((J + 1, K + 1), -np.inf); D[0, 0] = 0; back = np.zeros((J + 1, K + 1), int)
    for j in range(1, J + 1):
        v = D[j - 1, :K, None] + w; back[j] = v.argmax(0); D[j] = v.max(0)
    unit = np.empty(K, int); end = K
    for j in range(J, 0, -1):
        unit[order[back[j, end]:end]] = j - 1; end = back[j, end]
    return unit


def equal_count(order, J):
    unit = np.empty(len(order), int); unit[order] = np.minimum(J - 1, np.arange(len(order)) * J // len(order))
    return unit


def support_balanced(order, n, J):
    c = np.r_[0, np.cumsum(n[order])]; unit = np.empty(len(order), int); unit[order] = np.minimum(J - 1, J * c[:-1] // c[-1])
    return unit if len(set(unit[n > 0])) == J else equal_count(order, J)


def by_unit(a, unit, J):
    out = np.zeros((J, a.shape[1]), int); np.add.at(out, unit, a)
    return out


def run(F, right, cls, plan, cert, J, delta=DELTA, seed=0, score=logistic):
    """Trusted flag for every row. right: error within tolerance, read only on plan and cert rows. cls: declared class, 0 to K - 1.
    plan and cert must be separate cases that did not train the surrogate. Returns the flags and what was decided."""
    K = int(cls.max()) + 1; J = min(J, K); N = len(cert); gamma = delta / J; alpha = 1 - TAU
    rng = np.random.default_rng([seed, 2609]); p = rng.permutation(plan); con, sel = p[:len(p) // 2], p[len(p) // 2:]
    # B.2 to B.4: eight maps on the construction half, the best of them on the selection half
    s = score(F, right, cls, K, con); m, e = counts(s, right, cls, K, con); n = np.bincount(cls[con], minlength=K)
    miss = np.where(n > 0, e[:, 0] / np.maximum(n, 1), 1.); mean = np.bincount(cls[con], s[con], minlength=K) / np.maximum(n, 1)
    order = np.lexsort((np.arange(K), -mean, miss))
    maps = [("support-balanced", support_balanced(order, n, J)), ("equal-count", equal_count(order, J)),
            ("direct plug-in", cut_best(order, m, e, len(con), N, J, gamma))]
    maps += [(f"random order {i + 1}", support_balanced(rng.permutation(K), n, J)) for i in range(RANDOM_ORDERS)]
    ms, es = counts(s, right, cls, K, sel); best = None
    for name, unit in maps:                   # ties inside 1e-12 go to the first in the paper's order, which is the order above
        t = best_start(by_unit(m, unit, J), by_unit(e, unit, J), len(con), N, gamma)[1]; j = np.arange(J)
        v = worth(by_unit(ms, unit, J)[j, t], by_unit(es, unit, J)[j, t], len(sel), N, gamma).sum()
        if best is None or v > best[0] + 1e-12:
            best = (v, name, unit)
    _, name, unit = best
    # score again on all planning labels, new starting thresholds, then the walk on fresh cases (3.4)
    s = score(F, right, cls, K, plan); m, e = counts(s, right, cls, K, plan)
    start = best_start(by_unit(m, unit, J), by_unit(e, unit, J), len(plan), N, gamma)[1]
    mc, ec = counts(s, right, cls, K, cert); mc, ec = by_unit(mc, unit, J), by_unit(ec, unit, J); keep = np.full(J, -1)
    for j in range(J):
        for t in range(start[j], -1, -1):
            if not mc[j, t] or ec[j, t] > most_misses(int(mc[j, t]), gamma, alpha):
                break
            keep[j] = t
    u = unit[cls]; on = (keep[u] >= 0) & (s >= GRID[np.maximum(keep[u], 0)])
    return on, dict(units=J, map=name, unit_of_class=unit.tolist(), start=GRID[start].tolist(), kept=[float(GRID[k]) if k >= 0 else None for k in keep],
                    served=[int(mc[j, k]) if k >= 0 else 0 for j, k in enumerate(keep)], score=s, unit=u)
