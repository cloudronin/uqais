"""Read only bound residuals from versioned archives. No network or inference."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from sample import cfg, sha

NET = Path("../drivaernet")
ML = Path("../drivaerml")
spec = spec_from_file_location("net_prepare",NET/"prepare.py")
prep = module_from_spec(spec)
spec.loader.exec_module(prep)


def extract():
    out = {"ml":defaultdict(list),"net":defaultdict(list)}
    ml = ML/"remit-v05/cases/drivaerml.csv"
    net = NET/"results/study.csv"
    split = json.loads(Path("../splits/drivaerml.json").read_text())
    ml_ids = set(split["parts"]["bound"])
    with (NET/"cases.csv").open() as f:
        roles = {r["id"]:r["role"] for r in csv.DictReader(f) if r["role"]=="method"}
    net_ids = set(prep.parts(roles,880,cfg["net_rep"])["bound"])
    assert len(ml_ids)==60 and len(net_ids)==352
    inventory = {}
    for name,file,key,ids in [("ml",ml,"run",ml_ids),("net",net,"id",net_ids)]:
        seen = set()
        with file.open() as f:
            for row in csv.DictReader(f):
                if row[key] not in ids:
                    continue
                assert row[key] not in seen
                seen.add(row[key])
                if name=="ml":
                    assert row["part"]=="bound" and row["synthetic"]=="0"
                    state = row["stratum"]
                else:
                    assert row["role"]=="method"
                    state = row["car_type"]
                error = abs(float(row["pred"])-float(row["truth"]))
                if name=="net":
                    assert abs(error-float(row["abs_error"]))<1e-12
                out[name][state].append(error)
        assert seen==ids
        inventory[name] = dict(source=str(file),sha256=sha(file),n={s:len(x) for s,x in out[name].items()})
    assert sorted(inventory["ml"]["n"].values())==[20,40]
    assert sorted(inventory["net"]["n"].values())==[88]*4
    return out,inventory


if __name__=="__main__":
    print(extract()[1])
