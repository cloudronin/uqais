"""Small, offline checks for trusted part authors. See docs/part-tests.md."""
from contextlib import contextmanager
from copy import deepcopy
from fractions import Fraction
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from .engine import INTERFACE, SLOTS, Waiting, play
from .recipe import CALLS, load_recipe


class _Probe:
    """Inspect the actual calls at each boundary, before passing them on."""

    def __init__(self, part, slot, paid, trace):
        self.part, self.slot, self.paid, self.trace = part, slot, paid, trace

    def __getattr__(self, name):
        target = getattr(self.part, name)
        if name not in CALLS[self.slot]:
            return target

        def observe(value):
            if isinstance(value, dict):
                if value.keys() & {"truth", "bad", "error"} and value.get("case_id") not in self.paid:
                    raise ValueError(f"{name}: outcome exposed before payment")
                for child in value.values():
                    observe(child)
            elif isinstance(value, (tuple, list)):
                for child in value:
                    observe(child)

        def call(*args):
            observe(args)
            before = deepcopy(args)
            result = target(*args)
            if before != args:
                raise ValueError(f"{name}: part mutated its inputs")
            self.trace.append((name, before, deepcopy(result)))
            return result

        return call


class _Observed:
    def __init__(self, recipe, paid, trace):
        self.recipe, self.paid, self.trace = recipe, paid, trace

    @contextmanager
    def open(self):
        with self.recipe.open() as steps:
            yield SimpleNamespace(**{s: _Probe(getattr(steps, s), s, self.paid, self.trace) for s in SLOTS})


def _exercise(recipe, rows, values, *, restart=False):
    received = {}
    for _ in range(len(rows)+1):
        paid, trace = set(), []

        def solve(ids, role):
            if paid.intersection(ids) or len(set(ids)) != len(ids):
                raise ValueError("duplicate charge")
            if restart:
                missing = [k for k in ids if k not in received]
                if missing:
                    raise Waiting(missing, role)
            paid.update(ids)
            trace.append(("calls", role, list(ids)))
            return {k: (received if restart else values)[k] for k in ids}

        try:
            result = play(_Observed(recipe, paid, trace), rows, solve,
                          limit=.01, seed=0, budget=55, x=["x"])
        except Waiting as w:
            if not restart or not w.ids:
                raise ValueError("unexpected request for answers") from None
            # Partial and reverse replies. Reopen every component on every pass.
            for k in reversed(w.ids[len(w.ids)//2:]):
                received[k] = values[k]
            continue
        if restart and paid != set(received):
            raise ValueError("restart changed the charged designs")
        return result, trace, paid
    raise ValueError("restart made no progress")


def _rates(declaration):
    if not isinstance(declaration, dict) or set(declaration) != {"wrong", "confidence"}:
        raise ValueError("promise requires wrong and confidence")
    rates = []
    for key in ("wrong", "confidence"):
        v = declaration[key]
        if type(v) not in (int, float) or not 0 < v < 1:
            raise ValueError(f"invalid promise {key}")
        rates.append(Fraction(str(v)))
    return rates


def boundary(recipe):
    """Check a single-look count rule at its stated Bernoulli boundary.

    Exact mass over counts, not a theorem for an arbitrary proof algorithm.
    """
    recipe = load_recipe(recipe)
    with recipe.open() as step:
        claim = deepcopy(getattr(step.prove, "promise", None))
        if claim is None:
            return None
        p, confidence = _rates(claim)
        if getattr(step.prove, "rounds", False):
            raise ValueError("this boundary test cannot validate sequential promises")
        if p.denominator > 1000:
            raise ValueError("exact-share fixture would exceed 1000 cases")
        results = []
        if not callable(getattr(step.prove, "fewest", None)):
            raise ValueError("a declared proof needs fewest(tries)")
        for tries in (1, 2):
            minimum = step.prove.fewest(tries)
            if type(minimum) is not int or minimum < 1:
                raise ValueError("fewest must return a positive integer")
            plan = dict(regions=[dict(label="A", cutoff=None)], tries=tries)
            for n in sorted({0, 29, 36, 40, p.denominator, min(40, minimum)}):
                job = dict(interface=INTERFACE, seed=0, designs=n+20, requests=5,
                           limit=.01, budget=n+15, x=["x"], h=[])
                mass = Fraction()
                for k in range(n+1):
                    # The exact-share cohort and the 40-check experiment use
                    # fresh IDs. Keep IDs fixed when moving the k bad outcomes.
                    if n > 40 and k != p.numerator:
                        continue
                    verdicts = []
                    for reverse in (False, True):
                        seen = []
                        for i in range(n):
                            bad = (n-1-i if reverse else i) < k
                            seen.append(dict(case_id=str(i), error=.02 if bad else .001, bad=bad))
                        answer = step.prove.prove(deepcopy(plan), [seen], deepcopy(job))
                        if not isinstance(answer, (tuple, list)) or len(answer) != 1 or answer[0] not in ("trust", "open", "refuse"):
                            raise ValueError("invalid boundary proof verdict")
                        verdicts.append(answer[0])
                    if verdicts[0] != verdicts[1]:
                        raise ValueError("boundary verdict depends on bad-case position")
                    if k == 0 and ((n < minimum and verdicts[0] == "trust")
                                   or (n == minimum and verdicts[0] != "trust")):
                        raise ValueError("clean boundary disagrees with fewest")
                    if verdicts[0] == "trust":
                        if n == 0 or Fraction(k, n) >= p:
                            raise ValueError("trusted empty or at/above declared wrong share")
                        mass += comb(n, k)*p**k*(1-p)**(n-k)
                if n > 40:
                    continue
                if mass > (1-confidence)/tries:
                    raise ValueError("excess trust probability at declared boundary")
                results.append(dict(checks=n, tries=tries, fewest=minimum, trust_probability=float(mass),
                                    maximum=float((1-confidence)/tries)))
    return dict(declared=claim, exact_bad=p.numerator, exact_size=p.denominator, trials=results,
                scope="Synthetic fixed-count checks only. No guarantee for a new rule or data.")


def check_recipe(recipe="v012"):
    """Test a serializable recipe against paid-only fabricated designs."""
    recipe = load_recipe(recipe)
    rows = [dict(case_id=str(i), group="A", pred=1., x=i/60,
                 split="build" if i < 15 else "certify" if i < 55 else "test") for i in range(60)]
    values = {r["case_id"]: 1. for r in rows}
    evidence = boundary(recipe)
    baseline = _exercise(recipe, rows, values)
    result, trace, paid = baseline
    exercised = {entry[0] for entry in trace}
    for slot in recipe.parts:
        if not set(CALLS[slot]) <= exercised:
            raise ValueError(f"{slot} was not fully exercised on this fixture")
    if not paid or len(paid) == len(rows):
        raise ValueError("fixture needs both paid and unpaid designs")
    # Poison both the hidden table and non-contract fields on the input rows.
    altered = {k: v if k in paid else 100.+int(k) for k, v in values.items()}
    polluted = [dict(r, truth=altered[r["case_id"]], bad=True, error=99.) for r in rows]
    if _exercise(recipe, polluted, altered) != baseline:
        raise ValueError("changing hidden answers changed steps, charges or decisions")
    if _exercise(recipe, rows, values) != baseline:
        raise ValueError("repeat changed the result")
    with TemporaryDirectory() as tmp:
        restored = load_recipe(recipe.save(Path(tmp)))
        if restored.describe() != recipe.describe() or boundary(restored) != evidence:
            raise ValueError("saved recipe or declaration changed")
        if _exercise(restored, rows, values, restart=True) != baseline:
            raise ValueError("restart or reply order changed the result")
    # Check the unwrapped production path as well as the instrumented one.
    actual = play(recipe, rows, lambda ids, role: {k: values[k] for k in ids},
                  limit=.01, seed=0, budget=55, x=["x"])
    label = actual.pop("promise")
    if actual != {k: v for k, v in result.items() if k != "promise"}:
        raise ValueError("unobserved execution differed")
    if recipe.fingerprint() == load_recipe("v012").fingerprint() and label is None:
        raise ValueError("missing default promise")
    if label is not None and (result["outside_proof"] or not evidence or label != evidence["declared"]):
        raise ValueError("unexpected promise label")
    return dict(message="Synthetic checks passed for this fixture only.", interface=INTERFACE,
                decisions=len(result["decisions"]), outside_proof=result["outside_proof"],
                paid=len(paid), unpaid=len(rows)-len(paid), exercised=sorted(exercised), repeat=True,
                restarted=True, reversed_replies=True, hidden_mutation=True,
                promise=label, boundary=evidence)
