# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""After the macOS update: check the Mac, then start the full batch, only if everything passes. Vishnu runs it, once:
    bash /Users/vishnu/racecar/mini-28-days/after-update.sh
First about a minute of quick checks, while someone is at the Mac. Then the long part goes on by itself, detached from the window:
the base car check (about 2.2 h), the code brought to main, the race car tests, the batch settings, the start. It stops at the first thing
that is wrong, with one line that begins with STOPPED, and does nothing after it. Everything is also in after-update-log.txt.
Run again after a stop, it does not repeat a base car check that already passed on this macOS."""
import fcntl, json, os, platform, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; REPO = ROOT / "uqais"; DATA = ROOT / "dataset"
PY = ROOT / ".venv/bin/python"; LOG = HERE / "after-update-log.txt"
COMMIT = "34e9bee61297b43536fe2bff64aea143b56b5a5d"   # GitHub main on 26 December 2026, 16:46: pull requests up to 89
OLD_MACOS = "15.5"
PILOTS = ("c215", "c099", "c179"); ASIDE = DATA / "pilot-h032"
SETTINGS = {"h0": 0.25, "iters": 2500, "avg_fields": True, "heartbeat_cmd": str(HERE / "send-heartbeat.sh")}
FOAM = "blockMesh|surfaceFeatureExtract|surfaceFeatures|decomposePar|snappyHexMesh|splitMeshRegions|checkMesh|potentialFoam|simpleFoam|foamRun"
TESTS = "tests/test_racecar_script.py"
SLOW = {"BatchRunner": 60, "TestFloorFences": 60, "Watertight": 40, "FieldMap": 40, "FieldModelEndToEnd": 40, "ReferenceCar": 20}   # rough weights, only to share the work out
WATCH_S, SETTLED_S = 30, 900  # looks at the first case; how long the batch must live on after it
RESIDUAL_ONLY = r"first case (\w+) failed its sanity checks \(converged_p_residual\); batch paused for a look"   # batch.py's own words
START_LIMIT_S = 1800          # the first case must be solving by then; meshing took 7 minutes on these cars
for p in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"):
    if p not in os.environ["PATH"].split(":"): os.environ["PATH"] += ":" + p


class Stop(Exception):
    pass


def say(text):
    line = time.strftime("%H:%M:%S  ") + text
    with open(LOG, "a") as f: f.write(line + "\n")
    if "--night" not in sys.argv: print(line, flush=True)


def run(cmd, **k):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, stdin=subprocess.DEVNULL, **k)


def git(*a):
    r = run(["git", "-C", REPO, *a])
    return r.returncode, r.stdout.strip()


def held(path):
    """Whether another process holds the lock on this file (as batch.py locks batch.lock)."""
    if not path.exists(): return False
    with open(path, "a+") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return False
        except OSError: return True


def summary(d):
    try: s = json.loads((d / "summary.json").read_text())
    except (OSError, ValueError): return None
    return s if s.get("kept_files_verified") else None


def sign(state, error=None):
    """The sign of life in Dropbox before the batch writes its own."""
    f = HERE / "before-start-heartbeat.json"
    f.write_text(json.dumps({"written": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "state": state, "case": None, "last_error": error}, indent=1) + "\n")
    try: return run([HERE / "send-heartbeat.sh"], env={**os.environ, "HEARTBEAT": str(f)}, timeout=60).returncode
    except subprocess.TimeoutExpired: return "no answer"


# ---- quick checks -------------------------------------------------------------------------------------------------------------
def nothing_running():
    other = run(["pgrep", "-lx", FOAM]).stdout.splitlines()
    if other: raise Stop(f"a solver is still running ({other[0]})")
    if held(ROOT / "batch.lock"): raise Stop("the batch is already running")
    for name in ("PAUSED", "STOP"):
        if (ROOT / name).exists(): raise Stop(f"a {name} file is there: {(ROOT / name).read_text().strip()[:200] or 'no reason written in it'}")
    return "no solver and no batch is running"


def c179_not_worse():
    """Vishnu, 2026-12-26: 0.25 m "if the third car doesnt get worse": it misses no check at 0.25 m that it passed at 0.32 m."""
    old = summary(ASIDE / "c179") or summary(DATA / "c179"); new = summary(DATA / "mesh-pairs/c179_h025")
    if not old or old["h0_m"] != 0.32: raise Stop("c179's stored 0.32 m result was not found")
    if not new or new["h0_m"] != 0.25: raise Stop("c179 has no finished 0.25 m result, so the condition for the 0.25 m mesh cannot be read")
    a, b = ({**s["checks"], "average_rule": s["average"]["passes"]} for s in (old, new))
    worse = [k for k in a if k != "all_pass" and a[k] and not b.get(k)]
    if worse: raise Stop(f"c179 got worse at 0.25 m ({', '.join(worse)}), so the 0.25 m mesh does not apply")
    return "c179 did not get worse at 0.25 m, so the 0.25 m mesh applies"


def macos():
    v = run(["sw_vers", "-productVersion"]).stdout.strip()
    if v == OLD_MACOS: raise Stop(f"macOS is still {v}; update it first")
    return f"macOS is {v}"


def mac_settings():
    r = run(["bash", HERE / "settings-28-days.sh", "--check"])
    n = r.stdout.count("<- would change")
    if r.returncode or n: raise Stop(f"{n or 'the'} Mac setting(s) are not as wanted; run settings-28-days.sh first")
    return "the Mac's settings are as wanted"


def dropbox():
    rc = sign("checking the Mac after the macOS update; the batch has not started")
    if rc: raise Stop({3: "Dropbox is not running; open it first", 4: "the Dropbox folder was not found"}.get(rc, f"the sign of life could not be copied into Dropbox ({rc})"))
    return "Dropbox is running and the sign of life was copied into it"


def openfoam():
    try: r = run(["openfoam", "-c", "simpleFoam -help > /dev/null && mpirun -np 6 true"], timeout=180)
    except FileNotFoundError: raise Stop("OpenFOAM was not found")
    except subprocess.TimeoutExpired: raise Stop("OpenFOAM did not answer in 3 minutes; look for a permission window on the screen")
    if r.returncode: raise Stop(f"OpenFOAM does not start: {(r.stderr or r.stdout).strip()[-200:]}")
    return "OpenFOAM starts"


def disk():
    gb = shutil.disk_usage(ROOT).free / 1024**3
    if gb < 15: raise Stop(f"only {gb:.0f} GB free; the batch needs 15")
    return f"{gb:.0f} GB free"


def code_ready():
    if git("status", "--porcelain")[1]: raise Stop("the batch's code has changes that are not committed")
    if git("rev-parse", "--abbrev-ref", "HEAD")[1] != "main": raise Stop("the batch's code is not on main")
    if git("cat-file", "-e", COMMIT + "^{commit}")[0] or git("merge-base", "--is-ancestor", "HEAD", COMMIT)[0]:
        raise Stop(f"the batch's code cannot be brought to {COMMIT[:7]}")
    return f"the code can be brought to main at {COMMIT[:7]}"


# ---- the long part ------------------------------------------------------------------------------------------------------------
def base_car():
    done = summary(DATA / "update-check/upd_after")
    again = done and done.get("machine") == platform.platform()
    say("base car check: " + ("already run on this macOS; reading it again" if again else "started, about 2.2 hours"))
    with open(LOG, "a") as f:
        rc = subprocess.run([PY, "-u", HERE / "after_update_check.py", *(["compare"] if again else []), "after"], stdout=f, stderr=f, stdin=subprocess.DEVNULL).returncode
    if rc: raise Stop({3: "the base car check found another run active", 4: "under 15 GB free"}.get(
        rc, "the base car does not give the same numbers after the update, or its run did not finish (details above)"))
    return "the base car gives the same numbers within the rule (IDENTICAL or MATCHES, above)"


def code_to_main():
    if git("merge", "--ff-only", COMMIT)[0] or git("rev-parse", "HEAD")[1] != COMMIT: raise Stop("the code could not be brought to main")
    return f"the code is at main, {COMMIT[:7]}"


def tests():
    env = {**os.environ, "PYTHONPATH": f"{REPO / 'src'}:{REPO}"}
    ids = re.findall(rf"^{re.escape(TESTS)}::(\w+)::", run([PY, "-m", "pytest", "--rootdir", REPO, "--collect-only", "-q", TESTS], cwd=REPO, env=env).stdout, re.M)
    if not ids: raise Stop("the race car tests could not be read")
    parts = [[], [], []]
    for c in sorted(set(ids), key=lambda c: -SLOW.get(c, 1)):
        min(parts, key=lambda p: sum(SLOW.get(x, 1) for x in p)).append(c)
    say(f"race car tests: {len(ids)} tests started, in three parts at once")
    out = [HERE / f"after-update-tests-{i}.txt" for i in range(3)]
    ps = [subprocess.Popen([str(PY), "-m", "pytest", "--rootdir", str(REPO), "-q", "-rf", *(f"{TESTS}::{c}" for c in p)], cwd=REPO, env=env, stdin=subprocess.DEVNULL,
                           stdout=open(o, "w"), stderr=subprocess.STDOUT) for p, o in zip(parts, out) if p]
    rcs = [p.wait() for p in ps]
    text = "\n".join(o.read_text(errors="replace") for o in out[:len(ps)])
    n = {k: sum(int(x) for x in re.findall(rf"(\d+) {k}\b", "\n".join(t.strip().splitlines()[-1] for t in (o.read_text(errors="replace") for o in out[:len(ps)]) if t.strip())))
         for k in ("passed", "skipped", "failed", "errors?")}
    bad = re.findall(r"^FAILED \S+::(\w+)", text, re.M)
    if any(rcs) or n["passed"] + n["skipped"] != len(ids):
        raise Stop(f"race car tests: {n['passed']} of {len(ids)} passed; failed: {', '.join(bad) or 'see after-update-tests-*.txt'}")
    return f"race car tests: {n['passed']} passed, {n['skipped']} skipped, 0 failed"


def pilots_aside():
    """The three 0.32 m pilot results have no averaged fields and another mesh, so the batch would pause on them. Moved, not deleted."""
    moved = []
    for c in PILOTS:
        s = summary(DATA / c)
        if s and s["h0_m"] == 0.32:
            if (ASIDE / c).exists(): raise Stop(f"{c} is already in dataset/{ASIDE.name}")
            ASIDE.mkdir(exist_ok=True); (DATA / c).rename(ASIDE / c); moved.append(c)
    return f"0.32 m pilot results moved to dataset/{ASIDE.name}: {', '.join(moved) or 'already there'}"


def settings():
    p = ROOT / "batch-config.json"
    if p.exists() and json.loads(p.read_text()) != SETTINGS: raise Stop("batch-config.json is already there with other settings")
    if not p.exists():
        tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(SETTINGS, indent=2) + "\n"); os.replace(tmp, p)
    return "batch settings written: 0.25 m mesh, averaged fields on, sign of life to Dropbox"


def launch():
    """The batch in its own session: closing the Terminal window or the Claude app does not reach it."""
    with open(ROOT / "batch.stdout.log", "a") as f:
        return subprocess.Popen(["caffeinate", "-i", str(PY), str(REPO / "studies/racecar/batch.py"), "--root", str(ROOT)], cwd=REPO / "studies/racecar",
                                stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)


def start_batch():
    nothing_running(); t0 = time.time(); beat = ROOT / "heartbeat.json"
    b = RUNNING["batch"] = launch(); RUNNING["since"] = t0
    say("batch started; waiting for its first case to reach the solver, about 10 minutes")
    while time.time() - t0 < START_LIMIT_S:
        time.sleep(2)
        if b.poll() is not None:
            why = (ROOT / "PAUSED").read_text().strip() if (ROOT / "PAUSED").exists() else (ROOT / "batch.stdout.log").read_text().strip()[-300:]
            raise Stop("the batch ended by itself: " + why)
        try: case = json.loads(beat.read_text())["case"] if beat.stat().st_mtime > t0 else None
        except (OSError, ValueError): case = None
        case = case or max((d.name for d in (ROOT / "runs").glob("[co][0-9][0-9][0-9]") if d.stat().st_mtime > t0), default=None)
        log = ROOT / "runs" / str(case) / "log.simpleFoam"
        n = re.findall(r"^Time = (\d+)", log.read_text(errors="replace"), re.M) if case and log.exists() else []
        if n: return f"BATCH RUNNING: {case} is solving, iteration {n[-1]}. You can close this window"
    raise Stop("the batch is running, but its first case was not solving after 30 minutes; it was left as it is")


def first_case():
    """Vishnu, 2026-12-26: if the batch's first case misses only the pressure residual, clear the pause and carry on. Any other miss
    leaves the batch paused. The check itself and the case's record stay as they are."""
    b, since = RUNNING["batch"], RUNNING["since"]
    while b.poll() is None:
        ends = [s.stat().st_mtime for s in DATA.glob("[co][0-9][0-9][0-9]/summary.json") if s.stat().st_mtime > since and summary(s.parent)]
        if ends and time.time() - min(ends) > SETTLED_S:
            say("BATCH RUNNING: its first case is finished and the batch goes on"); return 0
        time.sleep(WATCH_S)
    paused = ROOT / "PAUSED"; why = paused.read_text().strip() if paused.exists() else "it ended without a reason; see batch.stdout.log"
    m = re.fullmatch(RESIDUAL_ONLY, why)
    if not m: say(f"STOPPED after the start: {why}. The batch is not running."); return 1
    note = f"PAUSED cleared: {m[1]} missed only the pressure residual (Vishnu, 2026-12-26: carry on)"
    (HERE / "cleared-pause.txt").write_text(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')}  {why}\n{note}\n"); paused.unlink()
    with open(ROOT / "batch.log", "a") as f: f.write(time.strftime("# %Y-%m-%dT%H:%M:%SZ  ", time.gmtime()) + note + "\n")
    b = launch(); time.sleep(2 * WATCH_S)
    if b.poll() is not None: say("STOPPED after the start: the batch did not start again after its pause was cleared; see batch.stdout.log."); return 1
    say(f"BATCH RUNNING: {m[1]} missed only the pressure residual, so the pause was cleared and the batch goes on"); return 0


QUICK = (nothing_running, c179_not_worse, macos, mac_settings, dropbox, openfoam, disk, code_ready)
LONG = (base_car, code_to_main, tests, pilots_aside, settings, start_batch)
RUNNING = {}


def steps(which, first):
    for i, f in enumerate(which, first):
        try: say(f"ok {i:2d}/{len(QUICK) + len(LONG)}  {f()}")
        except Exception as e:  # noqa: BLE001 - anything unexpected is a stop too
            text = str(e) if isinstance(e, Stop) else f"{type(e).__name__}: {e}"
            tail = "" if f is start_batch or "already running" in text else ". The batch was not started"
            say(f"STOPPED at step {i}: {text}{tail}.")
            if f not in (nothing_running, dropbox) and f is not start_batch: sign("stopped before the batch started", f"step {i}")
            return 1
    return 0


def main():
    if "--night" in sys.argv:
        with open(HERE / "after-update.lock", "a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return steps(LONG, len(QUICK) + 1) or first_case()
    if held(HERE / "after-update.lock"): print("This script is already running. Its progress is in", LOG); return 1
    say("---- after-update.sh started, " + time.strftime("%d %B %Y"))
    if steps(QUICK, 1): return 1
    say("Quick checks passed. The rest goes on by itself, about 2.5 hours. You can close this window and go to bed; do not restart the Mac.")
    at = LOG.stat().st_size
    night = subprocess.Popen(["caffeinate", "-i", str(PY), str(HERE / "after_update.py"), "--night"], stdin=subprocess.DEVNULL,
                             stdout=open(HERE / "after-update-errors.txt", "a"), stderr=subprocess.STDOUT, start_new_session=True)
    try:
        while True:
            over = night.poll() is not None
            with open(LOG) as f: f.seek(at); new = f.read(); at = f.tell()
            if new: print(new, end="", flush=True)
            if "BATCH RUNNING" in new: return 0          # the first case is watched on, without this window
            if over: return night.returncode
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nThis window stopped following. The checks go on; see", LOG); return 0


if __name__ == "__main__":
    sys.exit(main())
