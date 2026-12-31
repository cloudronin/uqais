"""Local per-design solvers. Only execute trusted programs and cases.
No shell interpolation. An external solver is not sandboxed.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time


def _hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _case(root):
    if not root.is_dir() or not (root/"Allrun").is_file() or not os.access(root/"Allrun", os.X_OK):
        raise ValueError("expected a clean base case with executable Allrun")
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or path.name == "postProcessing" or not (path.is_file() or path.is_dir()):
            raise ValueError("linked, special or stale case content")
        if path.is_file():
            files[str(path.relative_to(root))] = _hash(path)
    return files


def _path(value):
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError("use an absolute local path")
    return Path(value).resolve(strict=True)


def _relative(name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError("expected a relative path inside the case")
    return name


def _inputs(argv, columns):
    for arg in argv:
        if not isinstance(arg, str) or "\0" in arg:
            raise ValueError("argv must contain strings")
        if "{" in arg or "}" in arg:
            if not re.fullmatch(r"\{x_[A-Za-z0-9_]+\}", arg) or arg[1:-1] not in columns:
                raise ValueError("only whole numeric {x_column} arguments are supported")


def prepare(solver, columns):
    """Resolve and pin without executing the solver or creating its work directory."""
    if isinstance(solver, dict):
        cfg = dict(solver)
    elif solver in ("step", None):
        cfg = {"kind": "step"}
    else:
        cfg = json.loads(Path(solver).read_text(encoding="utf8"))
    if not isinstance(cfg, dict):
        raise ValueError("solver JSON must be an object")
    kind = cfg.get("kind")
    timeout = cfg.setdefault("timeout", 60)
    if type(timeout) not in (float, int) or not 0 < timeout <= 86400:
        raise ValueError("timeout must be in (0, 86400] seconds")
    keys = set(cfg) - {"kind", "timeout"}
    if kind == "step" and not keys:
        from . import stepflow
        missing = sorted(set(stepflow.INPUTS)-set(columns))
        cfg.update(missing=missing, units="mm", source=_hash(Path(stepflow.__file__)),
                   description="Teaching solver only, not a replacement for OpenFOAM.")
    elif kind == "command" and keys == {"argv", "cwd", "parser"}:
        argv = cfg["argv"]
        if not isinstance(argv, list) or not argv or cfg["parser"] not in ("json", "number"):
            raise ValueError("expected argv list and json or number parser")
        _inputs(argv, columns)
        binary, cwd = _path(argv[0]), _path(cfg["cwd"])
        if not binary.is_file() or not os.access(binary, os.X_OK) or not cwd.is_dir():
            raise ValueError("expected executable and working directory")
        cfg.update(argv=[str(binary), *argv[1:]], cwd=str(cwd), executable_hash=_hash(binary))
    elif kind == "openfoam" and keys == {"base", "parameters", "output", "scalar"}:
        if not sys.platform.startswith("linux"):
            raise ValueError("OpenFOAM adapter tested on Linux only")
        root = _path(cfg["base"])
        cfg.update(base=str(root), files=_case(root), argv=["./Allrun"])
        _relative(cfg["output"])
        if not isinstance(cfg["scalar"], str) or len(cfg["scalar"].split()) != 1:
            raise ValueError("expected one postProcessing scalar name")
        params = cfg["parameters"]
        if not isinstance(params, dict) or not params:
            raise ValueError("declare parameter columns and template paths")
        for key, name in params.items():
            _inputs(["{"+key+"}"], columns)
            if _relative(name) not in cfg["files"] or not name.startswith(("0/", "system/", "constant/")):
                raise ValueError("expected a template in 0, system or constant")
            if "@"+key+"@" not in (root/name).read_text():
                raise ValueError(f"missing @{key}@ in {name}")
    else:
        raise ValueError("expected step, command or openfoam with exactly its declared fields")
    cfg["adapter_hash"] = _hash(Path(__file__))
    return cfg


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected one finite scalar")
    return float(value)


def _foam(folder, cfg, log):
    # simpleFoam residualControl termination is distinct from reaching endTime.
    times = re.findall(r"^Time = (\S+)\s*$", log, re.M)
    matched = re.search(r"^SIMPLE solution converged in \d+ iterations\s*$", log, re.M)
    if not times or not matched or not re.search(r"^End\s*$", log[matched.end():], re.M):
        raise ValueError("no SIMPLE convergence and clean end")
    banner = "trapFpe: Floating point exception trapping enabled (FOAM_SIGFPE)."
    failed = any(line != banner and re.search(r"FOAM FATAL|Floating point exception", line)
                 for line in log.splitlines())
    if failed or re.search(r"^Time = ", log[matched.end():], re.M):
        raise ValueError("unexpected output after convergence")
    target = folder/"postProcessing"/cfg["output"]
    if not target.resolve().is_relative_to(folder.resolve()) or not target.is_file():
        raise ValueError("missing postProcessing file in fresh case")
    lines = [s.strip() for s in target.read_text().splitlines() if s.strip()]
    header = [s[1:].split() for s in lines if s.startswith("#") and s[1:].split()[:1] == ["Time"]]
    values = [s.split() for s in lines if not s.startswith("#")]
    name = cfg["scalar"]
    if len(header) != 1 or header[0].count(name) != 1 or name == "Time" or not values:
        raise ValueError("missing or ambiguous scalar header or data")
    last = values[-1]
    if len(last) != len(header[0]) or _number(float(last[0])) != _number(float(times[-1])):
        raise ValueError("postProcessing did not reach the final solver time")
    return _number(float(last[header[0].index(name)]))


def _process(argv, cwd, seconds, receipt):
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        allowed = {"PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "LD_LIBRARY_PATH", "OMP_NUM_THREADS",
                   "OPENBLAS_NUM_THREADS", "SYSTEMROOT", "WINDIR"}
        env = {k: v for k, v in os.environ.items() if k in allowed or k.startswith(("FOAM_", "WM_"))}
        with subprocess.Popen(argv, cwd=cwd, env=env, shell=False, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                              start_new_session=os.name == "posix") as proc:
            try:
                receipt["exit"] = proc.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    proc.kill()
                proc.wait()
                raise ValueError("solver timeout") from None
        for name, stream in (("stdout", out), ("stderr", err)):
            stream.seek(0)
            receipt[name+"_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        if proc.returncode:
            raise ValueError(f"solver exited {proc.returncode}")
        out.seek(0)
        raw = out.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError("solver output too large")
        return raw.decode()


def solve(cfg, row):
    """Return a finite value or a charged failure, with no raw command output in the log."""
    started = time.monotonic()
    kind = cfg["kind"]
    receipt = dict(kind=kind)
    try:
        if cfg["adapter_hash"] != _hash(Path(__file__)):
            raise ValueError("adapter changed")
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            if kind == "step":
                from . import stepflow
                if cfg["source"] != _hash(Path(stepflow.__file__)):
                    raise ValueError("teaching solver changed")
                argv = [sys.executable, "-I", "-m", "uqais.solvers", *(str(row[k]) for k in stepflow.INPUTS)]
            elif kind == "command":
                cwd = Path(cfg["cwd"])
                argv = [str(row[a[1:-1]]) if a.startswith("{") else a for a in cfg["argv"]]
                if _hash(Path(argv[0])) != cfg["executable_hash"]:
                    raise ValueError("command executable changed")
            else:
                base = Path(cfg["base"])
                if _case(base) != cfg["files"]:
                    raise ValueError("base case changed")
                cwd = shutil.copytree(base, cwd/"case", symlinks=True)
                if _case(cwd) != cfg["files"]:
                    raise ValueError("case copy differs")
                for key, name in cfg["parameters"].items():
                    p = cwd/name
                    p.write_text(p.read_text().replace("@"+key+"@", str(row[key])))
                argv = cfg["argv"]
            text = _process(argv, cwd, cfg["timeout"], receipt)
            if kind == "openfoam":
                value = _foam(cwd, cfg, text)
            elif cfg.get("parser") == "json":
                result = json.loads(text)
                if not isinstance(result, dict) or result.get("converged") is not True:
                    raise ValueError("solver did not confirm convergence")
                value = _number(result.get("value"))
            else:
                value = _number(float(text.strip()))
            receipt["status"] = "ok"
    except (ValueError, OSError, OverflowError, RuntimeError) as e:
        receipt.update(status="failed", reason=str(e)[:256])
        value = None
    receipt["seconds"] = time.monotonic()-started
    return value, receipt


if __name__ == "__main__":
    from .stepflow import solve as step
    print(step(*map(float, sys.argv[1:])))
