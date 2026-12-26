"""Relative L2 error of a predicted field against a reference field, with optional weights.

Moved here unchanged from studies/drivaerml/surface_error.py, which now imports it, so there is one copy.
  rel_l2 = sqrt(sum w (pred - true)^2) / sqrt(sum w true^2)
With w the cell areas this is the area-weighted form. A vector field (one row per cell) sums over all
cells and all components. Whether this matches a given paper's definition must be checked against that paper.
"""
import numpy as np


def rel_l2(pred, true, w=None):
    d2 = (pred - true) ** 2
    t2 = true ** 2
    if d2.ndim == 2:
        d2, t2 = d2.sum(axis=1), t2.sum(axis=1)
    if w is not None:
        d2, t2 = d2 * w, t2 * w
    return float(np.sqrt(d2.sum()) / np.sqrt(t2.sum()))
