# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The average rule (D-105): a case is judged by how well its average force is known, not by how
much the force swings from one iteration to the next.

- Value: the mean over iterations WINDOW_START + 1 to the end.
- Error bar: the window is cut into blocks of BLOCK iterations; the standard error (SE) is the
  standard deviation of the block means over the square root of their number. ci95 is the 95 % half
  width, Student's t with (blocks - 1) degrees of freedom.
- No trend: the means of the window's two halves agree within the 95 % error bar of their difference
  (two-sample t, pooled block scatter).
- Pass: downforce and drag both have SE <= SE_LIMIT_M2 and no trend.

A case that does not pass runs on, CHECK_EVERY iterations at a time, until it passes or reaches
MAX_ITER (cfd/run_case.py)."""

import math

import numpy as np

WINDOW_START = 1000    # iterations dropped as start-up
BLOCK = 250
MIN_BLOCKS = 4         # two in each half, the fewest that give both halves a scatter
SE_LIMIT_M2 = 0.02     # area, m^2: 30 N at 50 m/s; a fifth of the 0.10 m^2 tier in domains/racecar.json
CHECK_EVERY = 500
MAX_ITER = 9000        # the run length of the TU Delft 2026 case, L-15


def window(it):
    """Rows of the averaging window, or None when the run is too short for the rule."""
    sel = np.asarray(it) > WINDOW_START
    return sel if sel.sum() >= MIN_BLOCKS * BLOCK else None


def mean_and_error(y, q):
    """The rule for one force history y (N) inside the window; q is the dynamic pressure (Pa)."""
    from scipy.stats import t

    y = np.asarray(y, float)
    n = len(y) // BLOCK
    means = y[len(y) - n * BLOCK:].reshape(n, BLOCK).mean(axis=1)   # a part block, if any, is the oldest
    se = float(means.std(ddof=1) / math.sqrt(n))
    h = n // 2
    first, last = means[:h], means[n - h:]
    pooled = math.sqrt((first.var(ddof=1) + last.var(ddof=1)) / 2)
    change = float(last.mean() - first.mean())
    allowed = float(t.ppf(0.975, 2 * h - 2) * pooled * math.sqrt(2 / h))
    out = {
        "mean_N": float(y.mean()), "se_N": se, "se_m2": se / q,
        "ci95_m2": float(t.ppf(0.975, n - 1) * se / q),
        "halves_change_N": change, "halves_allowed_N": allowed,
        "se_ok": bool(se / q <= SE_LIMIT_M2),
        "no_trend": bool(abs(change) <= allowed + 1e-9 * abs(y.mean())),   # the last term is rounding only
    }
    out["passes"] = out["se_ok"] and out["no_trend"]
    return out


def judge(it, f, speed):
    """The rule on a whole-car force history f (N; x drag, z up), at the case's own speed (m/s)."""
    from cfd.case import RHO     # here, so that the batch can read MAX_ITER without the geometry packages

    sel = window(it)
    out = {"rule": "D-105", "se_limit_m2": SE_LIMIT_M2, "last_iteration": int(it[-1])}
    if sel is None:
        return {**out, "passes": False, "too_short": True}
    q = 0.5 * RHO * speed**2
    out.update(window=[int(np.asarray(it)[sel][0]), int(it[-1])], blocks=int(sel.sum()) // BLOCK,
               downforce=mean_and_error(-f[sel, 2], q), drag=mean_and_error(f[sel, 0], q))
    out["passes"] = out["downforce"]["passes"] and out["drag"]["passes"]
    return out
