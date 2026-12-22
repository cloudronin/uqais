"""Check the recorded gates offline, without running the network or fitting a new reference area."""
import csv
import json
import math
import sys
from pathlib import Path

from prepare import HERE, read_cases, sha

REGISTRATION = "851f9e4b2225090c3aedd153958bf6d0f9de3bed"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def matches(a, b):
    return math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-14)


def recorded(folder, stage, role, record):
    path = folder / (stage + ".csv")
    require(record["prereg"] == REGISTRATION, "Unknown protocol")
    require(sha(path) == record["predictions_sha256"], f"Changed {stage} file")
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    cases = [r for r in read_cases() if r["role"] == role]
    require(len(rows) == len(cases) == record["count"], "Wrong cohort size")
    for actual, case in zip(rows, cases):
        for k, v in case.items():
            require(actual[k] == str(v), f"{k} mismatch for {case['id']}")
        for k in ("pred", "truth", "cd_published", "area_m2", "abs_error"):
            actual[k] = float(actual[k])
            require(math.isfinite(actual[k]), f"Nonfinite {k}")
        require(matches(abs(actual["pred"] - actual["truth"]), actual["abs_error"]), "Absolute error")
    return rows


def compare(rows, area, report, check_csv):
    target = [r["cd_published"] if area is None else r["cd_published"]*r["area_m2"]/area for r in rows]
    if check_csv:
        require(all(matches(v, r["truth"]) for v, r in zip(target, rows)), "Wrong truth scale")
    n = len(rows)
    residual = [v - r["pred"] for v, r in zip(target, rows)]
    sse = sum(v*v for v in residual)
    mean = sum(target) / n
    denominator = sum((v-mean)**2 for v in target)
    for k, val in dict(n=n, SSE=sse, MSE=sse/n, RMSE=math.sqrt(sse/n), R2=1-sse/denominator).items():
        require(matches(val, report[k]), f"Invalid {k}")
    return sse


def check(folder, train_only=False):
    fit = json.loads((folder/"freeze.json").read_text())
    rows = recorded(folder, "train", "train_box", fit)
    area = fit["fitted_Aref_m2"]
    require(area > 0, "Invalid Aref")
    x = [r["cd_published"] * r["area_m2"] for r in rows]
    # Check the normal equation for the already frozen solution.
    require(matches(sum(v*v/area for v in x), sum(v*r["pred"] for v, r in zip(x, rows))),
            "Area fails the training normal equation")
    choice = fit["frozen"]
    a = compare(rows, None, fit["training"]["A"], choice["option"] == "A")
    b = compare(rows, area, fit["training"]["B"], choice["option"] == "B")
    require(choice == (dict(option="A", Aref_m2=None) if a <= b else dict(option="B", Aref_m2=area)),
            "Wrong scale selection")
    print("Checked both training scores and frozen scale", choice)
    if train_only:
        return
    gate = json.loads((folder/"validation.json").read_text())
    require(gate["freeze_sha256"] == sha(folder/"freeze.json") and gate["frozen"] == choice,
            "Validation did not use the frozen choice")
    valid = recorded(folder, "validation", "validation", gate)
    require(len(valid) == 150 and len(rows) == 300 and
            {r["id"] for r in rows}.isdisjoint(r["id"] for r in valid), "Population error")
    compare(valid, choice["Aref_m2"], gate["validation"], True)
    require(gate["threshold"] == .80 and gate["passed"] == (gate["validation"]["R2"] >= .80),
            "Invalid gate result")
    print("Checked validation record, passed =", gate["passed"])


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE/"results", "--train-only" in sys.argv)
