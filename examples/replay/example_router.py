"""Illustrative group rule, with no statistical guarantee."""

import numpy as np
import scipy
from sklearn.linear_model import Ridge

def request_checks(inputs, paid, remaining):
    # Up to two batches. Request build cases first and certification cases second.
    for role in ("build", "certify"):
        if not any(row["split"] == role and row["case_id"] in paid for row in inputs):
            return [row["case_id"] for row in inputs if row["split"] == role][:min(remaining, 6)]
    return []


def fit(build, bound):
    groups = {r["group"] for r in build if abs(r["pred"] - r["truth"]) <= r["tolerance"]}
    return groups & {r["group"] for r in bound if abs(r["pred"] - r["truth"]) <= r["tolerance"]}


def decide(state, inputs):
    return [dict(case_id=r["case_id"], to_solver=r["group"] not in state,
                 warning=r["group"] not in state) for r in inputs]
