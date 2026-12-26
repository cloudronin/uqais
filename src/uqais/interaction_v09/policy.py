"""v0.9 finite-state rules. No likelihoods on epistemic alternatives."""
import math
from functools import lru_cache

import numpy as np
from scipy.stats import beta, binom


def feasibility(case, x, alt, nuisance, cfg, *, nu=None, re=None):
    """Return status and derived Re. An absent state is not proof of impossibility."""
    if (x not in cfg["levels"] or alt not in cfg["alternatives"]
            or nuisance is None or not cfg["log_uniform"][0] <= nuisance <= cfg["log_uniform"][1]):
        return "unresolved", None
    if case == "sphere":
        if cfg.get("temperature_C") != 20 or alt not in cfg.get("linked_nu_m2_s", {}):
            return "unresolved", None
        expected = cfg["linked_nu_m2_s"][alt]
        if expected != {"air":1.516e-5, "water":1.004e-6}.get(alt):
            return "unresolved", None
        if nu is not None and nu != expected:
            return "inconsistent", None
        actual = nuisance*x/expected
        if not 0 < actual <= 1e6:
            return "unresolved", None
    elif case == "pipe":
        actual = x
        if not 200 <= x <= 50000:
            return "unresolved", None
    elif case == "airfoil":
        actual = nuisance
    else:
        return "unresolved", None
    if re is not None and re != actual:
        return "inconsistent", None
    return "feasible", actual


def same_law(case, x, left, right, left_law, right_law, *, verified):
    """Caller verifies both predictor and reference pins before issuing this gate."""
    return (verified and case=="pipe" and 4000<=x<=50000
            and {left,right}=={"uniform_heat_flux","uniform_wall_temperature"}
            and left_law==right_law==[.7,7])


def estimable(cells, levels, alternatives):
    return (len(set(levels))==len(levels)>=2 and len(set(alternatives))==2
            and set(cells)=={(x,z) for x in levels for z in alternatives})


def interval(hits, n, tail):
    if not 0<=hits<=n or not n or not 0<tail<.5:
        raise ValueError("invalid binomial design")
    return (float(beta.ppf(tail,hits,n-hits+1)) if hits else 0.,
            float(beta.isf(tail,hits+1,n-hits)) if hits<n else 1.)


@lru_cache(None)
def plan(k, alpha=.05, content=.9, rate=.98, power=.95, families=9, cap=2000):
    if k<1:
        raise ValueError("empty family")
    tail = alpha/(2*families*k)
    ns = np.arange(1,cap+1)
    required = binom.isf(tail,ns,content).astype(int)+1
    success = binom.sf(required-1,ns,rate)
    ok = np.flatnonzero(success >= 1-(1-power)/(families*k))
    if not len(ok):
        raise ValueError("no powered design")
    i = int(ok[0])
    n, h = i+1, int(required[i])
    assert interval(h,n,tail)[0]>=content and interval(h-1,n,tail)[0]<content
    return dict(classes=k,n=n,hits=h,tail=tail,power=float(success[i]))


def judge(errors,tol,tail,content=.9,screen_ok=True):
    if (not screen_ok or not errors or
            any(x is None or not math.isfinite(x) or x<0 for x in errors)):
        return dict(status="unassessed",lower=0.,upper=1.,width=1.,hits=None)
    hits = sum(x<=tol for x in errors)
    low,high = interval(hits,len(errors),tail)
    return dict(status="accept" if low>=content else "fail" if high<content else "insufficient",
                lower=low,upper=high,width=high-low,hits=hits)


def contrast(errors, base, tol, margin, indicator):
    """Each independent block is a tuple (alternative 0, alternative 1)."""
    diffs, rates = [], []
    for pair, anchor in zip(errors,base,strict=True):
        if None in (*pair,*anchor):
            continue
        a,b = pair
        c,d = anchor
        diffs.append((b-a)-(d-c))
        rates.append((int(b<=tol)-int(a<=tol))-(int(d<=tol)-int(c<=tol)))
    complete = bool(diffs) and len(diffs)==len(errors)
    def summary(v):
        return dict(mean=float(np.mean(v)) if v else None,
                    se=float(np.std(v,ddof=1)/math.sqrt(len(v))) if len(v)>1 else None)
    return dict(blocks=len(diffs),loss=summary(diffs),hit=summary(rates),
                flag=(bool(abs(np.mean(diffs))>=margin*tol or abs(np.mean(rates))>=indicator)
                      if complete else None))
