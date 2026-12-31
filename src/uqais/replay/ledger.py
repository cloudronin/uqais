from copy import deepcopy

import numpy as np

from .pack import LIMIT
from ..workflow import Recipe, play
from .plugins import STUDY, Blocked, external, study, preflight


class Ledger:
    def __init__(self, inputs, solve):
        self.ids = {r["case_id"] for r in inputs}
        if len(self.ids) != len(inputs):
            raise ValueError("duplicate input ID")
        self.solve = solve
        self.paid = {}
        self.events = []

    def call(self, key, role):
        if key not in self.ids:
            raise ValueError("unknown solver ID")
        new = key not in self.paid
        self.events.append(dict(case_id=key, role=role, charged=new))
        if new:
            self.paid[key] = self.solve(key)
        return self.paid[key]


def route(rows, method, cap, seed, root, solve, *, plugin=None, match=None, random_seed=None, facts=None, training=()):
    rows = [r | {"tolerance": (facts or {}).get("limit", LIMIT), "budget": cap, "seed": seed} for r in rows]
    ledger = Ledger(rows, solve)
    ids = [r["case_id"] for r in rows]
    setup = {r["case_id"]: r["split"] for r in rows if r["split"] != "test"}
    if not 0 <= cap <= len(rows):
        raise ValueError("invalid check budget")
    if method == "random":
        if type(match) is not int or not 0 <= match <= len(ids) or random_seed is None:
            raise ValueError("invalid matched count or seed")
        for key in np.random.Generator(np.random.PCG64(random_seed)).permutation(ids)[:match]:
            ledger.call(str(key), "random")
    elif isinstance(plugin, Recipe):
        roles = {"learn": "build", "proof": "certify"}
        played = play(plugin, [*training, *rows], lambda ids, role: {k: ledger.call(k, roles[role]) for k in ids},
                      limit=(facts or {}).get("limit", LIMIT), seed=seed, budget=cap,
                      x=(facts or {}).get("x", ("x_width", "x_length")), h=(facts or {}).get("h", ()))
        ledger.played = {k: v for k, v in played.items() if k != "decisions"}
        return ledger, [dict(case_id=d["case_id"], to_solver=d["decision"] == "solver", warning=d["decision"] != "keep")
                        for d in played["decisions"]]
    elif method in STUDY:
        if sum(v == "build" for v in setup.values()) < 5 or "certify" not in setup.values():
            raise Blocked("needs at least five build cases and one certification case")
        if len(setup) > cap:
            raise Blocked("fixed build plus certification exceeds check budget")
        preflight(root, method)
        for key, role in setup.items():
            ledger.call(key, role)
    elif plugin:
        while True:
            remaining = cap - len(ledger.paid)
            batch = plugin.call("request_checks", rows, ledger.paid, remaining)
            if not isinstance(batch, list) or len(batch) > remaining or len(set(batch)) != len(batch):
                raise ValueError("invalid or over-budget check batch")
            if not batch:
                break
            if any(k not in setup or k in ledger.paid for k in batch):
                raise ValueError("checks require fresh non-test IDs")
            for k in batch:
                ledger.call(k, setup[k])
    elif method not in ("fast", "all_cfd"):
        raise ValueError("unknown method")

    unpaid = [k for k in ids if k not in ledger.paid]
    if plugin:
        decisions = external(plugin, rows, dict(ledger.paid))
    else:
        trusted = (study(root, method, rows, dict(ledger.paid), seed, facts, training)
                   if method in STUDY else [method != "all_cfd"] * len(unpaid))
        decisions = [dict(case_id=k, to_solver=not bool(t), warning=method in STUDY and not bool(t))
                     for k, t in zip(unpaid, trusted, strict=True)]
    if not isinstance(decisions, list) or len(decisions) != len(unpaid):
        raise ValueError("incomplete decisions")
    for k, d in zip(unpaid, decisions, strict=True):
        if (not isinstance(d, dict) or set(d) != {"case_id", "to_solver", "warning"}
                or d["case_id"] != k or any(type(d[v]) is not bool for v in ("to_solver", "warning"))):
            raise ValueError("invalid decision schema or order")
    return ledger, deepcopy(decisions)
