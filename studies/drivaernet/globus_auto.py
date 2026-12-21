"""Disk-aware managed Harvard transfers via the user's Globus CLI login."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import UUID, uuid4

API = "https://dataverse.harvard.edu/api/datasets/10593617/"


# Decimal GB, matching the archive manifest and the free-space display.
# Includes room for the local clouds, samples, packaging, and OS activity.
RESERVE = 15_000_000_000


def cli(*args, raw=False):
    # Use the CLI from the sampler's virtualenv even if it isn't activated.
    executable = Path(sys.executable).with_name("globus")
    binary = str(executable) if executable.is_file() else shutil.which("globus")
    if not binary:
        raise SystemExit("Install globus-cli in the virtualenv and run globus login.")
    env = os.environ.copy()
    for name in ("DATAVERSE_TOKEN", "DATAVERSE_API_TOKEN", "HUGGINGFACE_TOKEN"):
        env.pop(name, None)
    cmd = [binary, *args]
    if not raw:
        cmd.extend(["--format", "json"])
    # Leave stderr visible for CLI sign-in or consent instructions.
    result = subprocess.run(cmd, env=env, check=True, text=True, stdout=subprocess.PIPE,
                            timeout=180)
    return result.stdout.strip() if raw else json.loads(result.stdout)


def uuid(value):
    return str(UUID(str(value)))


def local_collection(override=None):
    """Use the explicit ID or local config first, then the user's personal collections."""
    if override is not None:
        try:
            return uuid(override.strip())
        except ValueError:
            raise SystemExit("--collection-id requires a Globus collection UUID.") from None

    try:
        return uuid(cli("endpoint", "local-id", raw=True))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError) as exc:
        # local-id prints its missing-installation diagnostic on stdout.
        reason = (getattr(exc, "stdout", None) or "").strip()
        print(reason or "Globus CLI could not read the local collection ID.", file=sys.stderr)
        print("Checking your account's Globus Connect Personal collections...", flush=True)

    try:
        result = cli("endpoint", "search", "--filter-scope", "my-gcp-endpoints")
        records = result["DATA"]
    except (subprocess.SubprocessError, ValueError, KeyError):
        raise SystemExit("Could not list personal collections. Check Globus login or pass "
                         "--collection-id with this computer's collection UUID.") from None
    if not records:
        raise SystemExit(
            "No personal collection found for this login. Install and open Globus Connect "
            "Personal on this computer, finish collection setup with the same account as globus "
            "whoami, and keep the app running. Then rerun the preflight.")
    if len(records) != 1:
        for record in records:
            print(record["id"], record.get("display_name") or record.get("canonical_name") or "")
        raise SystemExit("Multiple personal collections found. Add --collection-id UUID "
                         "for this computer to both the preflight and transfer commands.")
    return uuid(records[0]["id"])


def transfer_args(source, destination, label):
    endpoint, sep, path = source.partition("/")
    if not sep or not path or ".." in path.split("/"):
        raise ValueError("Invalid Dataverse source path")
    return ("transfer", uuid(endpoint) + ":/" + path, destination,
            "--label", label, "--verify-checksum", "--fail-on-quota-errors",
            "--notify", "failed,inactive")


def retry(call, attempts=5):
    for attempt in range(attempts):
        try:
            return call()
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if attempt == attempts - 1:
                raise
            time.sleep(min(60, 5 * 2**attempt))


class AutoTransfers:
    def __init__(self, cache, api, source_for, save, collection_id=None, parallel=1):
        if parallel not in (1, 2, 3):
            raise ValueError("Choose between one and three transfers")
        self.parallel = parallel
        self.active = {}
        self.api, self.source_for, self.save = api, source_for, save
        self.principal = uuid(cli("whoami")["sub"])
        self.local = local_collection(collection_id)
        self.folder = cache / "uqais-incoming"
        if self.folder.is_symlink():
            raise ValueError("Refusing a symlinked incoming folder")
        self.folder.mkdir(exist_ok=True)
        # Verify the Globus path actually reaches this cache, including external disks.
        with tempfile.NamedTemporaryFile(dir=self.folder, prefix="verify-") as f:
            f.write(os.urandom(32))
            f.flush()
            try:
                remote = cli("stat", self.destination(Path(f.name)))
                visible = int(remote.get("size") or -1) == 32
            except (subprocess.SubprocessError, TypeError, ValueError):
                visible = False
            if not visible:
                raise SystemExit(
                    f"Collection {self.local} cannot see the test file in {self.folder}. "
                    "Keep Globus Connect Personal running, grant the cache folder read/write "
                    "access in Preferences > Access, and verify the collection belongs to this computer.")
        print("Globus login and local collection path verified:", self.folder, flush=True)

    def destination(self, path):
        return self.local + ":" + str(path)

    def check(self, info):
        source = self.source_for(info)
        args = transfer_args(source, self.destination(self.folder / "preview.zip"), "UQAIS preview")
        cli(*args, "--dry-run")
        print("Globus CLI dry run passed. No transfer requested.")

    def state(self, info):
        return self.folder / (str(info["id"]) + ".json")

    def load(self, info):
        state = self.state(info)
        if not state.exists():
            return {}
        job = json.loads(state.read_text())
        if (job["principal"] != self.principal or job["collection"] != self.local
                or job["file"] != info["name"] or job["folder"] != str(self.folder)):
            raise ValueError(f"Account, collection or path changed for {info['name']}")
        return job

    def available(self):
        # Count each unconfirmed task at its full final size, even if Globus
        # preallocated a sparse file or writes under a temporary filename.
        reserved = sum(info["size"] for info, _ in self.active.values())
        return shutil.disk_usage(self.folder).free - RESERVE - reserved

    def start(self, info, job):
        name = info["name"]
        state = self.state(info)
        if not job:
            source = self.source_for(info)
            submission = cli("task", "generate-submission-id", raw=True)
            if not submission or any(c.isspace() for c in submission):
                raise ValueError("Invalid Globus submission ID")
            job.update(file=name, folder=str(self.folder), principal=self.principal,
                       collection=self.local, source=source, submission=submission,
                       nonce=str(uuid4()))
            self.save(state, job)

        path = self.folder / (uuid(job["nonce"]) + ".zip")
        if path.is_symlink():
            raise ValueError("Unexpected symlink at Globus destination")
        if "task" not in job:
            args = transfer_args(job["source"], self.destination(path), "UQAIS " + name)
            if not job.get("authorized"):
                if path.exists():
                    raise ValueError("Globus destination already exists")
                # Harvard grants read access for this principal. The numeric file ID
                # avoids reliance on a short-lived server-side download-list cache.
                body = json.dumps({"fileIds": [info["id"]], "principal": self.principal})
                grant = retry(lambda: self.api(API + "requestGlobusDownload", body))
                if grant.get(str(info["id"])) != job["source"]:
                    raise ValueError("Harvard permission response did not match the verified source")
                job["authorized"] = True
                self.save(state, job)
            if not path.exists() and info["size"] > self.available():
                raise SystemExit(f"Space changed before submitting {name}. Free space and resume.")
            # Reuse the saved submission ID if the response was lost mid-submit.
            submitted = retry(lambda: cli(*args, "--submission-id", job["submission"]))
            job["task"] = uuid(submitted["task_id"])
            self.save(state, job)

        task = uuid(job["task"])
        self.active[name] = (info, job)
        print(f"{name}: Globus task {task}", flush=True)
        if not job.get("monitored"):
            body = json.dumps({"taskIdentifier": task})
            retry(lambda: self.api(API + "monitorGlobusDownload", body))
            job["monitored"] = True
            self.save(state, job)

    def poll(self):
        for name, (info, job) in list(self.active.items()):
            state = self.state(info)
            path = self.folder / (uuid(job["nonce"]) + ".zip")
            task = uuid(job["task"])
            result = retry(lambda: cli("task", "show", task))
            status = result["status"]
            if status == "SUCCEEDED":
                if result.get("files_skipped", 0) or result.get("files_transferred", 1) != 1:
                    raise ValueError(f"Unexpected transfer file count for {task}")
                job["complete"] = True
                self.save(state, job)
                del self.active[name]
                continue
            if status == "FAILED":
                # Preserve diagnostic state and any partial data. A later invocation
                # uses a fresh destination and never treats a failed file as valid.
                state.rename(self.folder / (task + ".failed.json"))
                raise SystemExit(f"Transfer failed. Inspect globus task show {task}. "
                                 f"Check partial file {path} before restarting.")
            if status != "ACTIVE":
                raise SystemExit(f"Globus task {task} is {status}. Resolve it and rerun to resume.")
            print(f"{name}: {result.get('bytes_transferred', 0):,} of {info['size']:,} bytes",
                  flush=True)

    def schedule(self, archives):
        """Submit remote work in one process. Only the caller samples and cleans up."""
        todo = list(archives)
        # Reconcile ALL outstanding work before admitting anything else. A
        # stopped Python process does not stop Globus. After a lost submission
        # response, reuse the persisted submission ID instead of creating a task.
        for info in todo:
            job = self.load(info)
            if job.get("authorized") and not job.get("complete"):
                self.start(info, job)

        while todo:
            # The eight F_D files may be one byte-split ZIP. Hand them to
            # Parts in order and never prefetch other types into that space.
            parts = [i for i in todo if i["name"].startswith("F_D_")]
            group = parts or todo
            jobs = {i["name"]: self.load(i) for i in group}
            if not parts:
                # Consume existing work first. When parallel, start with
                # the smallest ZIP and pair it with the largest that fits.
                group = sorted(group, key=lambda i: (not jobs[i["name"]].get("complete"),
                                                     i["name"] not in self.active,
                                                     i["size"] if self.parallel > 1 else 0))
            first = group[0]
            if not self.managed(first) or jobs[first["name"]].get("complete"):
                todo.remove(first)
                yield first
                continue

            candidates = group if parts else [first, *sorted(
                group[1:], key=lambda i: -i["size"])]
            for info in candidates:
                if len(self.active) >= self.parallel:
                    break
                if info["name"] in self.active or not self.managed(info):
                    continue
                job = jobs[info["name"]]
                if job.get("complete"):
                    continue
                if info["size"] > self.available():
                    if parts or info == first:
                        break
                    continue
                self.start(info, job)

            if self.active:
                count = len(self.active)
                self.poll()
                if len(self.active) == count:
                    time.sleep(60)
            else:
                raise SystemExit(f"Insufficient space for {first['name']}. "
                                 f"Need {(first['size'] + RESERVE) / 1e9:.2f} GB free "
                                 "including the 15 GB buffer. Free space and resume.")

    def managed(self, info):
        manual = self.folder.parent / info["name"]
        if manual.exists() and self.state(info).exists():
            raise SystemExit(f"Both managed and manual copies found for {manual}. "
                             "Move the manual copy outside the cache and resume.")
        return info.get("storage") == "globusNT" and not manual.exists()

    def fetch(self, info):
        # schedule() has normally completed this task already. Keep direct
        # single-file use resumable too.
        job = self.load(info)
        if not job.get("complete"):
            if not job.get("authorized") and info["size"] > self.available():
                raise SystemExit(f"Insufficient disk space for {info['name']}. Free space and resume.")
            self.start(info, job)
            while not job.get("complete"):
                self.poll()
                if not job.get("complete"):
                    time.sleep(60)
        path = self.folder / (uuid(job["nonce"]) + ".zip")
        if path.is_symlink():
            raise ValueError("Unexpected symlink at Globus destination")
        name = info["name"]
        if not path.is_file() or path.stat().st_size != info["size"]:
            raise ValueError(f"Completed Globus file missing or wrong size: {path}")
        return path
