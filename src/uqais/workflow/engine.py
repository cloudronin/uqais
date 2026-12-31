"""One engine for saved answers and for live jobs.

`play` walks through the six steps of a recipe. It owns the answers: a step gets the answers that were paid for and
nothing else. `solve(ids, role)` supplies answers. On a live job it raises `Waiting` when some are not in yet, and the
job calls `play` again when they are. The same recipe, cases, seed and answers always give the same decisions, so a
stopped job needs no saved step state, and answers may arrive in any order.

The steps, their calls and what each may see are in docs/steps.md. Any change to them is a change to INTERFACE.
"""
import math
from copy import deepcopy

INTERFACE = "1"
SLOTS = ("group", "score", "regions", "checks", "prove", "act")
BASE_LIMIT = 0.010      # inside the steps the limit is always this number, so a recipe does not depend on the units


class CannotRun(Exception):
    """This recipe cannot run on these cases. The reason is reported. It is not a failure of the program."""


class Waiting(Exception):
    """Answers that are needed and not in yet."""

    def __init__(self, ids, role):
        super().__init__(f"waiting for {len(ids)} answers")
        self.ids, self.role = list(ids), role


def fail(slot, text):
    raise ValueError(f"step {slot}: {text}")


def number(slot, value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        fail(slot, f"{what} must be a finite number")
    return float(value)


def play(recipe, rows, solve, *, limit, seed, budget, x=(), h=()):
    """rows: dicts with case_id, group, split (train, build, certify or test), pred and the named inputs, in dealt order.
    train rows also have truth. budget: the most checks the recipe may ask for. Returns the decisions and how they came about."""
    scale = 1.0 if limit == BASE_LIMIT else BASE_LIMIT / limit
    roles = {"train": "train", "build": "learn", "certify": "proof", "test": "request"}
    order, cases = [], {}
    for r in rows:
        if r["case_id"] in cases:
            raise ValueError(f"case {r['case_id']} appears twice")
        c = dict(case_id=r["case_id"], group=r["group"], role=roles[r["split"]], pred=r["pred"] * scale,
                 x=[r[k] for k in x], h=[r[k] for k in h])
        if "cell" in r:
            c["cell"] = r["cell"]
        if c["role"] == "train":
            answered(c, r["truth"] * scale)
        order.append(c)
        cases[c["case_id"]] = c
    train = [c for c in order if c["role"] == "train"]
    designs = [c for c in order if c["role"] != "train"]
    setup = [c for c in designs if c["role"] != "request"]
    job = dict(interface=INTERFACE, limit=BASE_LIMIT, seed=seed, designs=len(designs), requests=len(designs) - len(setup),
               budget=budget, x=list(x), h=list(h))
    paid, failed = {}, []

    def pay(ids, role):
        if len(set(ids) | set(paid)) > budget:
            fail("checks", f"asked for more than the budget of {budget} checks")
        got = solve(ids, role)
        for k in ids:
            paid[k] = role
            if got[k] is None:
                failed.append(k)
            else:
                answered(cases[k], got[k] * scale)

    with recipe.open() as step:
        # 1. Learning checks. A list picks cases among those dealt for learning. A number takes that many in dealt order.
        want = step.checks.learn_checks(deepcopy(designs), budget, dict(job))
        if type(want) is int:
            if not 0 <= want <= len(setup):
                fail("checks", "the number of learning checks is out of range")
            ids = [c["case_id"] for c in setup[:want]]
            pool = setup[want:]
        else:
            ids = list(want)
            allowed = {c["case_id"] for c in setup if c["role"] == "learn"}
            if len(set(ids)) != len(ids) or not set(ids) <= allowed:
                fail("checks", "learning checks must be different cases dealt for learning")
            # Unused learning cases may not serve as proof once a step has picked among them: the rest is no fair draw.
            pool = [c for c in setup if c["role"] == "proof" or not ids]
        pay(ids, "learn")
        for c in setup:
            c["role"] = "request"
        for k in ids:
            cases[k]["role"] = "learn"
        for c in pool:
            c["role"] = "proof"
        learn = [*train, *(c for c in designs if c["role"] == "learn" and "truth" in c)]
        rest = [c for c in designs if c["role"] != "learn"]

        # 2. Groups and scores, from inputs, fast answers and paid learning answers.
        everyone = [*train, *designs]
        labels = step.group.group(deepcopy(hide(everyone)), deepcopy(learn), dict(job))
        if len(labels) != len(everyone) or not all(isinstance(v, str) for v in labels):
            fail("group", "return one text label for each case")
        for c, v in zip(everyone, labels):
            c["label"] = v
        out = step.score.score(deepcopy(learn), deepcopy(rest), dict(job))
        for part, key in ((learn, "learn"), (rest, "cases")):
            if len(out[key]) != len(part):
                fail("score", f"return one score for each of the {key}")
            for c, v in zip(part, out[key]):
                c["score"] = number("score", v, "a score")

        # 3. Regions, fixed before any proof answer is asked for.
        plan = step.regions.regions(deepcopy(learn), deepcopy(rest), dict(job))
        regions = plan["regions"]
        if type(plan["tries"]) is not int or plan["tries"] < max(1, len(regions)):
            fail("regions", "tries must count every region that is tested")
        for r in regions:
            if not isinstance(r["label"], str):
                fail("regions", "a region needs a label")
            if r["cutoff"] is not None:
                number("regions", r["cutoff"], "a cutoff")

        # 4. Proof checks. The step says how many each region gets. The engine hands out the next fresh ones in dealt order.
        inside = lambda r, c: c["label"] == r["label"] and (r["cutoff"] is None or c["score"] <= r["cutoff"])
        queue = [[c["case_id"] for c in pool if inside(r, c)] for r in regions]
        taken, verdict = [0] * len(regions), ["open"] * len(regions)
        rounds = bool(getattr(step.prove, "rounds", False))

        def judge():
            seen = [[dict(case_id=k, error=cases[k].get("error"), bad=cases[k].get("bad", True)) for k in q[:t]]
                    for q, t in zip(queue, taken)]      # a failed proof run has no answer: it counts as a wrong one
            new = step.prove.prove(deepcopy(plan), seen, dict(job))
            if len(new) != len(regions) or not set(new) <= {"trust", "refuse", "open"}:
                fail("prove", "return trust, refuse or open for each region")
            for i, v in enumerate(new):
                if verdict[i] == "open":
                    verdict[i] = v

        while True:
            state = [dict(available=len(q), taken=t, **({"verdict": v} if rounds else {}))
                     for q, t, v in zip(queue, taken, verdict)]
            want = step.checks.proof_checks(deepcopy(plan), state, budget - len(paid), dict(job))
            if want == "all":
                ids, taken = [c["case_id"] for c in pool if c["case_id"] not in paid], [len(q) for q in queue]
            else:
                if len(want) != len(regions) or not all(type(n) is int and n >= 0 for n in want):
                    fail("checks", "return all, or a count for each region")
                more = [q[t:t + n] for q, t, n in zip(queue, taken, want)]
                if not any(more):
                    break
                ids = list(dict.fromkeys(k for part in more for k in part if k not in paid))
                taken = [t + len(part) for t, part in zip(taken, more)]
            pay(ids, "proof")
            if rounds:
                judge()
            if want == "all":
                break
        if not rounds and regions:
            judge()

        # 5. What to do with every answer that is still only the fast model's.
        left = [c for c in designs if c["case_id"] not in paid]
        for c in left:
            c["proved"] = [i for i, r in enumerate(regions) if verdict[i] == "trust" and inside(r, c)]
        acts = step.act.act(deepcopy(left), deepcopy(plan), dict(job))
        if len(acts) != len(left) or not set(acts) <= {"keep", "warn", "solver"}:
            fail("act", "return keep, warn or solver for each case")
        # Labels come from the actual default implementation, never a part's
        # self-description. Synthetic evidence belongs in a separate report.
        from .recipe import DEFAULT, Recipe
        standard = (type(recipe) is Recipe
                    and all(type(part) is str and part == "v012" and not options
                            for part, options in recipe.parts.values())
                    and all(type(getattr(step, slot)) is DEFAULT[slot] for slot in SLOTS))
        promise = deepcopy(step.prove.promise) if standard else None

    proof = [dict(label=r["label"], cutoff=r["cutoff"], available=len(q), used=t, verdict=v,
                  wrong=sum(cases[k].get("bad", True) for k in q[:t])) for r, q, t, v in zip(regions, queue, taken, verdict)]
    outside = sum(a != "solver" and not c["proved"] for a, c in zip(acts, left))
    decisions = [dict(case_id=c["case_id"], decision=a, label=c["label"], score=c["score"], **why(a, c, proof, inside))
                 for a, c in zip(acts, left)]
    return dict(decisions=decisions, regions=proof, tries=plan["tries"], failed=failed, outside_proof=outside, promise=None if outside else promise,
                learning=[k for k, v in paid.items() if v == "learn"], proof=[k for k, v in paid.items() if v == "proof"])


def answered(case, truth):
    case["truth"] = truth
    case["error"] = abs(truth - case["pred"])
    case["bad"] = case["error"] > BASE_LIMIT


def hide(cases):
    return [{k: v for k, v in c.items() if k not in ("truth", "error", "bad")} for c in cases]


def why(act, c, proof, inside):
    """A code and a sentence for one decision, from the counts alone."""
    if act != "solver":
        if not c["proved"]:
            return dict(reason="kept_without_proof", text="The last step kept this answer outside any proved region.")
        r = proof[c["proved"][0]]
        return dict(reason="proved", text=f"It lies in a region that passed its proof: {r['wrong']} of {r['used']} fresh "
                                          f"solver checks there were off by more than the limit.")
    if c["proved"]:
        return dict(reason="sent_anyway", text="Its region passed its proof, but the last step sent it to the solver.")
    mine = [r for r in proof if inside(r, c)]
    if mine:
        r = mine[0]
        text = (f"Its region did not pass its proof: {r['wrong']} of {r['used']} fresh solver checks were off by more than "
                f"the limit." if r["used"] else "Its region got no proof checks.")
        return dict(reason="proof_not_passed", text=text)
    if any(r["label"] == c["label"] for r in proof):
        return dict(reason="score_too_high", text="The fast model looks less reliable here than in the part of its group that was tested.")
    return dict(reason="group_not_tested", text="Its group had too few checks, or too many wrong answers while learning, to be worth testing.")
