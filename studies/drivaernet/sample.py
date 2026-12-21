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

from globus_auto import AutoTransfers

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
    if sha(path) != "08968ac4a14714104b7a71631b0f66b37f1bf9146773d9d6cdb30a6d2f25f66e":
        raise ValueError("Study selection checksum mismatch")
    roles = json.loads(path.read_text())
    if len({key(car) for car in roles}) != 1930:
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
    rng = np.random.default_rng(seed)
    cloud = xyz[rng.choice(len(xyz), min(len(xyz), 100000), replace=False)]
    sample = cloud[rng.choice(len(cloud), N, replace=False)]
    span = np.ptp(xyz, axis=0)
    if (span <= 0).any():
        raise ValueError(f"Degenerate mesh for {car}")
    return cloud, sample, span


class Guestbook:
    """Collect only answers Harvard cannot supply from the authenticated profile."""
    def __init__(self, profile=None):
        self.profile = profile or {}
        self.body = None

    def response(self):
        if self.body is not None:
            return self.body
        # Dataverse defaults omitted identity fields from the signed-in account.
        fields = [
            ("name", "displayName", "Full name"),
            ("email", "email", "Email (hidden)"),
            ("institution", "affiliation", "Institution or affiliation"),
            ("position", "position", "Position"),
        ]
        data = {}
        for field, attribute, label in fields:
            if (self.profile.get(attribute) or "").strip():
                continue
            prompt = getpass.getpass if field == "email" else input
            data[field] = prompt(label + ": ").strip()
        purpose = input("DrivAerNet++ project purpose (required by Harvard): ").strip()
        if not purpose or not all(data.values()):
            raise ValueError("Required guestbook field left blank")
        data["answers"] = [{"id": 559, "value": purpose}]
        self.body = json.dumps({"guestbookResponse": data})
        return self.body


class RangeZip:
    """Seekable read-only remote archive. Never accept a 200 in place of a range."""
    def __init__(self, size, grant):
        self.size, self.grant = size, grant
        self.url = None
        self.pos = self.received = self.start = 0
        self.buffer = b""

    def tell(self):
        return self.pos

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        pos = [0, self.pos, self.size][whence] + offset
        if pos < 0:
            raise OSError("Negative ZIP offset")
        self.pos = pos
        return pos

    def fetch(self, start, end):
        import re
        for _ in range(2):
            if self.url is None:
                self.url = self.grant()
            with tempfile.TemporaryDirectory() as tmp:
                header = Path(tmp) / "headers"
                n = end - start
                cmd = ["curl", "-q", "-fsSL", "--proto", "=https", "--max-time", "300",
                       "-D", str(header), "--max-filesize", str(n), "-r", f"{start}-{end-1}",
                       "--config", "-"]
                response = subprocess.run(cmd, input=("url = " + json.dumps(self.url) + "\n").encode(),
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                headers = header.read_bytes().decode("latin1") if header.exists() else ""
                matches = re.findall(r"(?im)^content-range:\s*bytes (\d+)-(\d+)/(\d+)", headers)
                if (not response.returncode and len(response.stdout) == n and matches
                        and tuple(map(int, matches[-1])) == (start, end-1, self.size)
                        and re.findall(r"(?m)^HTTP/\S+ (\d+)", headers)[-1:] == ["206"]):
                    self.received += n
                    return response.stdout
                if not re.search(r"HTTP/\S+ (401|403|404)", headers):
                    break
                self.url = None
        status = re.findall(r"(?m)^HTTP/\S+ (\d+)", headers)
        code = status[-1] if status else "unknown"
        raise OSError(f"ZIP range request failed (HTTP {code}). No verified range returned.")

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos+n)
        chunks = []
        while self.pos < end:
            if not self.start <= self.pos < self.start + len(self.buffer):
                self.start = self.pos
                self.buffer = self.fetch(self.pos, min(self.size, self.pos + 8*1024**2))
            offset = self.pos - self.start
            part = self.buffer[offset:offset+end-self.pos]
            chunks.append(part)
            self.pos += len(part)
        return b"".join(chunks)


def harvard(url, body=None):
    """Send credentials only to Harvard, without redirects, argv or log exposure."""
    if not url.startswith("https://dataverse.harvard.edu/api/"):
        raise ValueError("Unexpected API host")
    token = (os.getenv("DATAVERSE_TOKEN") or os.getenv("DATAVERSE_API_TOKEN") or "").strip()
    config = ""
    if token:
        if any(c.isspace() for c in token):
            raise ValueError("Invalid Dataverse token format")
        config += "header = " + json.dumps("X-Dataverse-key: " + token) + "\n"
    if body is not None:
        config += 'header = "Content-Type: application/json"\n'
        config += "data = " + json.dumps(body) + "\n"
    result = subprocess.run(["curl", "-q", "-fsS", "--max-time", "60", "--max-filesize",
                             "1048576", "--config", "-", url],
                            input=config, text=True, stdout=subprocess.PIPE, check=True)
    response = json.loads(result.stdout)
    if url.endswith("/monitorGlobusDownload") and response.get("status") == "OK":
        return response.get("data", response.get("message"))
    return response["data"]


def signed_link(info, credentials, globus=False):
    url = HOST + str(info["id"])
    if globus:
        url += "?format=GlobusTransfer"
    link = harvard(url, credentials.response())["signedUrl"]
    if not link.startswith("https://dataverse.harvard.edu/"):
        raise ValueError("Unexpected signed URL host")
    return link


def globus_page(info, credentials):
    """Exchange a Dataverse guestbook response for the official transfer page."""
    link = signed_link(info, credentials, globus=True)
    # No -L and no API token here. The landing page is a web app, not a ZIP.
    result = subprocess.run(
        ["curl", "-q", "-sS", "--proto", "=https", "--max-time", "30",
         "--max-filesize", "65536", "-o", os.devnull, "-w", "%{http_code}\\n%{redirect_url}",
         "--config", "-"], input="url = " + json.dumps(link) + "\n",
        capture_output=True, text=True, check=True)
    status, _, page = result.stdout.partition("\n")
    if status != "303" or not page.startswith("https://dataverse.harvard.edu/globus/download?"):
        raise ValueError(f"Expected Harvard Globus redirect, got HTTP {status}")
    return page


def check_globus(info, credentials):
    """Verify the registered source, without requesting transfer permissions or a task."""
    import base64
    from urllib.parse import parse_qs, urlsplit

    dataset = harvard("https://dataverse.harvard.edu/api/datasets/10593617")
    files = {item["dataFile"]["id"]: item["dataFile"]
             for item in dataset["latestVersion"]["files"]}
    for item in SOURCES["archives"]:
        live = files[item["id"]]
        if (live["filename"] != item["name"] or live["filesize"] != item["size"]
                or live["storageIdentifier"].split("://")[0] != item["storage"]):
            raise ValueError(f"Harvard metadata changed for {item['name']}")
    print(f"Verified {len(SOURCES['archives'])} Harvard archive records.")
    page = globus_page(info, credentials)
    print("Harvard returned HTTP 303 to its Globus transfer page.")
    encoded = parse_qs(urlsplit(page).query)["callback"][0].replace(" ", "+")
    callback = base64.urlsafe_b64decode(encoded + "==").decode()
    expected = "https://dataverse.harvard.edu/api/v1/datasets/10593617/globusDownloadParameters?"
    if not callback.startswith(expected):
        raise ValueError("Unexpected Globus callback")
    # Harvard sometimes returns a transient missing-list response. Retry the
    # same read-only callback, never a new guestbook submission.
    for attempt in range(20):
        result = subprocess.run(
            ["curl", "-q", "-sS", "--proto", "=https", "--max-time", "15",
             "--max-filesize", "1048576", "--config", "-"],
            input="url = " + json.dumps(callback) + "\n", capture_output=True,
            text=True, check=True)
        response = json.loads(result.stdout)
        if response.get("message") == "List of files to transfer not found.":
            time.sleep(1)
            continue
        params = response["data"]["queryParameters"]
        source = params["files"][str(info["id"])]
        if (str(params["datasetId"]) != "10593617" or not params.get("endpoint")
                or not source.startswith(params["endpoint"] + "/")
                or not source.endswith("/" + files[info["id"]]["storageIdentifier"].split("://")[1])):
            raise ValueError("Globus source does not match the selected file")
        print("Verified Globus source for", info["name"])
        return source
    raise ValueError("Harvard returned the Globus page but could not resolve the transfer list.")


def require_globus_file(info, cache, credentials, open_globus):
    path = cache / info["name"]
    if path.is_file():
        return
    print(f"Globus transfer required: {path} ({info['size']:,} bytes)", flush=True)
    if not open_globus:
        raise SystemExit("Supply the ZIP from https://doi.org/10.7910/DVN/OYU2FG "
                         "or rerun with --open-globus to open Harvard's transfer page.")
    if shutil.disk_usage(cache).free < info["size"] + 3_000_000_000:
        raise SystemExit(f"Insufficient space in {cache}. Free space before starting Globus.")
    import webbrowser
    if not webbrowser.open(globus_page(info, credentials)):
        raise SystemExit("Could not open a browser. Use https://doi.org/10.7910/DVN/OYU2FG")
    print("Select this computer's Globus collection and the cache folder shown above.")
    print("Wait for Globus to report success. Rename the ZIP to the name shown if necessary.")
    if input("Press Enter when complete, or type Q to pause: ").strip() or not path.is_file():
        raise SystemExit("Paused. Rerun the same command when the ZIP is ready.")


def probe(info, credentials, strict=False):
    def grant():
        return signed_link(info, credentials)

    remote = RangeZip(info["size"], grant)
    try:
        remote.seek(-65536, 2)
        remote.read(65536)
        with zipfile.ZipFile(remote) as z:
            if z.infolist():
                return remote
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, zipfile.BadZipFile):
        if strict:
            raise
        print("Range/index check failed. Using whole ZIP fallback.", flush=True)
    return None


def download(info, cache, credentials, open_globus=False, auto=None):
    name = info["name"]
    dest = cache / (name + ".part")
    manual = cache / name
    if info.get("storage") == "globusNT":
        if auto is not None and not manual.exists():
            incoming = auto.fetch(info)
            return incoming, dict(info, url=HOST + str(info["id"]) + "?format=GlobusTransfer",
                                  mode="globus-auto", sha256=sha(incoming))
        require_globus_file(info, cache, credentials, open_globus)
        if manual.stat().st_size != info["size"]:
            raise ValueError(f"Wait for Globus to finish or check the size of {manual}")
        url = HOST + str(info["id"]) + "?format=GlobusTransfer"
        return manual, dict(info, url=url, mode="globus-local", sha256=sha(manual))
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
        print(f"{name}: resuming at {size:,} of {info['size']:,} bytes", flush=True)
        try:
            link = signed_link(info, credentials)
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


def extract(path, wanted, cache, previous, archive):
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
            stamp = cache / (car + ".json")
            if stamp.exists():
                row = json.loads(stamp.read_text())
                if row["archive"] != archive or row["member"] != member.filename or row["crc32"] != member.CRC:
                    raise ValueError(f"Source mismatch for {car}")
                verify(cache, car, row)
                rows[car] = row
                continue
            raw = z.read(member)
            cloud, xyz, span = points(io.BytesIO(raw), car)
            target = cache / (car + ".npy")
            full = cache / (car + ".cloud.npy")
            np.save(full, cloud, allow_pickle=False)
            np.save(target, xyz, allow_pickle=False)
            rows[car] = dict(id=car, archive=archive, member=member.filename,
                             crc32=member.CRC, stl_bytes=len(raw), stl_sha256=hashlib.sha256(raw).hexdigest(),
                             cloud_size=len(cloud), cloud_sha256=sha(full), sha256=sha(target),
                             span_xyz=span.tolist(), length=float(span[0]), width=float(span[1]),
                             height=float(span[2]))
            write_json(stamp, rows[car])
            del raw
            if len(rows) % 25 == 0:
                print(f"  {len(rows)} cars sampled", flush=True)
    if not rows:
        raise ValueError(f"No matching STL files in {path}. Archive retained.")
    return rows


def verify(cache, car, row):
    for ending, field in [(".npy", "sha256"), (".cloud.npy", "cloud_sha256")]:
        if sha(cache / (car + ending)) != row[field]:
            raise ValueError(f"Damaged checkpoint for {car}")


def process(cache, roles, keep, credentials=None, open_globus=False, auto=None):
    state = cache / "progress.json"
    wanted = {key(car): car for car in roles}
    progress = json.loads(state.read_text()) if state.exists() else {}
    rows = {}
    credentials = credentials or Guestbook()
    archives = sorted(SOURCES["archives"], key=lambda a: (not a["name"].startswith("F_D"), a["name"]))
    for info in archives:
        name = info["name"]
        if name in progress:
            saved = progress[name]["cars"]
            for car, item in saved.items():
                verify(cache, car, item)
            rows.update(saved)
    pending = [i for i in archives if i["name"] not in progress]
    queue = iter(auto.schedule(pending) if auto else pending)
    for info in queue:
        name = info["name"]
        remote = None
        if info.get("storage") != "globusNT" and not any(
                (cache / (name + suffix)).exists() for suffix in ("", ".part")):
            remote = probe(info, credentials)
        if remote is not None:
            print("Reading selected members by range", name, flush=True)
            saved = extract(remote, wanted, cache, rows, name)
            progress[name] = dict(source=dict(info, url=HOST + str(info["id"]),
                                              mode="ranges", bytes_read=remote.received), cars=saved)
            write_json(state, progress)
            rows.update(saved)
            continue
        path, source = download(info, cache, credentials, open_globus, auto)
        paths = [path]
        sources = [source]
        if name == "F_D_WM_WW_1.zip" and not zipfile.is_zipfile(path):
            # Some releases may split one ZIP at arbitrary byte boundaries.
            for expected in archives[1:8]:
                part = next(queue, None)
                if part != expected:
                    raise ValueError("Missing or out-of-order fastback ZIP part")
                p, meta = download(part, cache, credentials, open_globus, auto)
                paths.append(p)
                sources.append(meta)
            path = Parts(paths)
        print("Sampling", name, flush=True)
        saved = extract(path, wanted, cache, rows, name)
        for car in saved:
            saved[car]["archive"] = name
        progress[name] = dict(source=source, cars=saved)
        for meta in sources[1:]:
            progress[meta["name"]] = dict(source=meta, cars={})
        write_json(state, progress)
        rows.update(saved)
        print("Checkpoint saved:", name, flush=True)
        for p, meta in zip(paths, sources):
            if meta.get("mode") == "globus-auto" and not keep:
                # Only remove files created for this job, after validating the checkpoint.
                if auto is None or p.parent != auto.folder or p.is_symlink():
                    raise ValueError("Unexpected automatic transfer path")
                if p.stat().st_size != meta["size"] or sha(p) != meta["sha256"]:
                    raise ValueError(f"Archive changed during sampling: {p}")
                p.unlink()
            elif not keep and p.suffix == ".part":
                p.unlink()
            else:
                print("Retained archive:", p, flush=True)
    missing = roles.keys() - rows.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} geometries, including {sorted(missing)[:5]}")
    return rows, [progress[i["name"]]["source"] for i in archives]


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
    parser.add_argument("--cache", type=Path, default=Path.home() / "DrivAerNet-v2-cache")
    parser.add_argument("--push", action="store_true", help="Publish samples on public data branch")
    parser.add_argument("--keep", action="store_true", help="Retain downloaded ZIPs")
    parser.add_argument("--plan", action="store_true", help="Show selection only")
    parser.add_argument("--check-access", action="store_true",
                        help="Verify account, file metadata and transfer route without transferring a ZIP")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--auto-globus", action="store_true",
                       help="Use the signed-in Globus CLI and this computer's local collection")
    modes.add_argument("--open-globus", action="store_true",
                        help="Open Harvard's Globus transfer page for each missing ZIP")
    parser.add_argument("--parallel", type=int, choices=(1, 2, 3), default=1,
                        help="Maximum managed Globus tasks, subject to a 15 GB free-space buffer")
    parser.add_argument("--collection-id", help="This computer's Globus Connect Personal collection UUID")
    parser.add_argument("--manual-profile", action="store_true",
                        help="Override Harvard account details for this guestbook response")
    args = parser.parse_args()
    if args.parallel != 1 and not args.auto_globus:
        parser.error("--parallel requires --auto-globus")
    if args.collection_id is not None and not args.auto_globus:
        parser.error("--collection-id requires --auto-globus")
    roles = select()
    print(len(roles), "cars across", len(SOURCES["archives"]), "archives")
    base = args.cache.expanduser().resolve()
    while not base.exists():
        base = base.parent
    total = sum(i["size"] for i in SOURCES["archives"])
    print(f"Full archives: {total:,} bytes ({total / 1e9:.2f} GB). Globus transfers whole archives.")
    print(f"Free disk: {shutil.disk_usage(base).free / 1e9:.2f} GB. Allow 100 GB for the split fastback archive and workspace.")
    if args.auto_globus:
        print(f"Up to {args.parallel} Globus task(s). Reserve 15 GB for samples and free space.")
    if args.push and not args.check_access:
        print("Publish 5,000-point samples on the public data branch. Keep larger clouds local.")
    if args.plan:
        return
    profile = None
    if (args.check_access or args.open_globus or args.auto_globus) and (
            os.getenv("DATAVERSE_TOKEN") or os.getenv("DATAVERSE_API_TOKEN")):
        profile = harvard("https://dataverse.harvard.edu/api/users/:me")
        print("Harvard API login verified.", flush=True)
    elif args.check_access or args.auto_globus:
        raise SystemExit("Set DATAVERSE_TOKEN or DATAVERSE_API_TOKEN before starting.")
    if profile and not args.manual_profile:
        print("Harvard will use your account name, email, affiliation and position where available.")
        print("To enter different details, cancel and rerun with --manual-profile.")
    if args.auto_globus:
        print("Destination: this computer's Globus Connect Personal collection at",
              args.cache.expanduser().resolve())
        if args.check_access:
            print("Preflight only. No archive transfer or upload.")
        elif args.keep:
            print("Keep all transferred ZIPs. Allow space for the full archive set.")
        else:
            print("Remove verified automatic copies after sampling and checkpointing.")
    if input("Type OK to proceed: ").strip() != "OK":
        return
    credentials = Guestbook(None if args.manual_profile else profile)
    cache = args.cache.expanduser().resolve()
    auto = None
    if args.auto_globus:
        cache.mkdir(parents=True, exist_ok=True)
        auto = AutoTransfers(cache, harvard, lambda item: check_globus(item, credentials),
                             write_json, collection_id=args.collection_id, parallel=args.parallel)
    if args.check_access:
        info = next(i for i in SOURCES["archives"] if i["name"] == "F_D_WM_WW_1.zip")
        try:
            if info.get("storage") == "globusNT":
                if auto is not None:
                    auto.check(info)
                else:
                    check_globus(info, credentials)
                    print("No transfer started. Destination and ZIP contents remain untested.")
                return
            remote = probe(info, credentials, strict=True)
            if remote is None:
                raise SystemExit("Empty ZIP index.")
            with zipfile.ZipFile(remote) as z:
                print(info["name"], len(z.infolist()), "entries, bytes read:", remote.received)
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
            raise SystemExit(f"Access test stopped before full download: {exc}") from None
        return
    cache.mkdir(parents=True, exist_ok=True)
    import fcntl
    with (cache / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows, sources = process(cache, roles, args.keep, credentials, args.open_globus, auto)
        stage, files = package(cache, roles, rows, sources)
        print("Verified samples in", stage / DATA)
        if args.push:
            push(stage, files)


if __name__ == "__main__":
    main()
