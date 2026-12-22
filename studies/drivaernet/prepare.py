"""Freeze the cases from truth, geometry and the authors' splits. No inference."""
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text())
TYPES = ("F_D", "F_S", "E_S", "N_S")
DIMS = ("length", "width", "height")
TRAITS = ("body", "underbody", "wheel")
SELECTION = "uqais-nwc27-drivaernet-v1:"
SEED = "uqais-stl-5000-v1:"
NAMES = {"train_box": 300, "validation": 150, "method": 880, "audit": 600}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path, meta):
    if path.stat().st_size != meta["bytes"] or sha(path) != meta["sha256"]:
        raise ValueError(f"Wrong file or digest: {path}")
    return path


def canonical(name):
    stem, number = name.strip().removeprefix("DrivAer_").rsplit("_", 1)
    if not number.isdigit():
        raise ValueError(name)
    return f"{stem}_{int(number)}"


def read_table(path):
    data = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for key, value in reader:
            key = canonical(key)
            val = float(value)
            if key in data or not math.isfinite(val) or val <= 0:
                raise ValueError(f"Invalid or repeated record {key}")
            data[key] = val
    return data


def order(pool, salt):
    return sorted(pool, key=lambda c: hashlib.sha256((salt+c).encode()).digest())


def cut(ordered, n):
    # Per type. Nearest whole counts for build and bound, remaining cases held back.
    b = (35*n + 50)//100
    j = b + (40*n + 50)//100
    return dict(build=ordered[:b], bound=ordered[b:j], kept_back=ordered[j:n])


def parts(roles, size, rep):
    result = {k: [] for k in ("build", "bound", "kept_back")}
    for t in TYPES:
        pool = [c for c in roles if roles[c] == "method" and c.startswith(t+"_")]
        if len(pool) != 220:
            raise ValueError(t)
        ids = order(pool, f"uqais-drivaernet-recut-v1:{rep}:")
        for k, items in cut(ids, size//4).items():
            result[k].extend(items)
    return result


def prepare(root):
    splits = {}
    for k, meta in SOURCES["splits"].items():
        ids = verify(root/(k+".txt"), meta).read_text().split()
        splits[k] = {canonical(c): c.removeprefix("DrivAer_") for c in ids}
        if len(splits[k]) != len(ids):
            raise ValueError("Duplicate split ID")
    train, val, test = (splits[k] for k in ("train", "val", "test"))
    if len(train | val | test) != len(train) + len(val) + len(test):
        raise ValueError("Split overlap")
    if [sum(k.startswith("F_D_") for k in s) for s in (train, val, test)] != [2776, 595, 595]:
        raise ValueError("Unexpected detailed fastback split")
    drag, area = [read_table(verify(root/(k+".csv"), SOURCES["truth"][k])) for k in ("drag", "areas")]
    missing = drag.keys()-area.keys()
    if (len(drag),len(area),len(missing)) != (8121,8007,114) or any(
            not c.startswith("F_S_WWS_WM_") for c in missing):
        raise ValueError("Unexpected area availability")
    def rank(pool, t):
        return order([v for k,v in pool.items() if k.startswith(t+"_") and k in drag and k in area], SELECTION)
    roles = dict.fromkeys(rank(train,"F_D")[:300],"train_box")
    roles.update(dict.fromkeys(rank(val,"F_D")[:150],"validation"))
    for t in TYPES:
        eligible = rank(test if t=="F_D" else train | val, t)
        roles.update(dict.fromkeys(eligible[:220],"method"))
        roles.update(dict.fromkeys(eligible[220:370],"audit"))
    m = json.loads(verify(root/"samples/manifest.json", SOURCES["samples"]["files"]["manifest.json"]).read_text())
    if (m["roles"] != roles or roles != json.loads((HERE/"selection.json").read_text())
            or Counter(roles.values()) != NAMES or m["salt"] != SELECTION or m["seed"] != SEED):
        raise ValueError("Population or seed mismatch")
    fixed = {c:p for p,cs in parts(roles,880,0).items() for c in cs}
    rows = []
    for c, role in sorted(roles.items()):
        key = canonical(c)
        info = m["cars"][c]
        body, bottom, x, y, _ = c.split("_")
        wheel, = [part for part in (x,y) if part.startswith("WW")]
        rows.append(dict(id=c,role=role,split=fixed.get(c,role),car_type=c[:3],
                         body=body,underbody=bottom,wheel=wheel,cd_published=drag[key],
                         area_m2=area[key],**{k:info[k] for k in DIMS}))
    return rows


def read_cases():
    with (HERE/"cases.csv").open() as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in (*DIMS, "cd_published", "area_m2"):
            r[k] = float(r[k])
    return rows


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def form(rows):
    training = [r for r in rows if r["role"]=="train_box"]
    known = {"status":"known"}
    return dict(formVersion="uofa-surrogate-remit/v0.1",
        surrogate=dict(id="PaddleScience-RegDGCNN",inputs=list(DIMS),quantityOfInterest="Cd",
            why="RegDGCNN reads 5,000 XYZ vertices. Full-mesh spans represent geometry for the range box. The CART comparisons use the actual vertices."),
        intendedUse=dict(statement="Rank early car designs by drag at the training flow condition.",
            decisionFed="Run full CFD on the chosen designs before committing to them.",atUseStatements=[],
            useCasePopulation=dict(why="Equal shares of the four declared car types.",
                strata=[dict(name=t,share=.25,where={"body":{"value":t[0]},"underbody":{"value":t[2]}}) for t in TYPES])),
        tolerance=dict(value=.020,errorKind="absolute",solverNumericalError=dict(unknown=True,
            why="No per-car solver uncertainty is supplied. Report the error against CFD separately."),
            why="The green tier allows 20 counts. One count is 0.001 Cd on the frozen scale."),
        range=dict(dataColumns=list(DIMS+TRAITS),
            inputs=[dict(name=k,column=k,knownAtUse=known,why="Full-mesh span known from the candidate design.") for k in DIMS],
            validity=[dict(coordinate=k,min=min(r[k] for r in training),max=max(r[k] for r in training),
                           status="claimed",why="Observed extrema of 300 training fastbacks in metres.") for k in DIMS]),
        edges=dict(groups=[],regimeEdges=[]),
        missing=dict(variables=[dict(name=k,column=k,variedInTraining=False,knownAtUse=known,
              held=dict(value=v,match=dict(kind="exact")),importance="high",howWellKnown="high",
              why="The design ID records this condition. The assumed training population holds it fixed.")
              for k,v in zip(TRAITS,("F","D","WW"))]),
        reviewedBy=dict(kind="agent",name="Codex, reference, not a blind run",version="v0.6",run="DrivAerNet-ref"))


if __name__ == "__main__":
    data = prepare(Path(sys.argv[1]))
    from uofa_cli import remit
    ref = form(data)
    errors = remit.errors(remit.check(ref))
    if errors:
        raise ValueError(errors)
    write_csv(HERE/"cases.csv",data)
    (HERE/"reference.remit.json").write_text(json.dumps(ref,indent=2)+"\n")
    print(Counter(x["split"] for x in data))
