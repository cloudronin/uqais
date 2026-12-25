"""Validated real pipe model. Run from studies/interval-v08."""
import json
import math
from functools import cache
from pathlib import Path

from flint import arb, ctx

design = json.loads(Path("design.json").read_text())
ctx.prec = design["precision"]
model = json.loads(Path("model.json").read_text())
A = arb
LOG = A(10).log()
LAM = A("4.364")
N = design["pr_bins"]


def positive(x):
    if not x.is_finite() or not x > 0:
        raise ArithmeticError("positivity not established")
    return x


def reference(r, p, branch):
    if branch == 0:
        return LAM
    t = A(4000) if branch == 1 else r
    f = 1 / (8 * positive(A("1.8") * t.log()/LOG - A("1.5"))**2)
    denom = positive(1 + A("12.7") * f.sqrt() * ((p.log()*2/3).exp()-1))
    nu = f*(t-1000)*p/denom
    if branch == 1:
        nu = LAM + (r-2300)/1700 * (nu-LAM)
    return positive(nu)


def standardized(x, j):
    return (x.log()/LOG - A(model["mu"][j])) / positive(A(model["sd"][j]))


def basis(x, center, j):
    z = (x-A(center)) / positive(A(model["lengths"][j]))
    return (-z*z/2).exp()


def pr_column(p):
    """Group equal Re centers and enclose each sum over Pr via mean value."""
    x = standardized(p, 1)
    mid = x.mid()
    length = A(model["lengths"][1])
    grouped = {}
    for (r, c), w in zip(model["centers"], model["weights"], strict=True):
        value, derivative = grouped.get(r, (A(0), A(0)))
        grouped[r] = (value + A(w)*basis(mid, c, 1),
                      derivative - A(w)*basis(x, c, 1)*(x-A(c))/(length*length))
    return {r: value + derivative*(x-mid) for r, (value, derivative) in grouped.items()}


@cache
def columns():
    edges = [A(7)/10*(LOG*i/N).exp() for i in range(N+1)]
    bins = [a.union(b) for a, b in zip(edges, edges[1:])]
    return [(p, pr_column(p)) for p in bins]


def rectangle_row(r, branch):
    x = standardized(r, 0)
    kernels = {c: basis(x, c, 0) for c in columns()[0][1]}
    factor = A(model["std"])*A(model["scale"])
    for p, coeff in columns():
        mean = sum(kernels[c]*v for c, v in coeff.items())
        pred = (A(model["mean"]) + factor*mean).exp()
        err = abs(pred/reference(r, p, branch)-1)
        if not err.is_finite():
            raise ArithmeticError("unbounded error")
        yield (max(0., math.nextafter(float(err.lower()), -math.inf)),
               math.nextafter(float(err.upper()), math.inf))


def enclose(lo, hi):
    if not design["domain"][0] <= lo <= hi <= design["domain"][1]:
        raise ValueError("outside domain")
    lower, upper = [math.inf]*N, [0.]*N
    pieces = []
    for branch, (a, b) in enumerate([(200, 2300), (2300, 4000), (4000, 50000)]):
        left, right = max(a, lo), min(b, hi)
        if left > right:
            continue
        n = max(1, math.ceil(500*(right-left)/left))
        pieces.append([branch, left, right, n])
        for i in range(n):
            r = A(left) + A(right-left)*A(i).union(A(i+1))/n
            for j, (low, high) in enumerate(rectangle_row(r, branch)):
                lower[j] = min(lower[j], low)
                upper[j] = max(upper[j], high)
    if not all(math.isfinite(v) for v in lower+upper):
        raise ArithmeticError("missing enclosure")
    return dict(pieces=pieces, lower=lower, upper=upper)
