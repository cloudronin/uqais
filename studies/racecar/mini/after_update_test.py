# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Does after-update.sh stop where it should, and start the batch only when all is well? A stand-in Mac folder in a temporary place: the repository's own
batch.py, run_case.py and preflight.py from main, the real mesh logs of the 0.25 m base car, a stand-in solver and stand-in Mac answers.
    python after_update_test.py <folder with the 0.25 m base car's logs, unpacked from its logs.tar.gz> [case names]     (about 2 minutes for all)
No OpenFOAM is started, nothing under the real dataset/ or runs/ is touched, only this test's own processes are stopped."""
import json, os, pty, re, shutil, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
REAL = Path("/Users/vishnu/racecar"); SRC = REAL / "mini-28-days"; LOGS = Path(sys.argv[1]); MAIN = re.search(r'COMMIT = "(\w+)"', (SRC / "after_update.py").read_text())[1]
sh = lambda *c, **k: subprocess.run([str(x) for x in c], check=True, capture_output=True, text=True, **k).stdout.strip()
STUBS = {
 "sw_vers": 'cat "$FAKE/macos"', "caffeinate": 'shift; exec "$@"', "osascript": "exit 0",
 "pgrep": 'case "$*" in *Dropbox*) [ -e "$FAKE/dropbox_on" ];; *) [ -e "$FAKE/solver_on" ] && echo "123 simpleFoam";; esac',
 "openfoam": '''case "$2" in
 *-help*) [ ! -e "$FAKE/foam_broken" ] || { echo "cannot open volume" >&2; exit 1; }; exit 0;;
 *Allrun*mesh*|*mesh*) cp "$FAKE"/logs/log.snappyHexMesh "$FAKE"/logs/log.checkMesh .; echo "0 mesh_end" >> stages.txt; exit 0;;
 *) echo "0 solve_start" >> stages.txt; i=0; while [ $i -lt 400 ]; do i=$((i+1)); echo "Time = $i" >> log.simpleFoam; sleep 0.5; done; exit 1;; esac''',
}
SHIM = '''"""The real batch.py with a stand-in run_case: the first case ends after 3 s with the misses named in $FAKE/misses, the next ones go on."""
import json, os, sys, time
import batch_real as B
FAKE = os.environ["FAKE"]
def run_case(cid, params, h0, runs, data, **k):
    (runs / cid).mkdir(parents=True); (runs / cid / "log.simpleFoam").write_text("Time = 1\\n"); time.sleep(3 if cid == "c215" else 400)
    s = json.load(open(FAKE + "/c215_h025.json")); s.update(case_id=cid, field_avg_start=1001)
    for m in open(FAKE + "/misses").read().split(): s["checks"].update({m: False, "all_pass": False})
    (data / cid).mkdir(parents=True); (data / cid / "summary.json").write_text(json.dumps(s)); return s
B.notify = lambda m: None
sys.exit(B.main(run_case=run_case, preflight=lambda p, h: {"reject": [], "warn": [], "values": {}}))
'''
def repo(d, shim=False):
    d.mkdir(); sh("git", "init", "-q", "-b", "main", d); ids = []
    for n, c in enumerate(("e429415", MAIN)):
        shutil.rmtree(d / "studies", ignore_errors=True)
        a = subprocess.Popen(["git", "-C", REAL / "uqais", "archive", c, "studies/racecar"], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", d], stdin=a.stdout, check=True)
        (d / "tests").mkdir(exist_ok=True); (d / "tests/test_racecar_script.py").write_text(
            "import os, unittest\n" + "".join(f"class {k}(unittest.TestCase):\n    def test_a(self): pass\n    def test_b(self): assert not os.path.exists(os.environ['FAKE'] + '/bad_{k}')\n" for k in ("One", "Two", "Three", "Four"))
            + "@unittest.skip('x')\nclass Five(unittest.TestCase):\n    def test_a(self): pass\n")
        if shim: (d / "studies/racecar/batch.py").rename(d / "studies/racecar/batch_real.py"); (d / "studies/racecar/batch.py").write_text(SHIM)
        sh("git", "-C", d, "add", "-A"); sh("git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", str(n)); ids.append(sh("git", "-C", d, "rev-parse", "HEAD"))
    sh("git", "-C", d, "reset", "-q", "--hard", ids[0]); return ids
def world(tmp, name, base, ids):
    r = tmp / name; r.mkdir(); H = r / "mini-28-days"; H.mkdir(); F = r / "fake"; F.mkdir(); (F / "bin").mkdir(); (r / ".venv").symlink_to(REAL / ".venv")
    shutil.copytree(base, r / "uqais", symlinks=True); shutil.copytree(LOGS, F / "logs"); (r / "runs").mkdir(); (r / "Dropbox").mkdir()
    for k, v in STUBS.items(): (F / "bin" / k).write_text("#!/bin/sh\n" + v + "\n"); (F / "bin" / k).chmod(0o755)
    (F / "macos").write_text("15.8.5\n"); (F / "dropbox_on").touch()
    for f in ("after-update.sh", "send-heartbeat.sh"): shutil.copy2(SRC / f, H / f)
    (H / "after_update.py").write_text((SRC / "after_update.py").read_text().replace(MAIN, ids[1]).replace("WATCH_S, SETTLED_S = 30, 900", "WATCH_S, SETTLED_S = 1, 4"))
    (H / "settings-28-days.sh").write_text('[ -e "$FAKE/settings_off" ] && echo "x <- would change"; exit 0\n')
    (H / "after_update_check.py").write_text('import os,sys\nprint("stand-in check", sys.argv[1:]); sys.exit(1 if os.path.exists(os.environ["FAKE"]+"/car_differs") else 0)\n')
    for c in ("c215", "c099", "c179"):
        for a, b in ((c, c), ("mesh-pairs/c215_h025", f"mesh-pairs/{c}_h025")):       # c179's own 0.25 m result does not exist yet: c215's stands in
            d = r / "dataset" / b; d.mkdir(parents=True); shutil.copy2(REAL / "dataset" / a / "summary.json", d)
    return r
def env(r): return {**os.environ, "PATH": f"{r}/fake/bin:{os.environ['PATH']}", "FAKE": f"{r}/fake", "HEARTBEAT_TO": f"{r}/Dropbox/uqais-heartbeat"}
def go(r): return subprocess.run(["bash", r / "mini-28-days/after-update.sh"], env=env(r), capture_output=True, text=True, timeout=240, stdin=subprocess.DEVNULL)
def batch_pids(r): return subprocess.run(["/usr/bin/pgrep", "-f", f"{r}/uqais/studies/racecar/batch.py"], capture_output=True, text=True).stdout.split()
def stops(r): return [l for l in (r / "mini-28-days/after-update-log.txt").read_text().splitlines() if "STOPPED" in l]
def edit(p, f): s = json.loads(p.read_text()); f(s); p.write_text(json.dumps(s))
def bad(name, setup, want):
    def t(tmp, base, ids):
        r = world(tmp, name, base, ids); setup(r); p = go(r); s = stops(r)
        return p.returncode == 1 and len(s) == 1 and want in s[0] and not batch_pids(r) and not (r / "batch.log").exists(), s[0][10:] if s else p.stdout[-300:] + p.stderr[-300:]
    t.__name__ = name; return t
touch = lambda f: (lambda r: (r / "fake" / f).touch())
def dirty(r): (r / "uqais/studies/racecar/batch.py").write_text("x")
CASES = [
 bad("solver_running", touch("solver_on"), "a solver is still running"),
 bad("c179_worse", lambda r: edit(r / "dataset/mesh-pairs/c179_h025/summary.json", lambda s: s["checks"].update(CDA_in_band=False)), "c179 got worse at 0.25 m (CDA_in_band)"),
 bad("c179_average_worse", lambda r: edit(r / "dataset/mesh-pairs/c179_h025/summary.json", lambda s: s["average"].update(passes=False)), "c179 got worse at 0.25 m (average_rule)"),
 bad("c179_missing", lambda r: shutil.rmtree(r / "dataset/mesh-pairs/c179_h025"), "c179 has no finished 0.25 m result"),
 bad("not_updated", lambda r: (r / "fake/macos").write_text("15.5\n"), "macOS is still 15.5"),
 bad("settings_off", touch("settings_off"), "1 Mac setting(s)"),
 bad("dropbox_off", lambda r: (r / "fake/dropbox_on").unlink(), "Dropbox is not running"),
 bad("openfoam_broken", touch("foam_broken"), "OpenFOAM does not start: cannot open volume"),
 bad("code_changed", dirty, "changes that are not committed"),
 bad("paused_file", lambda r: (r / "PAUSED").write_text("some reason\n"), "a PAUSED file is there: some reason"),
 bad("car_differs", touch("car_differs"), "does not give the same numbers after the update"),
 bad("test_fails", touch("bad_Two"), "7 of 9 passed; failed: test_b"),
 bad("other_config", lambda r: (r / "batch-config.json").write_text('{"h0": 0.32}'), "already there with other settings"),
]
def good(tmp, base, ids):
    """All well, started in a real terminal window (a pty) that is closed during the long part."""
    r = world(tmp, "good", base, ids); pid, fd = pty.fork()
    if pid == 0: os.execve("/bin/bash", ["bash", str(r / "mini-28-days/after-update.sh")], env(r))
    out = b""; t0 = time.time()
    while b"race car tests:" not in out and time.time() - t0 < 120: out += os.read(fd, 4096)
    os.close(fd); os.waitpid(pid, 0)                                  # the window closes: hang-up to everything in it
    log = r / "mini-28-days/after-update-log.txt"
    while "BATCH RUNNING" not in log.read_text() and "STOPPED" not in log.read_text() and time.time() - t0 < 200: time.sleep(1)
    last = log.read_text().strip().splitlines()[-1]; time.sleep(3); hb = r / "Dropbox/uqais-heartbeat/heartbeat.json"
    cfg = json.loads((r / "batch-config.json").read_text()); beat = json.loads(hb.read_text()); gate = json.dumps((r / "batch.log").read_text() if (r / "batch.log").exists() else "")
    again = go(r).stdout.strip().splitlines()[-1]                     # run a second time while the batch runs
    ok = {"says running": "BATCH RUNNING: c215 is solving" in last, "batch alive after the window closed": bool(batch_pids(r)), "0.25 m, averaged fields": cfg["h0"] == .25 and cfg["avg_fields"] is True,
          "case built at 0.25 m": "fieldAverage" in (r / "runs/c215/system/controlDict").read_text(), "not paused": not (r / "PAUSED").exists(),
          "pilots moved, none lost": sorted(p.name for p in (r / "dataset/pilot-h032").iterdir()) == ["c099", "c179", "c215"], "sign of life in the folder is the batch's": beat["state"] == "running" and beat["cases_planned"] == 280,
          "code at main": sh("git", "-C", r / "uqais", "rev-parse", "HEAD") == ids[1], "second start refused": "already running" in again}
    return all(ok.values()), f"{last[10:]} | " + ("all: " + "; ".join(ok) if all(ok.values()) else "FAILED: " + "; ".join(k for k, v in ok.items() if not v) + " | " + str(beat) + gate + again)
def first(name, misses, want, runs_on):
    """The batch's first case ends with these misses. Does the batch go on, or stay paused?"""
    def t(tmp, base, ids):
        r = world(tmp, name, tmp / "shim", ids["shim"]); (r / "fake/misses").write_text(misses)
        shutil.copy2(REAL / "dataset/mesh-pairs/c215_h025/summary.json", r / "fake/c215_h025.json"); go(r); log = r / "mini-28-days/after-update-log.txt"; t0 = time.time()
        while time.time() - t0 < 60 and len([l for l in log.read_text().splitlines() if "BATCH RUNNING" in l or "STOPPED" in l]) < 2: time.sleep(0.5)
        last = log.read_text().strip().splitlines()[-1]; paused = (r / "PAUSED").exists(); text = (r / "batch.log").read_text()
        kept = json.loads((r / "dataset/c215/summary.json").read_text())["checks"]
        ok = (want in last, bool(batch_pids(r)) == runs_on, paused != runs_on, (r / "runs/c099").exists() == runs_on, all(kept[m] is False for m in misses.split()), ("PAUSED cleared" in text) == (misses == "converged_p_residual" or "CLA" in misses))
        return all(ok), f"{last[10:]} | batch running: {bool(batch_pids(r))}; PAUSED file: {paused}" + ("" if all(ok) else f" {ok} {text[-600:]}")
    t.__name__ = name; return t
CASES += [
 first("first_case_passes", "", "its first case is finished and the batch goes on", True),
 first("first_case_misses_residual", "converged_p_residual", "c215 missed only the pressure residual, so the pause was cleared", True),
 first("first_case_misses_residual_and_band", "converged_p_residual CLA_in_band", "so the pause was cleared", True),     # the band miss is excused in the repository
 first("first_case_misses_more", "converged_p_residual CDA_in_band", "STOPPED after the start: first case c215 failed its sanity checks (converged_p_residual, CDA_in_band)", False),
 first("first_case_misses_other", "converged_forces", "STOPPED after the start: first case c215 failed its sanity checks (converged_forces)", False),
]
def main():
    tmp = Path(tempfile.mkdtemp(prefix="after_update_test_")).resolve(); rc = 0
    try:
        a = repo(tmp / "base"); ids = type("Ids", (list,), {"__getitem__": lambda s, k: s.shim if k == "shim" else list.__getitem__(s, k)})(a); ids.shim = repo(tmp / "shim", shim=True)
        with ThreadPoolExecutor(2) as ex:                             # two at a time: a real case is solving on this Mac
            for t, f in [(t, ex.submit(t, tmp, tmp / "base", ids)) for t in [good, *CASES] if not sys.argv[2:] or t.__name__ in sys.argv[2:]]:
                try: ok, detail = f.result()
                except Exception as e: ok, detail = False, f"{type(e).__name__}: {e}"
                rc |= not ok; print("PASS" if ok else "FAIL", t.__name__, "|", detail, flush=True)
    finally:
        subprocess.run(["pkill", "-9", "-f", str(tmp)]); time.sleep(1); shutil.rmtree(tmp, ignore_errors=True)
    return rc
sys.exit(main())
