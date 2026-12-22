"""Parallel execution of the registered re-cuts, with a separate check on judged cases.

The serial executable analysis.py stays at its registered revision. Workers call
its tree builder, seven-method comparison and summary unchanged. Each cut fits
two trees. Each fitted tree is shared by every tolerance, including the
additional judged-case diagnostics.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import multiprocessing
from pathlib import Path
import sys

import numpy as np

from analysis import SWEEP, cart_routes, measure, med, remit, run, summarize
from inference import Samples, check_gate, truth
from prepare import HERE, TRAITS, TYPES, parts, read_cases, sha
from verify_results import check, require


def load_study(output):
    check(output)
    gate = json.loads((output / "validation.json").read_text())
    check_gate(gate)
    record = json.loads((output / "study.json").read_text())
    require(record["prereg"] == gate["prereg"] and record["frozen"] == gate["frozen"]
            and record["freeze_sha256"] == gate["freeze_sha256"]
            and sha(output / "study.csv") == record["predictions_sha256"], "Wrong study inputs")
    with (output / "study.csv").open() as f:
        saved = list(csv.DictReader(f))
    rows = [x for x in read_cases() if x["role"] in ("method", "audit")]
    require(len(rows) == len(saved) == record["count"] == 1480, "Wrong study size")
    form = json.loads((HERE / "reference.remit.json").read_text())
    contract = remit.to_contract(form, example="drivaernet", contract="reference")
    coords, _ = run.readable(contract)
    for i, (r, s) in enumerate(zip(rows, saved)):
        require(all(str(v) == s[k] for k, v in r.items()), "Changed input or row order")
        r.update(pred=float(s["pred"]), truth=float(s["truth"]), pos=i)
        r.update(err=run.error(r, contract["error"]), cell=run.cell_of(r, coords, contract))
        require(truth(r, gate["frozen"]) == r["truth"] and np.isfinite(r["pred"])
                and r["err"] == float(s["abs_error"]), "Changed reference or error")
    return record, rows, contract, coords


def setup(root, rows, contract, coords):
    global context
    samples = Samples(root)
    plain = np.stack([samples[r["id"]].ravel() for r in rows])
    onehot = [(k, v) for k in TRAITS for v in sorted({r[k] for r in rows})]
    extra = np.array([[r[k] == v for k, v in onehot] for r in rows], dtype=np.float32)
    context = (contract, coords, {r["id"]: r for r in rows}, {r["id"]: r["role"] for r in rows},
               [r for r in rows if r["role"] == "audit"],
               {"cart": plain, "cart_type": np.column_stack((plain, extra))})


def one_cut(n, rep, contract, coords, by_id, roles, pool, features):
    split = {k: [by_id[c] for c in ids] for k, ids in parts(roles, n, rep).items()}
    build, bound, kept = (split[k] for k in ("build", "bound", "kept_back"))
    type_bounds = {t: run.route_bound.bound([r["err"] for r in bound if r["car_type"] == t])["bound"]
                   for t in TYPES}
    trees = {k: cart_routes(build, x) for k, x in features.items()}
    cuts, judged = {}, {}
    for k in SWEEP:
        c = dict(contract, tolerance=k / 1000)
        cuts[k] = measure(c, coords, split, pool, trees)
        # Compare on the same judged cases as the selector, separately from audit.
        *_, selection = run.select_router(build, bound, kept, c, "drivaernet", coords)
        cost = selection["judged_cost"]
        require(cost["kept"] <= cost["table"] + 1e-12, "Judged guarantee violated")
        judged[k] = {m: round(len(bound) * cost[m]) for m in ("kept", "table")}
    return dict(rep=rep, audit=cuts, type_bounds=type_bounds, judged=judged)


def worker(task):
    return one_cut(*task, *context)


def generate(root, output, workers=4):
    record, rows, contract, coords = load_study(output)
    pool = [r for r in rows if r["role"] == "audit"]
    result = dict(prereg=record["prereg"], scale=record["frozen"], recuts=500,
                  scales={}, audit_by_type={})
    for t in TYPES:
        errors = [r["err"] for r in pool if r["car_type"] == t]
        result["audit_by_type"][t] = dict(n=len(errors), mae=float(np.mean(errors)), q90=run.q90(errors))
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                             initializer=setup, initargs=(root, rows, contract, coords)) as executor:
        for n in (220, 440, 880):
            cuts = {k: [] for k in SWEEP}
            judged = {k: [] for k in SWEEP}
            bounds = {t: [] for t in TYPES}
            jobs = [(n, rep) for rep in range(1, 501)]
            for item in executor.map(worker, jobs):
                for t in TYPES:
                    bounds[t].append(item["type_bounds"][t])
                for k in SWEEP:
                    cuts[k].append(item["audit"][k])
                    judged[k].append(item["judged"][k])
                if item["rep"] % 50 == 0:
                    print(f"{n} cases, cut {item['rep']}/500", flush=True)
            result["scales"][n] = dict(type_bound_95={t: med(b) for t, b in bounds.items()},
                                      median={k: summarize(items) for k, items in cuts.items()},
                                      judged_worse_975={k: sum(r["kept"] > r["table"] for r in items)
                                                        for k, items in judged.items()})
            with (output / f"recuts-{n}.json").open("w") as stream:
                json.dump(cuts, stream, allow_nan=False)
            # Small per-cut record for checking medians and paired comparisons.
            with (output / f"counts-{n}.csv").open("w") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["cut", "counts", *cuts[20][0], "judged_fill", "judged_box_975"])
                for k, items in cuts.items():
                    for i, row in enumerate(items):
                        writer.writerow([i+1, k, *[v["total"]["cfd"] for v in row.values()],
                                         judged[k][i]["kept"], judged[k][i]["table"]])
    primary = result["scales"][880]["median"][20]
    table = primary["box_95"]["total"]["cfd"]
    fill = primary["fill"]["total"]["cfd"]
    result.update(relative_saving=(table-fill)/table if table else None,
                  payoff=bool(table and fill <= .9 * table))
    (output / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    generate(*map(Path, sys.argv[1:]))
