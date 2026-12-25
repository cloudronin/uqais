"""Model-neutral conditional CDF admission. Evidence identity and sampling are caller obligations."""
from math import isfinite, log, sqrt


def absent(reason):
    return dict(decision="not assessed",reason=reason,lower=0.,upper=1.,worst_upper=1.,
                exceedance=1.,width=1.,emp_min=None,emp_max=None)


def decide(low,high,worst,c,emp=None):
    if not 0<=low<=worst<=high<=1 or not 0<c<1:
        return absent("invalid probability range")
    outcome = "accept" if low>=c else ("fails content" if worst<c else "insufficient evidence")
    return dict(decision=outcome,reason="",lower=low,upper=high,worst_upper=worst,
                exceedance=1-low,width=high-low,emp_min=min(emp) if emp else None,
                emp_max=max(emp) if emp else None)


def numbers(xs):
    return bool(xs) and all(type(x) in (int,float) and isfinite(x) and x>=0 for x in xs)


def evaluate(groups,t,c,*,scope,family,alpha=.05):
    """One complete sample list per fixed alternative. None marks a failed attempt."""
    if not numbers([t]) or not groups or not all(numbers(g) for g in groups):
        return absent("missing, invalid or incomplete state")
    if type(family)!=int or family<len(groups) or not 0<alpha<1:
        return absent("invalid family")
    if scope not in ("iid","roster"):
        return absent("no justified conditional sampling law")
    hits = [sum(x<=t for x in g)/len(g) for g in groups]
    eps = [sqrt(log(2*family/alpha)/(2*len(g))) if scope=="iid" else 0 for g in groups]
    low = min(max(0,h-e) for h,e in zip(hits,eps))
    high = [min(1,h+e) for h,e in zip(hits,eps)]
    return decide(low,max(high),min(high),c,hits)


def enclosure(box,t,c,witnesses=()):
    if box.get("reason"):
        return absent(box["reason"])
    def bounds(b):
        lo,hi = b.get("lower",[]),b.get("upper",[])
        if (not numbers(lo) or not numbers(hi) or len(lo)!=len(hi)
                or any(x>y for x,y in zip(lo,hi))):
            raise ValueError
        return sum(x<=t for x in hi)/len(hi),sum(x<=t for x in lo)/len(lo)
    try:
        lower,upper = bounds(box)
        return decide(lower,upper,min([upper]+[bounds(w)[1] for w in witnesses]),c)
    except ValueError:
        return absent("incomplete proof")
