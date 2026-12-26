"""v0.11 step 8: watch a state after step 6 accepted it. Research only, no operating approval.

Step 6 is loaded from studies/interaction-v09/policy.py and used as coded. Nothing here accepts
a new state, widens a claim or adds calibration evidence. Protocol: docs/protocols/uqais-v0.11.md.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import binom, hypergeom

HERE = Path(__file__).resolve().parent
V09 = HERE.parent/"interaction-v09"


def _load(path):
    spec = importlib.util.spec_from_file_location("uqais_v09_policy",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


policy = _load(V09/"policy.py")
_V09 = json.loads((V09/"design.json").read_text())
# Every value below is read from the v0.9 design. This file declares no number of its own.
CONTENT, ALPHA, RATE = _V09["content"], _V09["alpha"], _V09["planning_rate"]
LAWS = {"log_uniform":lambda x,a,b: math.log(x/a)/math.log(b/a),
        "uniform":lambda x,a,b: (x-a)/(b-a)}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def share(slots, rounds=1, alpha=ALPHA):
    """One tail's share of the miss chance: step 6's equal shares over slots, then over rounds.

    slots is the multiplicity step 6 registered for the state (families times classes).
    rounds is the number of windows one joint statement covers, fixed before the first window.
    """
    for value in (slots,rounds):
        if isinstance(value,bool) or not isinstance(value,int) or value<1:
            raise ValueError("slots and rounds are whole numbers of at least 1")
    if not 0<alpha<1:
        raise ValueError("invalid risk")
    return alpha/(2*slots*rounds)


def picks(seed, state, window, size, n):
    """Positions checked in one window, fixed before its first request. Takes no request data.

    Zero-based positions among the next `size` requests the state would answer by surrogate.
    The n smallest of `size` uniform draws are a uniform draw without replacement.
    """
    if not 0<n<=size:
        raise ValueError("the check count must be between 1 and the window length")
    draws = np.random.default_rng([seed,state,window]).random(size)
    return sorted(int(i) for i in np.argsort(draws,kind="stable")[:n])


def seal(positions):
    """Digest to record before the window opens. The list itself is disclosed after the verdict."""
    return hashlib.sha256(json.dumps(list(positions)).encode()).hexdigest()


@lru_cache(None)
def counts(n, tail, content=CONTENT):
    """Fewest hits step 6 accepts and most hits it fails, on n complete answers. None if neither can occur."""
    accept = next((h for h in range(n+1) if policy.interval(h,n,tail)[0]>=content),None)
    fail = next((h for h in range(n,-1,-1) if policy.interval(h,n,tail)[1]<content),None)
    return accept,fail


def guard(size, n, tail, content=CONTENT):
    """Exact chance that step 6 errs when n positions are drawn without replacement from `size`.

    Hits among the picks are hypergeometric whatever the requests were. The two worst windows
    are the one just short of the content (false accept) and the one just meeting it (false fail).
    """
    if not 0<n<=size:
        raise ValueError("the check count must be between 1 and the window length")
    need = math.ceil(Fraction(str(content))*size)
    accept,fail = counts(n,tail,content)
    false_accept = float(hypergeom.sf(accept-1,size,need-1,n)) if accept is not None and need else 0.
    false_fail = float(hypergeom.cdf(fail,size,need,n)) if fail is not None else 0.
    return dict(need=need,false_accept=false_accept,false_fail=false_fail,
                ok=false_accept<=tail and false_fail<=tail)


def verdict(errors, tol, tail, content=CONTENT):
    """Step 6 on the picks of one window. None marks a reference answer that is missing or not in yet.

    A missing answer leaves the window unassessed, as step 6 has it. One exception: a fail stands
    when it would stand even if every missing answer were a hit, since no answer could undo it.
    """
    errors = list(errors)
    missing = sum(x is None for x in errors)
    if not missing:
        return dict(policy.judge(errors,tol,tail,content),missing=0)
    best = policy.judge([0. if x is None else x for x in errors],tol,tail,content)
    if best["status"]=="fail":
        return dict(status="fail",lower=0.,upper=best["upper"],width=best["upper"],
                    hits=best["hits"]-missing,missing=missing)
    return dict(policy.judge(errors,tol,tail,content),missing=missing)


def radius(n, comparisons=1, alpha=ALPHA):
    """Two-sided DKW radius of v0.8 step 4, with its family read as the comparisons made together."""
    if n<1 or comparisons<1 or not 0<alpha<1:
        raise ValueError("invalid band")
    return math.sqrt(math.log(2*comparisons/alpha)/(2*n))


def drift(values, law, limits, comparisons=1, alpha=ALPHA):
    """Compare one input of every request in a window with its declared law. Inclusive CDF.

    "no departure" is never evidence that the context is unchanged.
    """
    a,b = limits
    if law not in LAWS or not a<b or (law=="log_uniform" and a<=0):
        raise ValueError("undeclared law")
    values = list(values)
    eps = radius(len(values),comparisons,alpha)
    if any(v is None or not math.isfinite(v) or not a<=v<=b for v in values):
        return dict(status="departs",reason="value outside the declared limits",
                    distance=None,radius=eps,n=len(values))
    n = len(values)
    cdf = [LAWS[law](x,a,b) for x in sorted(values)]
    distance = max(max((i+1)/n-f,f-i/n) for i,f in enumerate(cdf))
    return dict(status="departs" if distance>eps else "no departure",
                reason="empirical CDF outside the band" if distance>eps else None,
                distance=distance,radius=eps,n=n)


def drift_window(inputs, laws, comparisons=None, alpha=ALPHA):
    """Every declared random input of a window, one at a time. Any departure marks the window."""
    if set(inputs)!=set(laws) or not laws:
        raise ValueError("every declared random input is compared, and no other")
    k = len(laws) if comparisons is None else comparisons
    if k<len(laws):
        raise ValueError("comparisons cannot be fewer than the inputs compared")
    rows = {name:drift(inputs[name],*laws[name],comparisons=k,alpha=alpha) for name in laws}
    return dict(status="departs" if any(r["status"]=="departs" for r in rows.values())
                else "no departure",inputs=rows)


def plan(size, n, slots, rounds=1, alpha=ALPHA, content=CONTENT, rate=RATE):
    """What a declared window buys. `size` has no default: no source gives one."""
    tail = share(slots,rounds,alpha)
    check = guard(size,n,tail,content)
    if not check["ok"]:
        raise ValueError("step 6 is not shown conservative for this window, use another length")
    accept,fail = counts(n,tail,content)
    return dict(window=size,checks=n,fraction=n/size,slots=slots,rounds=rounds,tail=tail,
                content=content,alpha=alpha,
                accept_up_to_misses=None if accept is None else n-accept,
                fail_from_misses=None if fail is None else n-fail,
                guard=check,
                # If the picks behaved as independent draws succeeding at the v0.9 planning rate.
                at_planning_rate=dict(rate=rate,
                    accept=float(binom.sf(accept-1,n,rate)) if accept is not None else 0.,
                    fail=float(binom.cdf(fail,n,rate)) if fail is not None else 0.),
                step6_sha256=sha(V09/"policy.py"))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description="What a declared watch window buys (v0.11 step 8).")
    parser.add_argument("--window",type=int,required=True,help="requests per window, the owner's budget")
    parser.add_argument("--checks",type=int,required=True,help="default: the state's step 6 calibration count")
    parser.add_argument("--slots",type=int,required=True,help="multiplicity step 6 registered")
    parser.add_argument("--rounds",type=int,default=1,help="windows one joint statement covers")
    args = parser.parse_args()
    print(json.dumps(plan(args.window,args.checks,args.slots,args.rounds),indent=1))
