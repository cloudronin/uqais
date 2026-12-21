"""Prepare DrivAerNet++ geometry only. No prediction or error computation."""
import argparse
import getpass
import bisect
import itertools
import io
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text())
SALT = "uqais-nwc27-drivaernet-v1:"
SEED = "uqais-stl-5000-v1:"
DATA = "studies/drivaernet/samples"
BRANCH = "data/drivaernet-samples"
HOST = "https://dataverse.harvard.edu/api/access/datafile/"
N = 5000


def sha(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4194304), b""):
            h.update(block)
    return h.hexdigest()


def key(car):
    # Preserve the official ID for hashing, but tolerate zero padding in STL names.
    prefix, number = car.removeprefix("DrivAer_").rsplit("_", 1)
    return prefix, int(number)


def select():
    path = HERE / "selection.json"
    if sha(path) != "eb92ad6cbc3ec31666ac59d453e76e57c411689e11ab9f2f9c485fbf5d98a3c1":
        raise ValueError("Study selection checksum mismatch")
    roles = json.loads(path.read_text())
    if len({key(car) for car in roles}) != 4851:
        raise ValueError("Unexpected or duplicate IDs")
    return roles


class Parts:
    """Seek across byte-split ZIPs without building another 83 GB file."""
    def __init__(self, paths):
        self.paths = paths
        self.ends = list(itertools.accumulate(p.stat().st_size for p in paths))
        self.pos = 0

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        position = [0, self.pos, self.ends[-1]][whence] + offset
        if position < 0:
            raise OSError("Invalid ZIP offset")
        self.pos = position
        return position

    def read(self, n=-1):
        stop = min(self.ends[-1], self.pos+n) if n >= 0 else self.ends[-1]
        chunks = []
        while self.pos < stop:
            i = bisect.bisect_right(self.ends, self.pos)
            with self.paths[i].open("rb") as f:
                f.seek(self.pos - (self.ends[i-1] if i else 0))
                chunk = f.read(min(stop, self.ends[i])-self.pos)
            if not chunk:
                raise EOFError("Truncated part")
            chunks.append(chunk)
            self.pos += len(chunk)
        return b"".join(chunks)


def points(stream, car):
    import trimesh
    mesh = trimesh.load(io.BytesIO(stream.read()), file_type="stl", process=True, force="mesh")
    xyz = np.asarray(mesh.vertices, dtype="<f4")
    if len(xyz) < N or not np.isfinite(xyz).all():
        raise ValueError(f"Invalid vertices for {car}")
    seed = int.from_bytes(hashlib.sha256((SEED + car).encode()).digest()[:8], "big")
    indices = np.random.default_rng(seed).choice(len(xyz), N, replace=False)
    sample = xyz[indices]
    if (np.ptp(sample, axis=0) <= 0).any():
        raise ValueError(f"Degenerate sample for {car}")
    return sample


def guest():
    # Never put contact details, guestbook responses or signed URLs in Git.
    name = input("Harvard guestbook full name: ").strip()
    email = getpass.getpass("Guestbook email (hidden): ").strip()
    if not name or not email:
        raise ValueError("Both name and email are required")
    return json.dumps({"guestbookResponse": {
        "name": name, "email": email,
        "institution": "George Washington University (D.Eng. alumnus)",
        "position": "Independent Researcher, AI Credibility and Assurance",
        "answers": [{"id": 559, "value": "Non-commercial research on surrogate model "
                     "reliability and uncertainty quantification for automotive CFD, "
                     "for the NAFEMS World Congress 2027 preprint."}]}})


def download(info, cache, credentials):
    name = info["name"]
    dest = cache / (name + ".part")
    manual = cache / name
    url = HOST + str(info["id"])
    curl = ["curl", "-q", "-f", "-S", "--proto", "=https", "--connect-timeout", "30"]
    for attempt in range(4):
        path = manual if manual.exists() else dest
        size = path.stat().st_size if path.exists() else 0
        if size == info["size"]:
            checksum = info["checksum"]
            if checksum["value"] != "not available in dataverse":
                if sha(path, checksum["type"].lower().replace("-", "")) != checksum["value"]:
                    raise ValueError(f"Archive checksum failed: {path}")
            return path, dict(info, url=url, sha256=sha(path))
        if size > info["size"] or path == manual:
            raise ValueError(f"Unexpected size for {path}: {size}")
        if shutil.disk_usage(cache).free < info["size"] - size + 3_000_000_000:
            raise OSError(f"Insufficient space for {name} in {cache}")
        if attempt == 3:
            raise RuntimeError(f"Download incomplete. Get {name} from https://doi.org/"
                               f"10.7910/DVN/OYU2FG and place it at {manual}, then rerun.")
        if not credentials:
            credentials.append(guest())
        print(f"{name}: resuming at {size:,} of {info['size']:,} bytes", flush=True)
        try:
            response = subprocess.run(curl + ["-s", "--max-time", "60", "-H",
                                      "Content-Type: application/json", "-d", "@-", url],
                                      input=credentials[0], text=True, stdout=subprocess.PIPE,
                                      check=True)
            link = json.loads(response.stdout)["data"]["signedUrl"]
            if not link.startswith("https://dataverse.harvard.edu/"):
                raise ValueError("Unexpected signed URL host")
            # Feed the short-lived URL through stdin so it stays out of process listings.
            result = subprocess.run(curl + ["-L", "--speed-limit", "1024", "--speed-time", "120",
                                    "--progress-bar", "-C", "-", "-o", str(dest),
                                    "--config", "-"], input="url = " + json.dumps(link) + "\n",
                                    text=True)
            if result.returncode == 0:
                continue
        except (subprocess.CalledProcessError, KeyError, json.JSONDecodeError):
            print("Could not obtain a Harvard download grant.", file=sys.stderr)
        time.sleep(2 ** attempt)


def write_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def extract(path, wanted, cache, previous):
    rows = {}
    with zipfile.ZipFile(path) as z:
        for member in z.infolist():
            entry = Path(member.filename)
            if entry.suffix.lower() != ".stl" or entry.name.startswith("._"):
                continue
            try:
                car = wanted.get(key(entry.stem))
            except ValueError:
                continue
            if not car:
                continue
            if car in previous or car in rows:
                raise ValueError(f"Multiple geometries for {car}")
            # Reading through EOF checks the ZIP member CRC. Never extract file paths.
            with z.open(member) as src:
                xyz = points(src, car)
                while src.read(1048576):
                    pass
            target = cache / (car + ".npy")
            np.save(target, xyz, allow_pickle=False)
            rows[car] = dict(member=member.filename, crc32=member.CRC,
                             sha256=sha(target), span_xyz=np.ptp(xyz, axis=0).tolist())
            if len(rows) % 25 == 0:
                print(f"  {len(rows)} cars sampled", flush=True)
    if not rows:
        raise ValueError(f"No matching STL files in {path}. Archive retained.")
    return rows


def process(cache, roles, keep):
    state = cache / "progress.json"
    wanted = {key(car): car for car in roles}
    progress = json.loads(state.read_text()) if state.exists() else {}
    rows = {}
    credentials = []
    archives = sorted(SOURCES["archives"], key=lambda a: (not a["name"].startswith("F_D"), a["name"]))
    for info in archives:
        name = info["name"]
        if name in progress:
            saved = progress[name]["cars"]
            for car, item in saved.items():
                if sha(cache / (car + ".npy")) != item["sha256"]:
                    raise ValueError(f"Damaged checkpoint for {car}")
            rows.update(saved)
            continue
        path, source = download(info, cache, credentials)
        paths = [path]
        sources = [source]
        if name == "F_D_WM_WW_1.zip" and not zipfile.is_zipfile(path):
            # Some releases may split one ZIP at arbitrary byte boundaries.
            for part in archives[1:8]:
                p, meta = download(part, cache, credentials)
                paths.append(p)
                sources.append(meta)
            path = Parts(paths)
        print("Sampling", name, flush=True)
        saved = extract(path, wanted, cache, rows)
        for car in saved:
            saved[car]["archive"] = name
        progress[name] = dict(source=source, cars=saved)
        for meta in sources[1:]:
            progress[meta["name"]] = dict(source=meta, cars={})
        write_json(state, progress)
        rows.update(saved)
        for p in paths:
            if not keep and p.suffix == ".part":
                p.unlink()
    missing = roles.keys() - rows.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} geometries, including {sorted(missing)[:5]}")
    return rows, [entry["source"] for entry in progress.values()]


def package(cache, roles, rows, sources):
    stage = cache / "upload"
    folder = stage / DATA
    folder.mkdir(parents=True, exist_ok=True)
    ids = sorted(roles)
    shards = []
    for start in range(0, len(ids), 250):
        cars = ids[start:start+250]
        path = folder / f"points-{start:04}.npy"
        batch = np.stack([np.load(cache / (car + ".npy"), allow_pickle=False) for car in cars])
        if batch.shape != (len(cars), N, 3) or batch.dtype != np.float32 or not np.isfinite(batch).all():
            raise ValueError(f"Invalid array at {start}")
        np.save(path, batch, allow_pickle=False)
        shards.append(dict(file=path.name, ids=cars, sha256=sha(path)))
    write_json(folder / "manifest.json", dict(archives=sources, cars=rows, roles=roles,
               shards=shards, salt=SALT, seed=SEED, numpy=np.__version__,
               trimesh=__import__("trimesh").__version__))
    shutil.copyfile(HERE / "NOTICE.md", folder / "NOTICE.md")
    return stage, [x["file"] for x in shards] + ["manifest.json", "NOTICE.md"]


def push(stage, files):
    # Use a separate temporary Git index. Do not stage local edits or switch branches.
    def git(*args):
        return subprocess.check_output(["git", "-C", str(HERE), *args], env=env,
                                       text=True).strip()

    env = os.environ.copy()
    base = git("rev-parse", "HEAD")
    remote = git("remote", "get-url", "--push", "origin")
    if remote.removesuffix(".git") not in ("git@github.com:cloudronin/uqais",
                                         "https://github.com/cloudronin/uqais"):
        raise ValueError("Expected origin cloudronin/uqais")
    with tempfile.TemporaryDirectory() as tmp:
        env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
        git("read-tree", base)
        for name in files:
            file = stage / DATA / name
            blob = git("hash-object", "-w", "--no-filters", str(file))
            git("update-index", "--add", "--cacheinfo", "100644", blob, DATA + "/" + name)
        tree = git("write-tree")
        commit = git("commit-tree", tree, "-p", base, "-m",
                     "Add non-commercial DrivAerNet++ sampled vertices and provenance")
        git("push", "--force-with-lease=refs/heads/" + BRANCH + ":", "origin",
            commit + ":refs/heads/" + BRANCH)
        print("Published", BRANCH, commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / "DrivAerNet-cache")
    parser.add_argument("--push", action="store_true", help="Publish samples on public data branch")
    parser.add_argument("--keep", action="store_true", help="Retain downloaded ZIPs")
    parser.add_argument("--plan", action="store_true", help="Show selection only")
    args = parser.parse_args()
    roles = select()
    print(len(roles), "cars across", len(SOURCES["archives"]), "archives")
    if args.plan:
        return
    cache = args.cache.expanduser().resolve()
    cache.mkdir(parents=True, exist_ok=True)
    import fcntl
    with (cache / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows, sources = process(cache, roles, args.keep)
        stage, files = package(cache, roles, rows, sources)
        print("Verified samples in", stage / DATA)
        if args.push:
            push(stage, files)


if __name__ == "__main__":
    main()
