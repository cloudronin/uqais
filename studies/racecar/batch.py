# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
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
  the batch pauses (PAUSED) instead of carrying on. One written exception: while
  base-car-exception.json is active, and for the car it names only, a first case that misses
  the plausibility band's CLA or CLA/CDA does not pause for that. Every other check still pauses,
  and the case keeps its true result. Set "active" to false there to switch it off.
- **The average rule** (D-105, cfd/average.py). A case runs --iters iterations. If its average downforce or
  drag is not yet known well enough, it runs on, 500 iterations at a time, until it is or it has run
  --max-iters (9000). A case that still misses then is kept, but marked: "excluded" in its summary.json,
  status "excluded" in batch.log. Whatever builds the training data must skip those (excluded() below).
- **One speed.** The batch trains at one free-stream speed (cfd/speed.py U_INF). It pauses before any
  CFD if the plan names a speed, or if a finished case it would count ran at another one. Speed is
  the experiment's hidden variable, so its cases are run apart (run_case --speed, another folder).
- **A restart runs the cases as the start did.** A restart is started with --root alone (launchd/), so
  <root>/batch-config.json is all it knows. A start that names --h0, --iters, --max-iters, --avg-fields,
  --no-avg-fields or --heartbeat-cmd on the command line saves it to that file ("h0", "iters", "max_iters",
  "avg_fields", "heartbeat_cmd") before any case runs. --max-cases is not saved: it limits one start, and a
  restart runs on through the plan.
- **One kind of fields.** The batch pauses before any CFD if a finished case it would count was saved with
  averaged fields (D-107) and this start would save none, or the other way round.
- **Sign of life.** While it runs it writes <root>/heartbeat.json every 10 minutes and, with
  --heartbeat-cmd, sends it off the machine (heartbeat.py).
- **Stop at any time:** `touch <root>/STOP` (the batch finishes the current case, then exits),
  or kill the process; a killed case is redone on the next start.
- **A failed case is run once more, the next time the batch is started**, never in a loop. An orderly
  restart stops the solver first, which looks just like a case that failed by itself. Its first
  record is kept as failed-1.json. One that fails again is left alone: delete its dataset folder to
  retry it.
- **Failures in a row pause the batch.** After MAX_FAIL_STREAK failed cases in a row, or if OpenFOAM
  cannot be started at all, it writes PAUSED: that points at the machine rather than at the cases.
- **One batch, one solver.** batch.lock is held with a lock of the operating system, which ends with the
  process that holds it, so a file left by a power cut never blocks a start. Before every case the
  batch waits until no other OpenFOAM program is running: a solver can outlive a batch that was killed.
- **Preflight** (carscript/preflight.py; Vishnu, 2026-12-06). Before a case's CFD, stage 1
  checks its geometry and the parameter-dependent rules (seconds). Between the mesh and the
  solver, stage 2 checks the mesh (cfd/run_case.py). A rejected case leaves
  <root>/dataset/<case_id>/rejected.json naming its replacement: the next unused case of the
  same pool in reserve.csv, which takes the rejected case's split and runs at once. Rejections
  are on validity only, never on expected aerodynamics. After MAX_REJECT_STREAK rejections in
  a row the batch pauses, since that points at a systematic fault rather than a bad variant.
"""

import argparse
import csv
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cfd.average import MAX_ITER  # noqa: E402
from cfd.speed import U_INF, case_speed  # noqa: E402
from heartbeat import Heartbeat  # noqa: E402

MIN_FREE_GB = 15.0
MAX_REJECT_STREAK = 3
MAX_FAIL_STREAK = MAX_REJECT_STREAK   # the same rule for cases whose run failed
WAIT_S = 60                           # between looks while another solver is running
# every program Allrun starts, on either OpenFOAM line (cfd/case.py)
FOAM = ("blockMesh", "surfaceFeatureExtract", "surfaceFeatures", "decomposePar", "snappyHexMesh", "splitMeshRegions",
        "checkMesh", "potentialFoam", "simpleFoam", "foamRun")
EXCUSABLE = {"CLA_in_band", "L_over_D_in_band"}   # the only checks base-car-exception.json may excuse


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


def retry_once(data_root, cid):
    """A failed case that has had one try only."""
    return failed(data_root, cid) and not (data_root / cid / "failed-1.json").exists()


def excluded(data_root, cid):
    """Why a finished case must stay out of the training data, or None."""
    return json.loads((data_root / cid / "summary.json").read_text()).get("excluded") if done(data_root, cid) else None


def exclusion(s):
    """The reason to exclude this result, or None: its average missed the rule at the last iteration."""
    av = s.get("average")
    if not av or av["passes"]:
        return None
    return f"average misses {av['rule']} after {av['last_iteration']} iterations"


def rejected(data_root, cid):
    p = data_root / cid / "rejected.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def used_reserves(data_root):
    used = set()
    for p in data_root.glob("*/rejected.json"):
        try:
            rb = json.loads(p.read_text()).get("replaced_by")
        except (OSError, ValueError):
            continue
        if rb:
            used.add(rb)
    return used


def read_reserve(path):
    path = Path(path)
    if not path.exists():
        return []
    with open(path) as f:
        return sorted(csv.DictReader(f), key=lambda r: (r["pool"], int(r["use_order"])))


def next_reserve(reserve, pool, data_root):
    used = used_reserves(data_root)
    for r in reserve:
        if r["pool"] == pool and r["case_id"] not in used and not done(data_root, r["case_id"]) \
                and not failed(data_root, r["case_id"]) and not rejected(data_root, r["case_id"]):
            return r
    return None


def _default_preflight(params, h0):
    from carscript.preflight import stage1
    return stage1(params, h0)


def read_exception(path):
    """The written base-car exception, or None when it is absent or switched off."""
    path = Path(path)
    if not path.exists():
        return None
    e = json.loads(path.read_text())
    if e["active"] is not True:
        return None
    if not set(e["accepted_checks"]) <= EXCUSABLE:
        raise ValueError(f"{path.name} may accept only {sorted(EXCUSABLE)}, not {e['accepted_checks']}")
    return e


def failed_checks(s):
    """Names of the sanity checks the case failed; "no checks" when the run left none."""
    ch = s.get("checks") or {}
    if ch.get("all_pass"):
        return []
    return [k for k, v in ch.items() if k != "all_pass" and not v] or ["no checks"]


def excused_checks(s, exception):
    """The checks the exception lets this case fail: none if it was built as another car."""
    if exception is None or any(s.get(k) != v for k, v in exception["car"].items()):
        return set()
    return set(exception["accepted_checks"])


def speed_problem(rows, data_root):
    """Why this plan or its finished cases would mix speeds, or None."""
    if any("speed" in k for r in rows for k in r):
        return "the plan has a speed column, but the batch runs one speed"
    for r in rows:
        if done(data_root, r["case_id"]) and case_speed(data_root / r["case_id"]) != U_INF:
            return f"finished case {r['case_id']} ran at {case_speed(data_root / r['case_id']):g} m/s, not {U_INF:g}"
    return None


def has_avg_fields(data_root, cid):
    """Whether a finished case was run with averaged fields (cfd/run_case.py records where they start)."""
    return json.loads((data_root / cid / "summary.json").read_text()).get("field_avg_start") is not None


def fields_problem(rows, data_root, avg_fields):
    """Why this start and its finished cases would mix cases with and without averaged fields, or None."""
    for r in rows:
        cid = r["case_id"]
        if not done(data_root, cid) or has_avg_fields(data_root, cid) == avg_fields:
            continue
        if avg_fields:
            return (f"finished case {cid} has no averaged fields, but this batch saves them; move dataset/{cid} away "
                    f"so that it runs again, or start once with --no-avg-fields to run every case without them")
        return (f"finished case {cid} has averaged fields, but this start would save none; start once with "
                f"--avg-fields, or set \"avg_fields\": true in batch-config.json")
    return None


# what a start may name on the command line and a restart must still know: every setting that changes how a
# case is run or where the sign of life goes. Not --max-cases, which limits one start, nor the plan's files.
SAVED = ("h0", "iters", "max_iters", "avg_fields", "heartbeat_cmd")


def save_settings(cfg_path, cfg, given):
    """Write the settings named on the command line into batch-config.json; returns the ones that changed it.
    The file is replaced in one step and forced to disk first, so a power cut leaves the old or the new one."""
    new = {k: given[k] for k in SAVED if given.get(k) is not None and cfg.get(k) != given[k]}
    if new:
        tmp = cfg_path.with_name(cfg_path.name + ".tmp")
        with open(tmp, "w") as f:
            f.write(json.dumps({**cfg, **new}, indent=2) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, cfg_path)
    return new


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
    status = "ok" if ch.get("all_pass") else ("excluded" if s.get("excluded") else "checks-failed" if ch else "run-failed")
    return (f"{s.get('finished_utc', '?'):20s}  {s['case_id']:4s}  {s.get('split', '?'):8s}  {status:12s}  "
            f"{s.get('cells') or 0:9d}  {s.get('wall_s', 0) / 3600:5.2f}  {s.get('solve_s_per_iter', float('nan')):10.2f}  "
            f"{f.get('downforce_N', float('nan')):11.0f}  "
            f"{f.get('drag_N', float('nan')):6.0f}  {f.get('CLA_m2', float('nan')):6.2f}  {f.get('CDA_m2', float('nan')):6.2f}  "
            f"{free:7.1f}  {_boot(s):16s}  {','.join(bad) or '-'}")


def _boot(s):
    b = s.get("boot_time_unix")
    return time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(b)) if b else "?"


def acquire_lock(root):
    """The open batch.lock, held until release_lock or the end of this process, or None if another batch
    holds it. The process number inside is for people only."""
    while True:
        lock = open(root / "batch.lock", "a+")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock.close()
            return None
        if os.fstat(lock.fileno()).st_nlink:
            break
        lock.close()  # the batch that held it removed the file just now; take the new one
    lock.truncate(0)
    lock.write(f"{os.getpid()} {time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    lock.flush()
    return lock


def release_lock(root, lock):
    (root / "batch.lock").unlink(missing_ok=True)
    lock.close()


def running_solver():
    """"<process number> <name>" of an OpenFOAM program that is running, or None. Exact names only, so
    that reading a solver's log does not count."""
    out = subprocess.run(["pgrep", "-lx", "|".join(FOAM)], capture_output=True, text=True).stdout.splitlines()
    return out[0] if out else None


def _utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def reject_line(cid, split, stage, reasons, replaced_by):
    return (f"{_utc():20s}  {cid:4s}  {split:8s}  {'rejected-' + stage:12s}  "
            f"replaced by {replaced_by or 'nothing (reserve empty)'}: {' | '.join(reasons)}")


def main(argv=None, run_case=None, preflight=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/Users/vishnu/racecar")
    ap.add_argument("--design", default=str(HERE / "design.csv"))
    ap.add_argument("--reserve", default=str(HERE / "reserve.csv"))
    ap.add_argument("--exception", default=str(HERE / "base-car-exception.json"))
    ap.add_argument("--h0", type=float, default=None, help="mesh size, m. This, --iters, --max-iters and "
                    "--heartbeat-cmd are saved to batch-config.json when given, so a restart keeps them")
    ap.add_argument("--iters", type=int, default=None)
    ap.add_argument("--max-iters", type=int, default=None, help=f"cap for a case that misses the average rule (default {MAX_ITER})")
    ap.add_argument("--avg-fields", action=argparse.BooleanOptionalAction, default=None, help="also save the surface "
                    "fields averaged over the same iterations as the forces. Saved to batch-config.json, so a restart "
                    "keeps it (default: \"avg_fields\" in batch-config.json, or the last iteration only)")
    ap.add_argument("--max-cases", type=int, default=None)
    ap.add_argument("--heartbeat-cmd", default=None, help="shell command that carries the file $HEARTBEAT off this "
                    "machine; run after every write of it (default: \"heartbeat_cmd\" in batch-config.json, or none)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    cfg_path = root / "batch-config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    h0 = a.h0 or cfg.get("h0")
    iters = a.iters or cfg.get("iters")
    max_iter = a.max_iters or cfg.get("max_iters") or MAX_ITER
    if not h0 or not iters:
        print("batch: no mesh level / iteration count set (batch-config.json); refusing to start")
        return 2
    if not isinstance(cfg.get("avg_fields", False), bool):
        print("batch: \"avg_fields\" in batch-config.json must be true or false; refusing to start")
        return 2
    avg_fields = cfg.get("avg_fields", False) if a.avg_fields is None else a.avg_fields
    exception = read_exception(a.exception)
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
    if preflight is None:
        preflight = _default_preflight
    from carscript.dims import PARAMS

    beat, ended = None, "stopped"
    try:
        saved = save_settings(cfg_path, cfg, {"h0": a.h0, "iters": a.iters, "max_iters": a.max_iters,
                                              "avg_fields": a.avg_fields, "heartbeat_cmd": a.heartbeat_cmd})
        if saved:
            log_line(log, f"# {_utc()}  saved to {cfg_path.name}, for every restart: {json.dumps(saved)}")
        with open(a.design) as f:
            rows = sorted(csv.DictReader(f), key=lambda r: int(r["run_order"]))
        reserve = read_reserve(a.reserve)
        by_id = {r["case_id"]: r for r in reserve}
        ids = [r["case_id"] for r in rows + reserve]
        beat = Heartbeat(root, runs_root, lambda: (sum(done(data_root, c) for c in ids), sum(
            failed(data_root, c) and not done(data_root, c) for c in ids)), len(rows), a.heartbeat_cmd or cfg.get("heartbeat_cmd"))
        beat.start()

        def pause(msg):
            beat.note(msg)
            (root / "PAUSED").write_text(msg + "\n")
            log_line(log, f"# {_utc()}  PAUSED: {msg}")
            notify(msg)

        mixed = speed_problem(rows + reserve, data_root) or fields_problem(rows + reserve, data_root, avg_fields)
        if mixed:
            pause(mixed)
            return 0

        def replace(cid, split, pool, stage, record):
            nxt = next_reserve(reserve, pool, data_root)
            record.update({"replaced_by": nxt["case_id"] if nxt else None, "split": split,
                           "rejected_at": stage, "rejected_utc": _utc()})
            (data_root / cid).mkdir(parents=True, exist_ok=True)
            (data_root / cid / "rejected.json").write_text(json.dumps(record, indent=2))
            reasons = (record.get("preflight_geometry") if stage == "geometry"
                       else record.get("preflight_mesh", {})).get("reject", [])
            log_line(log, reject_line(cid, split, stage, reasons, record["replaced_by"]))
            return nxt

        first_in_this_batch = not any(done(data_root, r["case_id"]) for r in rows + reserve)
        n_run = 0
        streak = 0
        fails = 0
        again = {r["case_id"] for r in rows + reserve if retry_once(data_root, r["case_id"])}
        for plan_row in rows:
            split = plan_row["split"]
            pool = "out" if split == "test_out" else "in"
            r = plan_row
            while True:  # one plan slot: the planned case, or its replacement chain
                cid = r["case_id"]
                rj = rejected(data_root, cid)
                if rj is not None:
                    rb = rj.get("replaced_by")
                    if rb is None:  # the reserve was empty when it was rejected; try again
                        nxt = next_reserve(reserve, pool, data_root)
                        if nxt is None:
                            pause(f"reserve pool '{pool}' is empty; cannot replace {cid}")
                            return 0
                        rj["replaced_by"] = nxt["case_id"]
                        (data_root / cid / "rejected.json").write_text(json.dumps(rj, indent=2))
                        rb = rj["replaced_by"]
                    r = by_id[rb]
                    continue
                if done(data_root, cid) or (failed(data_root, cid) and cid not in again):
                    break
                other = running_solver()
                if other and not (root / "STOP").exists():
                    log_line(log, f"# {_utc()}  waiting before {cid}: another OpenFOAM program is running ({other})")
                    while running_solver() and not (root / "STOP").exists():
                        time.sleep(WAIT_S)
                if (root / "STOP").exists():
                    log_line(log, f"# {_utc()}  STOP file found; batch stopped before {cid}")
                    return 0
                free = free_gb(root)
                if free < MIN_FREE_GB:
                    pause(f"free disk {free:.1f} GB is under {MIN_FREE_GB:.0f} GB; paused before {cid}")
                    return 0
                if a.max_cases is not None and n_run >= a.max_cases:
                    return 0
                params = {n: float(r[n]) for n in PARAMS}
                pf = preflight(params, h0)
                if pf["reject"]:
                    nxt = replace(cid, split, pool, "geometry",
                                  {"case_id": cid, "params": params, "plan_case": plan_row["case_id"],
                                   "preflight_geometry": pf})
                    streak += 1
                    if streak >= MAX_REJECT_STREAK:
                        pause(f"{streak} cases rejected in a row (last {cid}); looks systematic")
                        return 0
                    if nxt is None:
                        pause(f"reserve pool '{pool}' is empty; cannot replace {cid}")
                        return 0
                    r = nxt
                    continue
                if cid in again:
                    again.discard(cid)
                    (data_root / cid / "failed.json").rename(data_root / cid / "failed-1.json")
                    log_line(log, f"# {_utc()}  {cid} failed when the batch last ran; running it once more")
                beat.case = cid
                try:
                    s = run_case(cid, params, h0, runs_root, data_root, end_iter=iters, max_iter=max_iter,
                                 avg_fields=avg_fields)
                except FileNotFoundError as e:
                    if e.filename not in ("openfoam", "bash"):
                        raise
                    pause(f"cannot start OpenFOAM ({e}); paused at {cid}, which counts as not run")
                    return 0
                s["split"] = split
                s["plan_case"] = plan_row["case_id"]
                s["preflight_geometry"] = pf
                if s.get("rejected_at") == "mesh":
                    nxt = replace(cid, split, pool, "mesh", s)
                    streak += 1
                    if streak >= MAX_REJECT_STREAK:
                        pause(f"{streak} cases rejected in a row (last {cid}); looks systematic")
                        return 0
                    if nxt is None:
                        pause(f"reserve pool '{pool}' is empty; cannot replace {cid}")
                        return 0
                    r = nxt
                    continue
                streak = 0
                s["excluded"] = exclusion(s)
                if s.get("kept_files_verified"):
                    (data_root / cid / "summary.json").write_text(json.dumps(s, indent=2))
                n_run += 1
                log_line(log, case_line(s, free_gb(root)))
                fails = 0 if s.get("kept_files_verified") else fails + 1
                if fails:
                    beat.note(f"{cid} failed at {_utc()}, return code {s.get('allrun_returncode')}")
                if fails >= MAX_FAIL_STREAK:
                    pause(f"{fails} cases failed in a row (last {cid}); looks systematic. Each runs once more when the "
                          f"batch is started again, unless it had failed before")
                    return 0
                if first_in_this_batch:
                    first_in_this_batch = False
                    bad = failed_checks(s)
                    stop = [k for k in bad if k not in excused_checks(s, exception)]
                    if stop:
                        pause(f"first case {cid} failed its sanity checks ({', '.join(stop)}); batch paused for a look")
                        return 0
                    if bad:
                        log_line(log, f"# {_utc()}  first case {cid} misses {', '.join(bad)}; accepted by "
                                      f"{Path(a.exception).name} ({exception['date']}), so the batch goes on")
                    try:
                        from cfd.pictures import all_pictures
                        all_pictures(data_root / cid, root / "first-case-pictures")
                    except Exception as e:  # noqa: BLE001 - pictures must never stop the batch
                        log_line(log, f"# pictures for {cid} failed: {e}")
                break
        out = [r["case_id"] for r in rows + reserve if excluded(data_root, r["case_id"])]
        ended = "finished"
        log_line(log, f"# {_utc()}  batch complete; excluded from the training data: {', '.join(out) or 'none'}")
        return 0
    except BaseException as e:
        ended = "crashed"
        if beat:
            beat.note(f"{type(e).__name__}: {e}")
        raise
    finally:
        if beat:
            beat.end("paused" if ended == "stopped" and (root / "PAUSED").exists() else ended)
        release_lock(root, lock)


if __name__ == "__main__":
    sys.exit(main())
