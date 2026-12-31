"""Run trusted numeric plugin source in a fresh interpreter per call."""
import json
import subprocess
import sys
import tempfile

from .pack import digest, encode

# No path, credentials, module search directory or caller stack is forwarded.
# This reduces accidental leakage. It is not a security sandbox for hostile Python.
_WORKER = """
import json, sys
import numpy, scipy, sklearn
import scipy.stats, sklearn.ensemble, sklearn.linear_model, sklearn.gaussian_process, sklearn.neural_network
modules = {k: v for k, v in sys.modules.items() if k.split(".")[0] in ("numpy","scipy","sklearn")}
def numeric_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in modules:
        raise ImportError(name)
    return modules[name if fromlist else name.split(".")[0]]
source, operation, args = json.load(sys.stdin)
scope = {"__builtins__": {k: vars(__builtins__)[k] for k in (
    "abs", "all", "any", "bool", "dict", "enumerate", "float", "int", "len",
    "list", "max", "min", "range", "round", "set", "sorted", "str", "sum",
    "tuple", "zip")}}
scope["__builtins__"]["__import__"] = numeric_import
code = compile(source, "<router>", "exec")
def guard(event, args):
    if event in ("open", "import", "sys._getframe") or event.startswith(("os.", "socket.", "subprocess.")):
        raise PermissionError(event)
sys.addaudithook(guard)
exec(code, scope)
if operation == "request_checks":
    output = scope[operation](*args)
else:
    build, bound, inputs = args
    output = scope["decide"](scope["fit"](build, bound), inputs)
print(json.dumps(output, allow_nan=False))
"""


class Router:
    def __init__(self, path, expected, timeout=10):
        self.timeout = timeout
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing or linked plugin")
        raw = path.read_bytes()
        if digest(raw) != expected:
            raise ValueError("plugin source hash mismatch")
        self.source = raw.decode()

    def call(self, operation, *args):
        with tempfile.TemporaryDirectory() as cwd:
            try:
                proc = subprocess.run([sys.executable, "-I", "-B", "-c", _WORKER],
                                      cwd=cwd, env={"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}, capture_output=True, timeout=self.timeout,
                                      input=encode([self.source, operation, args]))
            except subprocess.TimeoutExpired as exc:
                raise ValueError("plugin timed out") from exc
        if proc.returncode:
            raise ValueError(f"plugin failed during {operation}, check API and permitted builtins")
        return json.loads(proc.stdout)
