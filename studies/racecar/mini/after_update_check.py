# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Does the base car give the same numbers after the macOS update? The rule is in CHECK-RULE.md, written before any run.
    python after_update_check.py before    before the update: mesh and the first 60 iterations (about 10 min)
    python after_update_check.py after     after the update: the whole base car run, 2500 iterations (about 2.2 h)
    python after_update_check.py compare before|after    read a finished run again
Every run uses the repository's run_case unchanged and is compared with the stored base car, dataset/h05l (8 Dec 2026)."""
import gzip, io, json, math, re, subprocess, sys, tarfile
from pathlib import Path
sys.path.insert(0, "/Users/vishnu/racecar/uqais/studies/racecar")
import numpy as np

ROOT = Path("/Users/vishnu/racecar"); REF = ROOT / "dataset/h05l"; DATA = ROOT / "dataset/update-check"
RUNS = {"before": ("upd_before", 60, None), "after": ("upd_after", 2500, 1500)}    # name, iterations, field averages from (as h05l)


def load(d):
    s = json.loads((d / "summary.json").read_text())
    rows = gzip.open(d / "forces.csv.gz", "rt").read().splitlines()[1:]
    with tarfile.open(d / "logs.tar.gz") as t:
        log = {n: t.extractfile(n).read().decode(errors="replace") for n in ("log.checkMesh", "log.simpleFoam")}
    mesh = [re.sub(r"\s+", " ", ln).strip() for ln in log["log.checkMesh"].splitlines()
            if re.search(r"^\s*(points|faces|internal faces|cells):|Max skewness|Mesh non-orthogonality|Max aspect ratio|Min volume", ln)]
    res = re.findall(r"Solving for (\w+), Initial residual = (\S+), Final residual = (\S+)", log["log.simpleFoam"])
    return s, rows, mesh, res


def compare(new_dir, ref_dir=REF):
    """Returns one of IDENTICAL, MATCHES, DOES NOT MATCH, or TOO SHORT TO JUDGE, and prints the reasons."""
    from cfd.average import judge
    (a, ra, ma, sa), (b, rb, mb, sb) = load(ref_dir), load(new_dir)
    n = min(len(ra), len(rb))
    first = next((i + 1 for i in range(n) if ra[i] != rb[i]), None)
    k = min(len(sa), len(sb)); firstres = next((i for i in range(k) if sa[i] != sb[i]), None)
    geo, mesh = a["geometry_sha256"] == b["geometry_sha256"], bool(ma) and ma == mb
    print(f"compared with {ref_dir.name}: {a['machine']} -> {b['machine']}")
    print(f"  car's surfaces     {'identical' if geo else 'DIFFERENT'}")
    print(f"  mesh               {'identical figures' if mesh else 'different'}: {a['cells']:,} and {b['cells']:,} cells")
    print(f"  forces, {n} iterations   {'identical, every saved digit' if first is None else f'first differ at iteration {first}'}")
    print(f"  solver residuals   {'identical' if firstres is None else f'first differ at solve {firstres + 1} of {k}'}")
    print(f"  seconds per iteration   {a.get('solve_s_per_iter')} -> {b.get('solve_s_per_iter')} (information only)")
    if not geo:
        print("DOES NOT MATCH: the car itself changed, before any CFD"); return "DOES NOT MATCH"
    if mesh and first is None and firstres is None:
        print(f"IDENTICAL over the {n} iterations compared"); return "IDENTICAL"
    if n < 2500:
        print("TOO SHORT TO JUDGE by the average; the numbers are not identical"); return "TOO SHORT TO JUDGE"
    from scipy.stats import t
    num = lambda rows: np.array([[float(x) for x in r.split(",")[:4]] for r in rows[:n]])
    ja, jb = (judge(x[:, 0], x[:, 1:4], 50.0) for x in (num(ra), num(rb))); ok = True
    for key in ("downforce", "drag"):
        d = jb[key]["mean_N"] - ja[key]["mean_N"]
        lim = float(t.ppf(0.975, 2 * (ja["blocks"] - 1))) * math.hypot(ja[key]["se_N"], jb[key]["se_N"])
        ok &= abs(d) <= lim
        print(f"  average {key:9s}  {ja[key]['mean_N']:.1f} -> {jb[key]['mean_N']:.1f} N, change {d:+.1f} N, error bar {lim:.1f} N: {'inside' if abs(d) <= lim else 'OUTSIDE'}")
    v = "MATCHES" if ok else "DOES NOT MATCH"
    print(f"{v}: {'both averages agree within the error bar' if ok else 'hold the batch'}"); return v


def run(which):
    from carscript.dims import NOMINAL
    from cfd import case as C, run_case as rc
    busy = subprocess.run(["pgrep", "-lx", "blockMesh|surfaceFeatureExtract|decomposePar|snappyHexMesh|checkMesh|potentialFoam|simpleFoam"], capture_output=True, text=True).stdout.split()   # exact names: reading a log does not count
    if busy or (ROOT / "batch.lock").exists():
        print("another run is active; not starting"); return 3
    if rc.disk_free_gb(ROOT) < 15:
        print("under 15 GB free; not starting"); return 4
    name, iters, C.FIELD_AVG_START = RUNS[which]
    s = rc.run_case(name, dict(NOMINAL), 0.32, ROOT / "runs", DATA, end_iter=iters, mem_limit_mb=6500)
    if not s.get("kept_files_verified"):
        print("the run did not finish:", s.get("rejected_at") or s.get("error_tail", "")[-600:]); print("DOES NOT MATCH: hold the batch"); return 5
    return {"IDENTICAL": 0, "MATCHES": 0}.get(compare(DATA / name), 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1 and a[0] in RUNS: sys.exit(run(a[0]))
    if len(a) == 2 and a[0] == "compare" and a[1] in RUNS: sys.exit({"IDENTICAL": 0, "MATCHES": 0}.get(compare(DATA / RUNS[a[1]][0]), 1))
    print(__doc__); sys.exit(2)
