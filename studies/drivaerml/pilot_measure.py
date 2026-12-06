"""Small measuring helpers for pilot.sh. Each prints one JSON object. It reads timings, sizes and
memory only: loss values in the training log are never printed.

    python pilot_measure.py ids <split.json> pilot|monitoring
    python pilot_measure.py bytes <fetch-manifest.tsv>
    python pilot_measure.py train-log <train_stdout.log>
    python pilot_measure.py gpu-mem <nvidia-smi.csv>
    python pilot_measure.py compare <a.mdlus> <b.mdlus>
"""
import datetime as dt
import json
import re
import sys

STAMP = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3})\]")


def stamp(line):
    m = STAMP.match(line)
    return dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S,%f") if m else None


def train_log(path):
    epochs, train_steps, val_steps, val_seconds = [], [], [], []
    took_at = None
    cur_train = cur_val = 0
    for line in open(path, errors="replace"):
        if m := re.search(r"Epoch (\d+) took ([\d.]+) seconds", line):
            epochs.append(float(m.group(2)))
            train_steps.append(cur_train)
            took_at = stamp(line)
            cur_train = 0
        elif m := re.search(r"batch: (\d+), VAL loss norm", line):
            cur_val = max(cur_val, int(m.group(1)))
        elif m := re.search(r"batch: (\d+), loss norm", line):
            cur_train = max(cur_train, int(m.group(1)))
        elif "LOSS train" in line and took_at is not None:
            end = stamp(line)
            val_seconds.append(round((end - took_at).total_seconds(), 3) if end else None)
            val_steps.append(cur_val)
            cur_val = 0
    params = None
    for line in open(path, errors="replace"):
        if m := re.search(r"Total params: ([\d,]+)", line):
            params = int(m.group(1).replace(",", ""))
    return {"epoch_train_seconds": epochs, "train_steps_per_epoch_per_gpu": train_steps,
            "val_seconds": val_seconds, "val_steps_per_gpu": val_steps, "parameters": params}


def gpu_mem(path):
    peak = {}
    for line in open(path):
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and parts[0].isdigit():
            peak[parts[0]] = max(peak.get(parts[0], 0), int(float(parts[1])))
    return {"peak_mib_per_gpu": peak}


def compare(a, b):
    import io
    import zipfile
    import torch
    sd = [torch.load(io.BytesIO(zipfile.ZipFile(p).read("model.pt")), map_location="cpu") for p in (a, b)]
    diffs = [(sd[0][k].double() - sd[1][k].double()).abs().max().item() for k in sd[0]]
    return {"tensors": len(diffs), "identical_tensors": sum(d == 0 for d in diffs), "max_abs_diff": max(diffs)}


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "ids":
        print("\n".join(json.load(open(args[0]))[args[1]]))
        return 0
    if cmd == "bytes":
        rows = [l.split("\t") for l in open(args[0]).read().splitlines()[1:] if l.strip()]
        out = {"files": len(rows), "bytes": sum(int(r[2]) for r in rows)}
    elif cmd == "train-log":
        out = train_log(args[0])
    elif cmd == "gpu-mem":
        out = gpu_mem(args[0])
    elif cmd == "compare":
        out = compare(args[0], args[1])
    else:
        sys.exit(f"unknown command {cmd}")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
