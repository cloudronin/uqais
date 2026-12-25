"""T1 draw generator. Only the named phase runs."""
import csv
import hashlib
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import binom

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"interval-v08"))
from freeze import D

cfg = json.loads((HERE/"design.json").read_text())
pipe = json.loads((HERE.parent/"interval-v08/finite.json").read_text())["states"]
states = dict(pipe=pipe,sphere=[D.B.NU_WATER,D.B.NU_AIR],airfoil=cfg["airfoil_alpha"])


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(name,rows):
    with open(name,"w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sizes(k):
    factor = math.log(2*k/cfg["alpha"])/2
    floors = {str(p):math.ceil(factor/(p-.9)**2) if p>.9 else None for p in (1,.99,.98,.95,.90)}
    for n in range(floors["1"],5001):
        need = math.ceil(n*(.9+math.sqrt(factor/n)))
        power = float(binom.sf(need-1,n,cfg["design_hit"]))
        if power>=1-(1-cfg["power"])/k:
            return dict(n=n,hits=need,power=power,floors=floors)
    raise RuntimeError("budget")


def sample(phase):
    start = time.monotonic()
    previous = json.loads(Path("../interval-v07/transfer/results.json").read_text())
    assert sha(shutil.which("xfoil"))==previous["xfoil"]
    if phase=="audit":
        assert sha("decisions.csv")==Path("lock.txt").read_text().strip()
    else:
        assert phase=="calibration"
    records = []
    n = sizes(cfg["family"])["n"]
    seen = set()
    for i,(name,conditions) in enumerate(states.items()):
        predict = getattr(D,name+"_surrogate")()
        reference = getattr(D,name+"_truth")
        queries = list(enumerate(conditions))
        if name=="sphere" and phase=="audit":
            for k,(lo,hi) in enumerate(cfg["viscosity_nano"]):
                if lo>0:
                    queries.extend((10+k,x*1e-9) for x in np.linspace(lo,hi,cfg["sphere_grid"]))
        for j,state in queries:
            rng = np.random.default_rng([cfg[phase],i,j])
            count = (cfg[name+"_audit"] if phase=="audit" else
                     cfg["airfoil_attempts"] if i==2 else n)
            rows = []
            for _ in range(count):
                if i==0:
                    row = dict(Re=state,Pr=D.logu(rng,.7,7.),wall="uniform_heat_flux")
                elif i==1:
                    row = dict(D=.02,U=D.logu(rng,1.,5.),nu=float(state))
                else:
                    row = dict(alpha=state,Re=round(D.logu(rng,6e5,2.8e6),1),transition="free")
                    assert row["Re"] not in D.B.RE_LIST
                assert tuple(row.values()) not in seen
                seen.add(tuple(row.values()))
                rows.append(row)
            for draw,(row,pred) in enumerate(zip(rows,predict(rows),strict=True)):
                answer = reference(row)
                truth = err = None
                if answer is not None:
                    truth = answer["truth"]
                    err = float(abs(pred-truth)/(truth if i<2 else 1))
                    assert math.isfinite(err)
                records.append(dict(case=name,index=j,state=state,draw=draw,inputs=json.dumps(row),
                                    pred=pred,truth=truth,error=err))
    write(phase+".csv",records)
    print(phase,len(records),"attempts, seconds",time.monotonic()-start)


if __name__=="__main__":
    print({k:sizes(k) for k in [14,22]},flush=True)
    sample(sys.argv[1])
