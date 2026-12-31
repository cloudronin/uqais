"""Runs a part file in another process that can read no file, open no connection and import only the modules listed here.

The process is told only what a step may see. This stops accidental peeking. It is no sandbox for hostile Python:
run only part files you trust.
"""
import base64
import json
import subprocess
import sys
import tempfile
import threading

from .engine import CannotRun

TIMEOUT = 60
_SERVER = r'''
import base64, json, os, sys
import numpy, scipy, sklearn
import scipy.stats, scipy.optimize, scipy.special, sklearn.ensemble, sklearn.linear_model, sklearn.model_selection
import sklearn.gaussian_process, sklearn.neural_network, sklearn.preprocessing
import collections, functools, io, itertools, math, pickle, random, statistics
OK = ("numpy", "scipy", "sklearn", "collections", "functools", "io", "itertools", "json", "math", "pickle", "random", "statistics")
modules = {k: v for k, v in sys.modules.items() if k.split(".")[0] in OK}
class CannotRun(Exception): pass
def numeric_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in modules: raise ImportError(name)
    return modules[name if fromlist else name.split(".")[0]]
NAMES = ("abs all any bool bytes dict divmod enumerate filter float frozenset getattr hasattr int isinstance len list map max min "
         "next object pow print range repr reversed round set slice sorted str sum super tuple type zip property staticmethod classmethod "
         "Exception ValueError KeyError IndexError ZeroDivisionError StopIteration True False None").split()
reply, sys.stdout = sys.stdout, sys.stderr
def guard(event, args):
    if event in ("open", "import", "sys._getframe") or event.startswith(("os.", "socket.", "subprocess.", "ctypes.")):
        raise PermissionError(event)
def serve(first):
    builtins = vars(__builtins__) if not isinstance(__builtins__, dict) else __builtins__
    scope = {"__name__": "part", "__builtins__": {k: builtins[k] for k in NAMES if k in builtins}}
    scope["__builtins__"].update(__import__=numeric_import, __build_class__=builtins["__build_class__"])
    scope.update(CannotRun=CannotRun, SETTINGS=first["settings"], FILES={k: base64.b64decode(v) for k, v in first["files"].items()})
    code = compile(first["source"], "<part>", "exec")
    sys.addaudithook(guard)
    def answer(f):
        try: out = dict(ok=f())
        except CannotRun as e: out = dict(cannot=str(e))
        except Exception as e: out = dict(error=type(e).__name__ + ": " + str(e)[:300])
        reply.write(json.dumps(out) + "\n"); reply.flush()
    def begin():
        exec(code, scope)
        return dict(has=[k for k, v in scope.items() if callable(v)], rounds=bool(scope.get("ROUNDS", False)),
                    promise=scope.get("PROMISE"), interface=scope.get("INTERFACE", None))
    answer(begin)
    while True:
        line = sys.stdin.readline()
        if not line: os._exit(0)
        ask = json.loads(line)
        if ask["call"] == "end": return
        answer(lambda: scope[ask["call"]](*ask["args"]))
while True:
    line = sys.stdin.readline()
    if not line: break
    first = json.loads(line)
    if not hasattr(os, "fork"):
        serve(first); break
    pid = os.fork()                 # a fresh copy for each run: nothing learned in one run is left for the next
    if pid == 0:
        serve(first); os._exit(0)
    os.waitpid(pid, 0)
    reply.write("{}\n"); reply.flush()
'''
_idle = []


class Server:
    def __init__(self):
        self.cwd = tempfile.TemporaryDirectory()
        self.p = subprocess.Popen([sys.executable, "-I", "-B", "-c", _SERVER], cwd=self.cwd.name, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                  env={"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", **windows()})

    def ask(self, message, timeout=TIMEOUT):
        late = threading.Timer(timeout, self.p.kill)
        late.start()
        try:
            self.p.stdin.write(json.dumps(message, allow_nan=False) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        except BrokenPipeError:
            line = ""
        finally:
            late.cancel()
        if not line:
            raise ValueError(f"a part stopped, or took longer than {timeout} seconds")
        return json.loads(line)

    def stop(self):
        self.p.kill()
        self.p.wait()
        self.p.stdin.close()
        self.p.stdout.close()
        self.cwd.cleanup()


def windows():
    """Python does not start on Windows without this."""
    import os
    return {"SYSTEMROOT": os.environ["SYSTEMROOT"]} if "SYSTEMROOT" in os.environ else {}


class Remote:
    """A part file as a part object."""

    def __init__(self, part, settings):
        if sys.platform != "linux":
            raise ValueError("Part files require Linux. Use a built-in or installed Python part on this platform.")
        self.server, self.name = _idle.pop() if _idle else Server(), part.path.name
        about = self.call(dict(source=part.source.decode(), settings=settings,
                               files={k: base64.b64encode(v[1]).decode() for k, v in part.files.items()}))
        self.rounds, self.promise = about["rounds"], about["promise"]
        if about["interface"] is not None:
            self.interface = about["interface"]
        for name in ("group", "score", "regions", "learn_checks", "proof_checks", "prove", "fewest", "act"):
            if name in about["has"]:
                setattr(self, name, lambda *args, _n=name: self.call(dict(call=_n, args=args)))

    def call(self, message):
        try:
            out = self.server.ask(message)
        except ValueError:
            self.close(broken=True)
            raise
        if "cannot" in out:
            raise CannotRun(out["cannot"])
        if "error" in out:
            raise ValueError(f"{self.name}: {out['error']}")
        return out["ok"]

    def close(self, broken=False):
        server, self.server = self.server, None
        if server is None:
            return
        try:
            if broken or "error" in server.ask(dict(call="end"), 10):
                raise ValueError
            _idle.append(server)
        except ValueError:
            server.stop()


def stop_all():
    while _idle:
        _idle.pop().stop()


import atexit  # noqa: E402
atexit.register(stop_all)
