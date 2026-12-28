"""Checks of the UQAIS v0.12 candidate code, methods/fix3.py, on made-up numbers. No real case is read.

    python check_v012.py        about a minute, 4 processes

fix3.py runs as saved, byte for byte. It imports a module called `examples`; here that is a small stand-in that serves
made-up cases whose true error rates are known. 150 independent draws of build and certifying cases per run.

1. The file is the frozen one (SHA-256).
2. The fewest clean certifying cases a cell needs, for one to four cells tried.
3. The promise: some trusted region is truly over 10% wrong in at most 5% of draws.
4. Cells with too few certifying cases trust nothing."""
import contextlib
import hashlib
import io
import runpy
import sys
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

FIX3 = Path(__file__).resolve().parent / "methods/fix3.py"
SHA = "3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c"
DRAWS, BUILD, CERT, TEST = 150, 210, 390, 24000


def made_up(seed, cells, cert):
    """Three cells or more: cell 0 is 12% wrong whatever the inputs, cell 1 is 2%, cell 2 is 2% on one side of x0 and 30% on the
    other, and so on in turn. One cell: 11% wrong everywhere, so any trust in it is a broken promise."""
    r = np.random.default_rng(seed); n = DRAWS * (BUILD + cert) + TEST
    X = r.uniform(size=(n, 4)); cell = r.integers(0, cells, n)
    p = np.choose(cell % 3, [np.full(n, .12), np.full(n, .02), np.where(X[:, 0] < .5, .02, .30)])
    if cells == 1:
        p = np.full(n, .11)
    err = np.where(r.uniform(size=n) < p, r.uniform(1, 2, n), r.uniform(0, 1, n))         # tolerance is 1
    cuts = []
    for c in range(DRAWS):
        a = c * (BUILD + cert); i = np.arange(a, a + BUILD + cert)
        cuts.append((i[:BUILD], i[BUILD:BUILD + cert * 8 // 13], i[BUILD + cert * 8 // 13:]))
    return dict(rows=[dict(cell=(int(z),)) for z in cell], err=err, X=X, groups=np.array([f"cell {z}" for z in cell]), cuts=cuts,
                test=np.arange(n - TEST, n))


def one(args):
    seed, cells, cert = args
    sys.modules["examples"] = types.SimpleNamespace(small=lambda n, _: made_up(seed, cells, cert))
    argv, sys.argv = sys.argv, ["fix3.py", "made-up", "1"]
    with contextlib.redirect_stdout(io.StringIO()) as out:
        space = runpy.run_path(str(FIX3))
    sys.argv = argv
    return space["under"], float(np.mean(space["sent"])), out.getvalue(), [space["lim"](m, k) for k in range(1, 5) for m in range(20, 60)]


if __name__ == "__main__":
    assert hashlib.sha256(FIX3.read_bytes()).hexdigest() == SHA, "methods/fix3.py is not the frozen file"
    jobs = [(0, 1, CERT), (1, 1, CERT), (2, 3, CERT), (9, 12, 120)]
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(one, jobs))
    L = np.array(res[0][3]).reshape(4, 40)
    need = [int(20 + np.argmax(row >= 0)) for row in L]
    print("clean certifying cases needed, 1 to 4 cells:", need); assert need == [29, 36, 39, 42]
    print(res[2][2])
    for name, part in (("one cell, 11% wrong everywhere", res[:2]), ("three cells", res[2:3])):
        bad, n = sum(r[0] for r in part), DRAWS * len(part)
        print(f"{name}: draws with a trusted cell truly over 10% wrong: {bad} of {n} (allowed {.05 * n:.1f})"); assert bad <= .05 * n
    print(f"twelve cells of about 10 certifying cases each: {100 * res[3][1]:.1f}% sent"); assert res[3][1] == 1.0
    print("all checks passed")
