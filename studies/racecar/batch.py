"""The batch runner for work package H.

    python batch.py [--h0 0.32] [--iters 2500] [--root /Users/vishnu/racecar]

Behaviour (spec "Where the CFD runs", and Vishnu's instructions of 2026-12-06):

- Runs the cases of design.csv in run order, one at a time.
- **Resumes after a restart without redoing finished cases.** A case is finished when
  <root>/dataset/<case_id>/summary.json exists and says kept_files_verified. A case that was
  cut off part-way is started again from scratch (its half-written folder is replaced).
- **One line per finished case** is appended to <root>/batch.log (plain text, one case per
  line, readable with `cat` or `tail -f`).
- **Disk guard.** Before every case it checks free space on the disk. Under 15 GB it writes
  <root>/PAUSED with the reason, logs it, raises a macOS notification and exits. It does not
  start again until PAUSED is removed.
- **Keeps only what the dataset needs** (surface fields, planes, forces, logs) and deletes the
  solver's scratch once those files are written and read back (cfd/run_case.py).
- **First-case gate.** If the first case run by the batch fails any automated sanity check,
  the batch pauses (PAUSED) instead of carrying on.
- **Stop at any time:** `touch <root>/STOP` (the batch finishes the current case, then exits),
  or kill the process; a killed case is redone on the next start.
- A failed case is logged and skipped, never retried in a loop. Delete its dataset folder to
  retry it.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MIN_FREE_GB = 15.0


def done(data_root, cid):
    s = data_root / cid / "summary.json"
    if not s.exists():
        return False
    try:
        return bool(json.loads(s.read_text()).get("kept_files_verified"))
    except (OSError, ValueError):
        return False


def failed(data_root, cid):
    return (data_root / cid / "failed.json").exists()


def free_gb(path):
    return shutil.disk_usage(path).free / 1024**3


def notify(msg):
    try:
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "Race-car batch"'],
                       timeout=10, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        pass


LOG_HEADER = ("# finished_utc        case  split     status        cells      hours  s_per_iter  downforce_N  drag_N  "
              "CLA_m2  CDA_m2  free_GB  boot_utc          checks_failed\n")


def log_line(log, text):
    new = not log.exists()
    with open(log, "a") as f:
        if new:
            f.write(LOG_HEADER)
        f.write(text.rstrip("\n") + "\n")


def case_line(s, free):
    f = s.get("forces", {}).get("all", {})
    ch = s.get("checks", {})
    bad = [k for k, v in ch.items() if k != "all_pass" and not v]
    status = "ok" if ch.get("all_pass") else ("checks-failed" if ch else "run-failed")
    return (f"{s.get('finished_utc', '?'):20s}  {s['case_id']:4s}  {s.get('split', '?'):8s}  {status:12s}  "
            f"{s.get('cells') or 0:9d}  {s.get('wall_s', 0) / 3600:5.2f}  {s.get('solve_s_per_iter', float('nan')):10.2f}  "
            f"{f.get('downforce_N', float('nan')):11.0f}  "
            f"{f.get('drag_N', float('nan')):6.0f}  {f.get('CLA_m2', float('nan')):6.2f}  {f.get('CDA_m2', float('nan')):6.2f}  "
            f"{free:7.1f}  {_boot(s):16s}  {','.join(bad) or '-'}")


def _boot(s):
    b = s.get("boot_time_unix")
    return time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(b)) if b else "?"


def acquire_lock(root):
    lock = root / "batch.lock"
    if lock.exists():
        try:
            pid = int(lock.read_text().split()[0])
            os.kill(pid, 0)
            return None  # another batch is alive
        except (ValueError, OSError):
            pass  # stale lock from before a restart
    lock.write_text(f"{os.getpid()} {time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    return lock


def main(argv=None, run_case=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/Users/vishnu/racecar")
    ap.add_argument("--design", default=str(HERE / "design.csv"))
    ap.add_argument("--h0", type=float, default=None)
    ap.add_argument("--iters", type=int, default=None)
    ap.add_argument("--max-cases", type=int, default=None)
    a = ap.parse_args(argv)
    root = Path(a.root)
    cfg_path = root / "batch-config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    h0 = a.h0 or cfg.get("h0")
    iters = a.iters or cfg.get("iters")
    if not h0 or not iters:
        print("batch: no mesh level / iteration count set (batch-config.json); refusing to start")
        return 2
    data_root, runs_root, log = root / "dataset", root / "runs", root / "batch.log"
    data_root.mkdir(parents=True, exist_ok=True)
    runs_root.mkdir(parents=True, exist_ok=True)
    if (root / "PAUSED").exists():
        print("batch: PAUSED file present; remove it to resume")
        return 0
    lock = acquire_lock(root)
    if lock is None:
        print("batch: another batch process is running")
        return 0
    if run_case is None:
        from cfd.run_case import run_case as _rc
        run_case = _rc
    from carscript.dims import PARAMS

    try:
        with open(a.design) as f:
            rows = sorted(csv.DictReader(f), key=lambda r: int(r["run_order"]))
        first_in_this_batch = not any(done(data_root, r["case_id"]) for r in rows)
        n_run = 0
        for r in rows:
            cid = r["case_id"]
            if done(data_root, cid) or failed(data_root, cid):
                continue
            if (root / "STOP").exists():
                log_line(log, f"# {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}  STOP file found; batch stopped before {cid}")
                return 0
            free = free_gb(root)
            if free < MIN_FREE_GB:
                msg = f"free disk {free:.1f} GB is under {MIN_FREE_GB:.0f} GB; paused before {cid}"
                (root / "PAUSED").write_text(msg + "\n")
                log_line(log, f"# {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}  PAUSED: {msg}")
                notify(msg)
                return 0
            if a.max_cases is not None and n_run >= a.max_cases:
                return 0
            params = {n: float(r[n]) for n in PARAMS}
            s = run_case(cid, params, h0, runs_root, data_root, end_iter=iters)
            s["split"] = r["split"]
            if s.get("kept_files_verified"):
                (data_root / cid / "summary.json").write_text(json.dumps(s, indent=2))
            n_run += 1
            log_line(log, case_line(s, free_gb(root)))
            if first_in_this_batch:
                first_in_this_batch = False
                if not s.get("checks", {}).get("all_pass"):
                    msg = f"first case {cid} failed its sanity checks; batch paused for a look"
                    (root / "PAUSED").write_text(msg + "\n")
                    log_line(log, f"# PAUSED: {msg}")
                    notify(msg)
                    return 0
                try:
                    from cfd.pictures import all_pictures
                    all_pictures(data_root / cid, root / "first-case-pictures")
                except Exception as e:  # noqa: BLE001 - pictures must never stop the batch
                    log_line(log, f"# pictures for {cid} failed: {e}")
        log_line(log, f"# {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}  batch complete")
        return 0
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
