"""Freeze routing, then confirm exactly five. Only the final scorer sees all answers."""
import numpy as np

from ..score import derive_seed
from .ledger import route
from .pack import LIMIT, digest, encode
from .plugins import Blocked


def prepare(inputs, seed, cap=None):
    """A fresh uniform setup draw or the exact shared roles in file order."""
    seeds = {key: derive_seed("replay", seed, key) for key in ("order", "split", "random")}
    if any(r["split"] not in ("test", "build", "certify") for r in inputs):
        raise ValueError("unexpected role in sweep")
    if cap is None:
        return [r.copy() for r in inputs], seeds
    if not 0 <= cap <= len(inputs):
        raise ValueError("budget exceeds sweep size")
    setup = np.random.Generator(np.random.PCG64(seeds["split"])).permutation(len(inputs))[:cap]
    nb = (35 * cap + 50) // 100
    roles = {idx: "build" if i < nb else "certify" for i, idx in enumerate(setup)}
    order = np.random.Generator(np.random.PCG64(seeds["order"])).permutation(len(inputs))
    return [inputs[i] | {"split": roles.get(i, "test")} for i in order], seeds


def deliver(rows, ledger, decisions, goal="min"):
    sign = -1 if goal == "max" else 1
    initial = len(ledger.paid)
    by_id = {r["case_id"]: r for r in decisions}
    for d in decisions:
        if d["to_solver"]:
            ledger.call(d["case_id"], "fallback")
    fallback = len(ledger.paid) - initial
    provisional = {r["case_id"]: ledger.paid.get(r["case_id"], r["pred"]) for r in rows}
    before = dict(ledger.paid)
    five = sorted(provisional, key=lambda k: (sign * provisional[k], k))[:5]
    for k in five:
        ledger.call(k, "finalist")
    ranked = sorted(five, key=lambda k: (sign * ledger.paid[k], k))
    table = [dict(case_id=k, value=ledger.paid.get(k, v), source="solver" if k in ledger.paid else "fast",
                  trusted=k not in ledger.paid, warning=by_id.get(k, {}).get("warning", False),
                  finalist=k in five) for k, v in provisional.items()]
    return dict(pre_final_paid=list(before), decisions=decisions, ledger=ledger.events, pre_checks=initial, fallback=fallback,
                confirmations=len(ledger.paid)-initial-fallback, duplicates=len(ledger.events)-len(ledger.paid),
                shortlist=five, confirmed=ranked, delivered=table)


def evaluate(rows, truth, result, training_runs, limit=LIMIT, goal="min"):
    sign = -1 if goal == "max" else 1
    test = {r["case_id"] for r in rows if r["split"] == "test"}
    first = sorted(truth, key=lambda k: (sign * truth[k], k))[:5]
    table = result["delivered"]
    fast = [r for r in table if r["trusted"]]
    def metrics(ids):
        errors = [abs(r["value"] - truth[r["case_id"]]) for r in fast if r["case_id"] in ids]
        bad = sum(e > limit for e in errors)
        return dict(n=len(ids), trusted=len(errors), wrong=bad,
                    wrong_trusted=bad/len(errors) if errors else None, wrong_all=bad/len(ids),
                    limit=limit, descriptive_exceedances={
                        "half_limit": sum(e > limit / 2 for e in errors), "double_limit": sum(e > 2 * limit for e in errors)})
    overall = metrics(set(truth))
    paid_before = set(result["pre_final_paid"])
    pre_fast = [r for r in rows if r["case_id"] not in paid_before]
    pre_bad = sum(abs(r["pred"] - truth[r["case_id"]]) > limit for r in pre_fast)
    routed_net = len(pre_fast) - 10 * pre_bad - result["pre_checks"]
    checks = result["pre_checks"] + result["confirmations"]
    calls = checks + result["fallback"]
    if calls + len(fast) != len(rows) or calls != sum(e["charged"] for e in result["ledger"]):
        raise ValueError("solver ledger mismatch")
    return dict(**overall, independent_test=metrics(test),
                groups={g: metrics({r["case_id"] for r in rows if r["group"] == g})
                        for g in sorted({r["group"] for r in rows})},
                warnings=sum(r["warning"] for r in table), raw_saved=len(rows)-calls,
                net=len(fast)-10*overall["wrong"], calls=calls,
                routed_before_final=dict(trusted=len(pre_fast), wrong=pre_bad, net=routed_net,
                                         setup=result["pre_checks"], n=len(rows)-result["pre_checks"]),
                calls_with_training=calls+training_runs, raw_saved_with_training=len(rows)-calls-training_runs,
                top5_recall=len(set(first) & set(result["confirmed"]))/5,
                winner=result["confirmed"][0] == first[0])


def cell(rows, truth, seed, seeds, method, budget, root, facts, plugin=None, match=None, training=(), layout="deal"):
    cap = (sum(r["split"] != "test" for r in rows) if layout == "shared"
           else budget * len(rows) // 100 if type(budget) is int else int(budget[6:]))
    prefix = dict(method=method, layout=layout, budget=budget, cap=cap, seed=seed, streams=seeds,
                  roles=[[r["case_id"], r["split"]] for r in rows])
    try:
        ledger, decisions = route(rows, method, cap, seed, root, truth.__getitem__,
                                  plugin=plugin, match=match, random_seed=seeds["random"], facts=facts, training=training)
    except Blocked as exc:
        return prefix | dict(blocked=str(exc))
    if method == "random":
        # The permutation is chosen without labels. These calls replace answers,
        # but no method learns from them. No setup penalty for the random arm.
        for e in ledger.events:
            e["role"] = "random"
    goal = facts.get("goal", "min")
    result = deliver(rows, ledger, decisions, goal)
    if method == "random":
        result["fallback"] += result["pre_checks"]
        result["pre_checks"] = 0
    frozen = digest(encode(result))
    return prefix | result | dict(decision_hash=frozen, metrics=evaluate(rows, truth, result, 0 if method == "all_cfd" else facts["training_runs"], facts["limit"], goal))
