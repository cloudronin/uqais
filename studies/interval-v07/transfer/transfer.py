"""Execute the preregistered transfer screens after pipe and replay verification."""
import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from run import D, ROOT, RQ, digest
from uqais.interval import Axis, Interval, finite, route

XFOIL = "b83d843c142f19e465f9cf3cd1ecde3581c12592ab0490579236ad409c44dfe0"


def experiment(index, name, ends, predict, rows):
    seen = set()
    failures = {}

    def sample(seed, i, n):
        x = ends[i] if i < 2 else sum(ends)/2
        rng = np.random.default_rng([seed, index, i])
        inputs = []
        for _ in range(n):
            if index == 0:
                row = dict(D=.02, U=D.logu(rng, 1., 5.), nu=x)
            else:
                row = dict(alpha=x, Re=round(D.logu(rng, 6e5, 2.8e6), 1), transition="free")
                assert row["Re"] not in D.B.RE_LIST
            key = tuple(row.values())
            assert key not in seen
            seen.add(key)
            inputs.append(row)
        errors = []
        for row, pred in zip(inputs, predict(inputs), strict=True):
            ref = (D.sphere_truth if index == 0 else D.airfoil_truth)(row)
            truth = err = None
            if ref is not None:
                truth = ref["truth"]
                err = float(abs(pred-truth)/(truth if index == 0 else 1))
                errors.append(err)
            rows.append([name, seed, i, json.dumps(row), pred, truth, err])
        failures[f"{seed}/{i}"] = n-len(errors)
        return errors

    calibration = {i: sample(70801, i, 60) for i in range(2)}
    decision, evidence = finite([0, 1], calibration, .10, family_size=4)
    reason = "incomplete calibration" if any(failures.values()) else decision.reason
    if index == 0:
        continuous = route({"nu": Interval(*ends, "m²/s", "build.py")},
                           {"nu": Axis(*ends, "m²/s")}, unsupported=["held-air guard"])
    else:
        continuous = route({"alpha": Interval(*ends, "deg", "plan.md")},
                           {"alpha": Axis(-4, 10, "deg", (8,))})
    assert continuous.reason and continuous.limit is None
    assert reason or all(e["bound"] <= .10 and e["n"] == 60 for e in evidence.values())
    audit = {}
    for i in range(3):
        errors = sample(70802, i, 30)
        limit = evidence.get(i, {}).get("bound")
        audit[i] = dict(n=len(errors), within_tolerance=sum(e <= .10 for e in errors),
                        within_limit=None if limit is None else sum(e <= limit for e in errors),
                        worst=max(errors, default=None))
    return dict(ends=ends, calibration=evidence, audit=audit, missing=failures,
                continuous=vars(continuous), finite_and_table_reason=reason,
                worst_limit=decision.limit, finite_calls=2*bool(reason), reference_calls=2)


def main():
    assert digest(Path(shutil.which("xfoil"))) == XFOIL
    replay = json.loads((HERE.parent/"regression.json").read_text())
    assert len(replay["results"]) == 23 and all(x["exact"] for x in replay["results"].values())
    paths = [HERE/"plan.md", Path(__file__), ROOT/"src/uqais/interval.py", RQ/"build.py",
             Path(D.__file__), ROOT/"docs/protocols/uqais-v0.7.md", HERE.parent/"requirements.txt",
             HERE.parent/"results.json", HERE.parent/"regression.json",
             RQ/"steps4to7/contracts/sphere-fluid-known.json", RQ/"steps4to7/contracts/airfoil.json"]
    paths.extend(sorted(D.B.POLARS.glob("*.csv")))
    out = dict(protocol="v0.7 candidate", xfoil=XFOIL, signed=False)
    for dataset, feature in [("drivaerml/remit-v05", "ground/wheel treatment"), ("drivaernet", "wheel")]:
        path = ROOT/"studies"/dataset/"reference.remit.json"
        paths.append(path)
        result = route({}, {}, unsupported=[feature])
        assert result.scope == "unassessed"
        out[dataset] = dict(feature=feature, tolerance=json.loads(path.read_text())["tolerance"]["value"],
                            decision=vars(result), new_calls=0, conditional_samples=0)
    rows = []
    out["sphere"] = experiment(0, "sphere", [D.B.NU_WATER, D.B.NU_AIR], D.sphere_surrogate(), rows)
    out["airfoil"] = experiment(1, "airfoil", [7., 9.], D.airfoil_surrogate(), rows)
    with (HERE/"samples.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["example", "seed", "state", "inputs", "prediction", "reference", "error"])
        w.writerows(rows)
    paths.append(HERE/"samples.csv")
    out["sha256"] = {str(p.relative_to(ROOT)): digest(p) for p in paths}
    (HERE/"results.json").write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
