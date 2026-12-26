"""Offline gates for v0.11 step 8, run from this directory. No solver, no fitting, no data.

Written as plain functions so tests/test_watch.py can run the same gates under unittest.
The rule under test is the packaged one, uqais.watch_v011 (pip install -e . or PYTHONPATH=src).
"""
import inspect
import json
import math
import re
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import hypergeom

from uqais import watch_v011 as w

HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE/"design.json").read_text())
V09 = json.loads((HERE.parent/"interaction-v09"/"design.json").read_text())
FROZEN = DESIGN["frozen"]
ROWS = list(zip(FROZEN["slots"],FROZEN["checks"],FROZEN["accept_up_to_misses"],
                FROZEN["fail_from_misses"],strict=True))


def raises(call,*args,**kwargs):
    try:
        call(*args,**kwargs)
    except (ValueError,TypeError):
        return True
    return False


def test_pins():
    # Step 6, its design and the two protocol texts this rule rests on are the reviewed ones.
    for path,digest in DESIGN["pins"].items():
        assert w.sha(HERE/path)==digest, path
    assert (w.CONTENT,w.ALPHA,w.RATE)==(V09["content"],V09["alpha"],V09["planning_rate"])
    # The module takes its numbers from the v0.9 design and names none of its own.
    source = inspect.getsource(w)
    assert not re.search(r"(?<![\w.])0?\.(9|05|98|025)\b",source)


def test_step6_unchanged():
    # On complete answers the window verdict is step 6's own output, field for field.
    for slots,n,_,_ in ROWS:
        tail = w.share(slots)
        for misses in range(n+1):
            errors = [1.]*misses+[0.]*(n-misses)
            assert w.verdict(errors,.5,tail)==dict(w.policy.judge(errors,.5,tail),missing=0)
    # The share is step 6's own tail with one family, then split over rounds.
    for slots in FROZEN["slots"]:
        assert w.share(slots)==w.policy.plan(slots,families=1)["tail"]
        assert w.share(slots,rounds=3)==w.share(3*slots)
    assert raises(w.share,0) and raises(w.share,1,0) and raises(w.share,1.5) and raises(w.share,True)


def test_counts():
    for slots,n,accept,fail in ROWS:
        tail = w.share(slots)
        hits_accept,hits_fail = w.counts(n,tail)
        assert (n-hits_accept,n-hits_fail)==(accept,fail)
        for misses in range(n+1):
            status = w.policy.judge([1.]*misses+[0.]*(n-misses),.5,tail)["status"]
            assert status==("accept" if misses<=accept else "fail" if misses>=fail else "insufficient")
    below = FROZEN["no_accept_below"]-1
    assert w.counts(below,w.share(1))[0] is None
    # A clean window of the one-slot size cannot accept once the risk is shared over two rounds.
    assert w.counts(FROZEN["checks"][0],w.share(1,rounds=2))[0] is None


def test_guard():
    # Every window length from the check count to the v0.9 cap, for each frozen design.
    for slots,n,_,_ in ROWS:
        tail = w.share(slots)
        for size in range(n,V09["max_n"]+1):
            assert w.guard(size,n,tail)["ok"], (slots,n,size)
        census = w.guard(n,n,tail)
        assert census["false_accept"]==0.  # all checked: a short window cannot show enough hits
    # The two boundary windows are the worst ones: brute force over every possible window.
    content = Fraction(str(w.CONTENT))
    for slots,n,_,_ in ROWS[:2]:
        tail = w.share(slots)
        accept,fail = w.counts(n,tail)
        for size in (n,n+1,2*n+1,FROZEN["synthetic_window"]):
            g = w.guard(size,n,tail)
            short = [h for h in range(size+1) if Fraction(h,size)<content]
            enough = [h for h in range(size+1) if Fraction(h,size)>=content]
            assert g["need"]==enough[0]
            assert max(hypergeom.sf(accept-1,size,h,n) for h in short)<=g["false_accept"]+1e-15
            assert max(hypergeom.cdf(fail,size,h,n) for h in enough)<=g["false_fail"]+1e-15
    assert raises(w.guard,35,36,w.share(1)) and raises(w.guard,36,0,w.share(1))


def test_picks():
    size,n,seed = FROZEN["synthetic_window"],FROZEN["checks"][0],DESIGN["seed"]["test"]
    first = w.picks(seed,0,0,size,n)
    assert first==w.picks(seed,0,0,size,n) and w.seal(first)==FROZEN["synthetic_picks_sha256"]
    assert len(set(first))==n and first==sorted(first) and 0<=first[0] and first[-1]<size
    assert len({tuple(w.picks(seed,s,k,size,n)) for s in range(3) for k in range(3)})==9
    assert w.picks(seed,0,0,n,n)==list(range(n))
    assert raises(w.picks,seed,0,0,n-1,n) and raises(w.picks,seed,0,0,size,0)
    # Blind by construction: the draw has no argument that could carry a request or a prediction.
    assert list(inspect.signature(w.picks).parameters)==["seed","state","window","size","n"]
    # Each position is picked equally often over many windows (uniform without replacement).
    tally = np.zeros(size)
    windows = 2000
    for k in range(windows):
        tally[w.picks(seed,1,k,size,n)] += 1
    expected = windows*n/size
    assert abs(tally.mean()-expected)<1e-9 and np.abs(tally-expected).max()<6*math.sqrt(expected)


def test_missing():
    slots,n,_,fail = ROWS[0]
    tail = w.share(slots)
    def window(misses,missing):
        return [1.]*misses+[None]*missing+[0.]*(n-misses-missing)
    done = w.verdict(window(fail,1),.5,tail)
    assert (done["status"],done["missing"],done["hits"],done["lower"])==("fail",1,n-fail-1,0.)
    assert w.verdict(window(fail-1,1),.5,tail)["status"]=="unassessed"
    assert w.verdict(window(0,1),.5,tail)["status"]=="unassessed"
    # Early fail: the fail count is reached while the rest of the window has not run.
    assert w.verdict(window(fail,n-fail),.5,tail)["status"]=="fail"
    assert w.verdict(window(fail-1,n-fail+1),.5,tail)["status"]=="unassessed"
    # Never an early or partial accept, and invalid answers stay unassessed as in step 6.
    assert w.verdict(window(0,n),.5,tail)["status"]=="unassessed"
    assert w.verdict([],.5,tail)["status"]=="unassessed"
    assert w.verdict([1.]*n+[float("nan")],.5,tail)["status"]=="unassessed"
    assert w.verdict([1.]*n+[None,-1.],.5,tail)["status"]=="unassessed"


def test_drift():
    v08 = json.loads((HERE.parent/"interval-v08"/"finite.json").read_text())
    family = json.loads((HERE.parent/"interval-v08"/"design.json").read_text())["family"]
    assert w.radius(v08["n"],family)==v08["epsilon"]  # the v0.8 band, digit for digit
    low,high = V09["pipe"]["log_uniform"]
    size = FROZEN["synthetic_window"]
    rng = np.random.default_rng([DESIGN["seed"]["test"],0,0])
    drawn = [float(math.exp(rng.uniform(math.log(low),math.log(high)))) for _ in range(size)]
    same = w.drift(drawn,"log_uniform",[low,high])
    assert same["status"]=="no departure" and same["distance"]<=same["radius"]==w.radius(size)
    middle = math.sqrt(low*high)
    bunched = [x if x<middle else low*x/middle for x in drawn]  # upper half folded onto the lower
    assert w.drift(bunched,"log_uniform",[low,high])["status"]=="departs"
    assert w.drift([middle]*size,"log_uniform",[low,high])["status"]=="departs"
    outside = w.drift(drawn[:-1]+[high*2],"log_uniform",[low,high])
    assert (outside["status"],outside["distance"])==("departs",None)
    assert w.drift(drawn[:-1]+[None],"log_uniform",[low,high])["status"]=="departs"
    # More comparisons made together widen the band, as the v0.8 family does.
    assert w.radius(size,4)>w.radius(size,1)
    flat = [float(x) for x in rng.uniform(1.,3.,size)]
    both = w.drift_window(dict(a=drawn,b=flat),dict(a=("log_uniform",[low,high]),b=("uniform",[1.,3.])))
    assert both["status"]=="no departure" and both["inputs"]["a"]["radius"]==w.radius(size,2)
    moved = w.drift_window(dict(a=bunched,b=flat),dict(a=("log_uniform",[low,high]),b=("uniform",[1.,3.])))
    assert moved["status"]=="departs" and moved["inputs"]["b"]["status"]=="no departure"
    assert raises(w.drift_window,dict(a=drawn),dict(a=("log_uniform",[low,high]),b=("uniform",[1.,3.])))
    assert raises(w.drift,drawn,"normal",[low,high]) and raises(w.drift,drawn,"log_uniform",[0,high])
    # An even sweep over the whole range matches the law one input at a time. It is not flagged,
    # which is why "no departure" is never read as proof that requests are draws from the law.
    step = (math.log(high)-math.log(low))/size
    sweep = [math.exp(math.log(low)+(i+.5)*step) for i in range(size)]
    assert w.drift(sweep,"log_uniform",[low,high])["status"]=="no departure"


def test_false_alarm():
    # Under the declared law the band flags fewer windows than its stated chance (seeded replay).
    low,high = V09["pipe"]["log_uniform"]
    size,trials,flagged = FROZEN["checks"][0],2000,0
    rng = np.random.default_rng([DESIGN["seed"]["test"],9,9])
    for _ in range(trials):
        block = np.exp(rng.uniform(math.log(low),math.log(high),size)).tolist()
        flagged += w.drift(block,"log_uniform",[low,high])["status"]=="departs"
    assert flagged<=w.ALPHA*trials


def test_plan():
    size,n = FROZEN["synthetic_window"],FROZEN["checks"][0]
    p = w.plan(size,n,1)
    assert (p["tail"],p["fraction"],p["accept_up_to_misses"],p["fail_from_misses"])==(
        w.share(1),n/size,FROZEN["accept_up_to_misses"][0],FROZEN["fail_from_misses"][0])
    assert p["guard"]["ok"] and max(p["guard"]["false_accept"],p["guard"]["false_fail"])<=p["tail"]
    assert p["step6_sha256"]==DESIGN["pins"]["../interaction-v09/policy.py"]
    assert p["at_planning_rate"]["rate"]==V09["planning_rate"]
    assert math.isclose(p["at_planning_rate"]["accept"],V09["planning_rate"]**n)
    assert p["at_planning_rate"]["fail"]<p["tail"]
    two = w.plan(size,n,1,rounds=2)
    assert two["tail"]==p["tail"]/2 and two["accept_up_to_misses"] is None
    assert json.loads(json.dumps(p))==p
    assert raises(w.plan,n-1,n,1) and raises(w.plan,size,n,0)
    assert raises(w.plan,n=n,slots=1)  # the window length has no default
