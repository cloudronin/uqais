"""Independent expression order, same team and arithmetic library. Historical pipe only."""
import json
from pathlib import Path
from flint import arb as A, ctx
import numpy as np

ctx.prec = 256
root = Path("../interval-v08")
m = json.loads((root/"model.json").read_text())
boxes = json.loads((root/"boxes.json").read_text())


def error(r,p):
    x,y = [(z.log()/A(10).log()-u)/s for z,u,s in zip([r,p],m["mu"],m["sd"])]
    a,b = m["lengths"]
    expansion = sum(w*(-(((x-c)/a)**2+((y-d)/b)**2)/2).exp()
                    for (c,d),w in zip(m["centers"],m["weights"]))
    pred = (A(m["mean"])+A(m["std"])*m["scale"]*expansion).exp()
    nu = A(4364)/1000
    if r>2300:
        z = r if r>4000 else A(4000)
        h = 8*(9*z.log()/A(10).log()/5-3*A(1)/2)**2
        turb = (z-1000)*p/(h+A(127)/10*h.sqrt()*(p**(A(2)/3)-1))
        nu = turb if r>4000 else ((4000-r)*nu+(r-2300)*turb)/1700
    return abs(pred/nu-1)


checks = 0
for key,box in boxes.items():
    if "reason" in box:
        continue
    a,b = map(int,key.split("-"))
    for r in {a,b,(a+b)/2,*[z for z in [2300,4000] if a<=z<=b]}:
        for j in (0,1,127,128,254,255):
            for edge in (j,j+1):
                p = A(7)/10*A(10)**(A(edge)/256)
                e = error(A(r),p)
                assert e < box["upper"][j] and (not box["lower"][j] or e > box["lower"][j])
                checks += 1
print(checks,"256-bit ungrouped edge comparisons passed")
assert A(.7) < A(7)/10
print("binary64 0.7 is below the real endpoint. No deployment inclusion inferred.")
for a in (2300,4000):
    print("binary32 collapses neighbors at",a,np.float32(np.nextafter(float(a),0.))==a)
