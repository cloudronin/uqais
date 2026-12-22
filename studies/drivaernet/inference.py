"""Sequential scale selection, one untouched wiring check, then conditional study inference."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np

from prepare import HERE, SOURCES, NAMES, prepare, read_cases, sha, verify, write_csv

LIMIT = 0.80
STAGES = ("train", "validation", "study")
ROLES = ({"train_box"}, {"validation"}, {"method", "audit"})


def model(root, *, fused=True):
    for name, spec in SOURCES["model"].items():
        verify(root/name, spec)
    import paddle
    if paddle.__version__ != "3.2.2":
        raise ValueError("Use PaddlePaddle 3.2.2")
    paddle.set_device("cpu")
    paddle.seed(1)
    spec = importlib.util.spec_from_file_location("regdgcnn", root/"regdgcnn.py")
    arch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(arch)
    net = arch.RegDGCNN(("vertices",), ("cd_value",), ("weight_keys",),
                         dict(k=40, emb_dims=512, dropout=.4), output_channels=1)
    state = paddle.load(str(root/"model.pdparams"))
    # The checkpoint stores each shared BatchNorm once. Paddle 3.2 also
    # lists it by its path in the Sequential. Require tensor identity.
    params = net.state_dict()
    for i in range(1, 6):
        for field in ("weight", "bias", "_mean", "_variance"):
            alias, key = f"conv{i}.1.{field}", f"bn{i}.{field}"
            if params[alias] is not params[key] or alias in state:
                raise ValueError(f"Unexpected parameter layout: {alias}")
            state[alias] = state[key]
    missing, extra = net.set_state_dict(state)
    if missing or extra:
        raise ValueError((missing, extra))
    net.eval()
    if fused:
        from cpu import fused_edges
        fused_edges(arch, net)
    else:
        # Reference comparison on synthetic data only. CPU has no GPU cache.
        from types import SimpleNamespace
        arch.paddle = SimpleNamespace(**{**vars(paddle), "device":SimpleNamespace(empty_cache=lambda:None)})


    @paddle.no_grad()
    def predict(points):
        if points.shape != (5000,3) or points.dtype != np.float32 or not np.isfinite(points).all():
            raise ValueError("Invalid input")
        vertices = paddle.to_tensor(points[None,:,:].copy())
        return float(net({"vertices":vertices})["cd_value"].item())
    return predict


class Samples:
    def __init__(self, root):
        folder = root/"samples"
        files = SOURCES["samples"]["files"]
        for f, spec in files.items():
            verify(folder/f, spec)
        manifest = json.loads((folder/"manifest.json").read_text())
        self.index = {}
        for shard in manifest["shards"]:
            name = shard["file"]
            if files[name]["sha256"] != shard["sha256"]:
                raise ValueError(name)
            x = np.load(folder/name, mmap_mode="r", allow_pickle=False)
            if x.shape != (len(shard["ids"]),5000,3) or x.dtype != np.float32:
                raise ValueError("Wrong shard format")
            for i, car in enumerate(shard["ids"]):
                self.index[car] = (x,i)
        if sorted(self.index) != sorted(manifest["roles"]):
            raise ValueError("Shard membership mismatch")

    def __getitem__(self, car):
        batch, i = self.index[car]
        return batch[i]


def truth(row, choice):
    if choice["option"] == "A":
        return row["cd_published"]
    if choice["option"] == "B":
        return row["cd_published"] * row["area_m2"] / choice["Aref_m2"]
    raise ValueError("Unknown scale")


def scores(rows, choice):
    y = [truth(r, choice) for r in rows]
    mean = math.fsum(y)/len(y)
    sse = math.fsum((r["pred"]-v)**2 for r,v in zip(rows,y))
    sst = math.fsum((v-mean)**2 for v in y)
    if not sst or not math.isfinite(sse):
        raise ValueError("Invalid metric inputs")
    return dict(n=len(y), SSE=sse, MSE=sse/len(y), RMSE=math.sqrt(sse/len(y)),
                R2=1-sse/sst)


def calibrate(rows):
    if len(rows) != 300 or any(r["role"]!="train_box" or r["car_type"]!="F_D" for r in rows):
        raise ValueError("Training fastbacks only")
    x = [r["cd_published"]*r["area_m2"] for r in rows]
    beta = math.fsum(a*r["pred"] for a,r in zip(x,rows))/math.fsum(a*a for a in x)
    if not math.isfinite(beta) or beta <= 0:
        raise ValueError("No positive finite reference area")
    options = [dict(option="A",Aref_m2=None), dict(option="B",Aref_m2=1/beta)]
    fit = {o["option"]:scores(rows,o) for o in options}
    choice = min(options, key=lambda o:fit[o["option"]]["SSE"])
    return dict(training=fit, fitted_Aref_m2=1/beta, frozen=choice)


def check_gate(record):
    if not (record.get("passed") is True and record["validation"]["n"]==150
            and record["validation"]["R2"] >= LIMIT):
        raise ValueError("STOP. Validation failed. Study inference prohibited.")


def write_once(path, record):
    with path.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")


def git(*args):
    return subprocess.check_output(["git","-C",str(HERE),*args],text=True).strip()


def cohort(stage, rows, output, prereg):
    index = STAGES.index(stage)
    group = [r for r in rows if r["role"] in ROLES[index]]
    if (len(group)!=sum(NAMES[k] for k in ROLES[index])
            or len({r["id"] for r in group})!=len(group)):
        raise ValueError("Invalid cohort")
    if index < 2 and any(r["car_type"]!="F_D" for r in group):
        raise ValueError("F_D only")
    if not index:
        return group, None
    fit = json.loads((output/"freeze.json").read_text())
    if fit["prereg"]!=prereg or fit["predictions_sha256"]!=sha(output/"train.csv"):
        raise ValueError("Changed calibration")
    if index == 2:
        gate = json.loads((output/"validation.json").read_text())
        check_gate(gate)
        if (gate["prereg"]!=prereg or gate["freeze_sha256"]!=sha(output/"freeze.json")
                or gate["predictions_sha256"]!=sha(output/"validation.csv")):
            raise ValueError("Changed validation")
    return group, fit["frozen"]


def start_worker(root):
    global forward, clouds
    forward, clouds = model(root), Samples(root)


def predict_one(car):
    return forward(clouds[car])


def main(stage, root, output, prereg):
    if git("rev-parse",prereg+"^{commit}")!=prereg:
        raise ValueError("Pass the complete pre-registration SHA")
    for name in ("cases.csv","prereg.md","reference.remit.json","selection.json","sources.json",
                 "inference.py","prepare.py","analysis.py","cpu.py"):
        if git("hash-object",name)!=git("rev-parse",prereg+":studies/drivaernet/"+name):
            raise ValueError(f"Changed since registration: {name}")
    rows = read_cases()
    if prepare(root) != rows:
        raise ValueError("Cases changed")
    output.mkdir(parents=True, exist_ok=True)
    report = output/("freeze.json" if stage=="train" else stage+".json")
    if report.exists():
        raise SystemExit("Completed stage. No rerun.")
    group, choice = cohort(stage, rows, output, prereg)
    progress = output/(stage+".jsonl")
    done = {}
    if progress.exists():
        for line, expected in zip(progress.read_text().splitlines(), group+[{ }]):
            row = json.loads(line)
            if row["prereg"]!=prereg or row["id"]!=expected["id"]:
                raise ValueError("Mismatched partial run")
            done[row["id"]] = row["pred"]
    start = time.monotonic()
    print(f"Starting {stage}, {len(done)} of {len(group)} saved",flush=True)
    remaining = [r["id"] for r in group if r["id"] not in done]
    with ProcessPoolExecutor(max_workers=4, initializer=start_worker, initargs=(root,),
                             mp_context=multiprocessing.get_context("spawn")) as pool, progress.open("a",buffering=1) as f:
        results = pool.map(predict_one,remaining)
        for i,r in enumerate(group,1):
            car = r["id"]
            if car not in done:
                done[car] = next(results)
                f.write(json.dumps(dict(id=car,pred=done[car],prereg=prereg),allow_nan=False)+"\n")
            r["pred"] = done[car]
            if i<=3 or i%10==0:
                print(f"{stage} {i}/{len(group)} in {time.monotonic()-start:.1f}s",flush=True)
    summary = dict(prereg=prereg, stage=stage, count=len(group))
    if stage=="train":
        summary.update(calibrate(group))
        choice=summary["frozen"]
    else:
        summary.update(frozen=choice,freeze_sha256=sha(output/"freeze.json"))
    if stage=="validation":
        metric = scores(group,choice)
        summary.update(validation=metric,threshold=LIMIT,passed=metric["R2"]>=LIMIT)
    for r in group:
        r["truth"] = truth(r,choice)
        r["abs_error"] = abs(r["truth"]-r["pred"])
    path = output/(stage+".csv")
    write_csv(path, group)
    summary["predictions_sha256"] = sha(path)
    write_once(report,summary)
    print(json.dumps(summary,indent=2))
    if stage=="validation":
        check_gate(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=STAGES)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("prereg")
    main(**vars(p.parse_args()))
