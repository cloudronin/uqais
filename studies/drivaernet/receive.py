"""Copy only the verified 5k sample package from a remote sampler to this Mac."""
import argparse
import fcntl
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import time

import numpy as np

import globus_auto as ga
import sample as s

REMOTE = "/home/sampler/DrivAerNet-v2-cache/upload/" + s.DATA + "/"


def shard_names(roles):
    return [f"points-{start:04}.npy" for start in range(0, len(roles), 250)]


def verify_package(folder, roles):
    names = shard_names(roles)
    files = names + ["manifest.json", "NOTICE.md"]
    for name in files:
        path = folder / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 20_000_000:
            raise ValueError(f"Missing or unexpected file: {path}")
    if s.sha(folder / "NOTICE.md") != s.sha(s.HERE / "NOTICE.md"):
        raise ValueError("Attribution differs from the sampler")
    manifest = json.loads((folder / "manifest.json").read_text())
    if (manifest["roles"] != roles or set(manifest["cars"]) != set(roles)
            or manifest["salt"] != s.SALT or manifest["seed"] != s.SEED):
        raise ValueError("Returned study population or seed differs")
    expected = sorted((i["id"], i["name"], i["size"]) for i in s.SOURCES["archives"])
    actual = sorted((i["id"], i["name"], i["size"]) for i in manifest["archives"])
    if actual != expected or len(manifest["shards"]) != len(names):
        raise ValueError("Unexpected archive list or shard count")
    for index, name in enumerate(names):
        shard = manifest["shards"][index]
        ids = sorted(roles)[index * 250:(index+1) * 250]
        path = folder / name
        if shard["file"] != name or shard["ids"] != ids or shard["sha256"] != s.sha(path):
            raise ValueError(f"Damaged or unexpected shard: {name}")
        batch = np.load(path, mmap_mode="r", allow_pickle=False)
        if (batch.shape != (len(ids), s.N, 3) or batch.dtype != np.float32
                or not np.isfinite(batch).all()):
            raise ValueError(f"Invalid samples: {name}")
        for car, points in zip(ids, batch):
            raw = io.BytesIO()
            np.save(raw, points, allow_pickle=False)
            row = manifest["cars"][car]
            if car != row["id"] or hashlib.sha256(raw.getvalue()).hexdigest() != row["sha256"]:
                raise ValueError(f"Checksum mismatch for {car}")
    return files


def find_source(source_id):
    records = ga.cli("endpoint", "search", "--filter-scope", "my-gcp-endpoints")["DATA"]
    matches = [ga.uuid(i["id"]) for i in records if (
        ga.uuid(i["id"]) == ga.uuid(source_id) if source_id else i.get("display_name") == "uqais-nyc")]
    if len(matches) != 1:
        raise SystemExit("Specify the Linux collection UUID with --source-id UUID.")
    return matches[0]


def receive(source, local, stage, roles):
    folder = stage / s.DATA
    folder.mkdir(parents=True, exist_ok=True)
    state = stage / "return-task.json"
    job = json.loads(state.read_text()) if state.exists() else {}
    if job and (job["source"] != source or job["local"] != local or job["folder"] != str(folder)):
        raise ValueError("Existing return task is for a different collection or path")
    if not job:
        print("Waiting for the sampler to finish. Checking every five minutes.", flush=True)
        while True:
            result = ga.retry(lambda: ga.cli("stat", source + ":" + REMOTE + "NOTICE.md"))
            if result.get("size") == (s.HERE / "NOTICE.md").stat().st_size:
                break
            if result.get("code") != "NotFound":
                raise SystemExit("Could not confirm the remote package. Check the source collection.")
            time.sleep(300)
        if shutil.disk_usage(stage).free < 1_000_000_000:
            raise SystemExit("Free at least 1 GB for the sample package and Git.")
        job = dict(source=source, local=local, folder=str(folder),
                   submission=ga.cli("task", "generate-submission-id", raw=True))
        s.write_json(state, job)
    if not job.get("task"):
        with tempfile.NamedTemporaryFile(mode="w") as batch:
            for name in shard_names(roles) + ["manifest.json", "NOTICE.md"]:
                batch.write(f"{name} {name}\n")
            batch.flush()
            result = ga.retry(lambda: ga.cli(
                "transfer", source + ":" + REMOTE, local + ":" + str(folder) + "/",
                "--batch", batch.name, "--verify-checksum", "--sync-level", "checksum",
                "--submission-id", job["submission"], "--label", "UQAIS return samples"))
        job["task"] = ga.uuid(result["task_id"])
        s.write_json(state, job)
    print("Return task", job["task"], flush=True)
    while True:
        status = ga.retry(lambda: ga.cli("task", "show", job["task"]))["status"]
        if status == "SUCCEEDED":
            return
        if status == "FAILED":
            state.rename(stage / (job["task"] + ".failed.json"))
            raise SystemExit("Return task failed. Check Globus Activity and rerun to resume.")
        if status != "ACTIVE":
            raise SystemExit(f"Return task is {status}. Resolve it and rerun.")
        time.sleep(30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-id", help="Linux personal collection UUID, default searches for uqais-nyc")
    parser.add_argument("--cache", type=Path, default=Path.home() / "DrivAerNet-v2-cache")
    parser.add_argument("--push", action="store_true", help="Publish verified 5k samples on the public data branch")
    parser.add_argument("--verify-only", action="store_true", help="Use completed local copies offline")
    args = parser.parse_args()
    roles = s.select()
    cache = args.cache.expanduser().resolve()
    stage = cache / "cloud-return"
    stage.mkdir(parents=True, exist_ok=True)
    with (stage / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not args.verify_only:
            source = find_source(args.source_id)
            local = ga.AutoTransfers(cache, None, None, s.write_json).local
            if source == local:
                raise SystemExit("Run the receiver on the Mac, using the Linux source.")
            receive(source, local, stage, roles)
        files = verify_package(stage / s.DATA, roles)
        print(f"Verified {len(roles)} sample arrays in {stage / s.DATA}", flush=True)
        if args.push:
            s.push(stage, files)


if __name__ == "__main__":
    main()
