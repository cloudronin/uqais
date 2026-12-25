"""Real-function Morrison and frozen fitted GP. No material property law."""
import inspect
import json
import math
import time
from pathlib import Path

from flint import arb as A, ctx
from sample import cfg, D

ctx.prec = 128


def export():
    inner = inspect.getclosurevars(D.sphere_surrogate()).nonlocals["predict"]
    fit = inspect.getclosurevars(inner).nonlocals
    gp = fit["gp"]
    return dict(mu=fit["mu"].tolist(),sd=fit["sd"].tolist(),centers=gp.X_train_.tolist(),
                weights=gp.alpha_.tolist(),scale=float(gp.kernel_.k1.k1.constant_value),
                lengths=gp.kernel_.k1.k2.length_scale.tolist(),mean=float(gp._y_train_mean.item()),
                std=float(gp._y_train_std.item()))


def positive(x):
    if not x.is_finite() or not x>0:
        raise ArithmeticError("not strictly positive")
    return x


def reference(r):
    positive(r)
    if not r<=1000000:
        raise ArithmeticError("outside Morrison domain")
    v = r/263000
    return positive(24/r + A("2.6")*(r/5)/(1+(r/5)**A("1.52"))
                    + A("0.411")*v**A("-7.94")/(1+v**(-8))
                    + (r/1000000)/4/(1+r/1000000))


def prediction(u,m):
    x = ((A(1)/50).log()-m["mu"][0])/m["sd"][0]
    y = (u.log()-m["mu"][1])/m["sd"][1]
    mid = y.mid()
    a,b = map(A,m["lengths"])
    value = deriv = A(0)
    for (c,d),w in zip(m["centers"],m["weights"],strict=True):
        weight = A(w)*(-((x-c)/a)**2/2).exp()
        value += weight*(-((mid-d)/b)**2/2).exp()
        deriv -= weight*(-((y-d)/b)**2/2).exp()*(y-d)/(b*b)
    return A(m["mean"])+A(m["std"])*m["scale"]*(value+deriv*(y-mid))


def enclose(lo,hi,bins):
    if not 0<lo<=hi:
        return {"reason":"nonpositive denominator or invalid interval"}
    steps = cfg["sphere_steps"]
    pieces = [positive((lo+(hi-lo)*A(i).union(A(i+1))/steps)/10**9) for i in range(steps)]
    lower,upper = [],[]
    for u,pred in bins:
        low,high = math.inf,0
        for nu in pieces:
            e = abs(pred/reference(u/50/nu)-1)
            if not e.is_finite():
                raise ArithmeticError("nonfinite enclosure")
            low = min(low,math.nextafter(float(e.lower()),-math.inf))
            high = max(high,math.nextafter(float(e.upper()),math.inf))
        lower.append(max(0,low))
        upper.append(high)
    return dict(lower=lower,upper=upper)


def main():
    start = time.monotonic()
    model = export()
    Path("sphere-model.json").write_text(json.dumps(model,indent=1)+"\n")
    n = cfg["sphere_bins"]
    edges = [(A(5).log()*i/n).exp() for i in range(n+1)]
    bins = [(u,prediction(u,model)) for u in [a.union(b) for a,b in zip(edges,edges[1:])]]
    out = {}
    for lo,hi in cfg["viscosity_nano"]:
        try:
            out[f"{lo}-{hi}"] = enclose(lo,hi,bins)
        except ArithmeticError as e:
            out[f"{lo}-{hi}"] = {"reason":str(e)}
    Path("sphere-boxes.json").write_text(json.dumps(out,allow_nan=False)+"\n")
    print("sphere enclosure seconds", time.monotonic()-start)


if __name__=="__main__":
    main()
