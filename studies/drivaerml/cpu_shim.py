"""Run an unmodified DoMINO script on a machine with no NVIDIA GPU. For the $0 dry run only.

    python studies/drivaerml/cpu_shim.py <domino-src>/train.py [hydra overrides ...]

PhysicsNeMo v2.3.0's DoMINO train.py calls NVIDIA's GPU monitoring library (NVML) when it is
imported and again in main(), to log GPU memory. On a machine without an NVIDIA driver those calls
fail before any training starts. This file swaps the three NVML calls for stand-ins that report
0 bytes, and makes the NVTX profiling ranges do nothing. test.py asks torch for the current CUDA
device to split cars across GPUs; on a CPU that answer is 0. test.py also imports cupy, a CUDA-only
library it never calls; if cupy is missing, an empty stand-in is used. Then it runs the script as it is.

Nothing in the model, the data or the loss is touched. The GPU run does not use this file.
"""
import contextlib
import pathlib
import runpy
import sys


class _NoMemory:
    used = 0
    free = 0
    total = 0


def install():
    try:
        import pynvml
    except ImportError:  # nvidia-ml-py is not installed: give train.py the names it imports
        import types
        pynvml = types.ModuleType("pynvml")
        pynvml.NVMLError_NotSupported = type("NVMLError_NotSupported", (Exception,), {})
        sys.modules["pynvml"] = pynvml
    pynvml.nvmlInit = lambda *a, **k: None
    pynvml.nvmlDeviceGetHandleByIndex = lambda *a, **k: None
    pynvml.nvmlDeviceGetMemoryInfo = lambda *a, **k: _NoMemory()

    try:
        import cupy  # noqa: F401
    except ImportError:  # test.py imports cupy (CUDA-only) at the top but never calls it
        import types
        cupy = types.ModuleType("cupy")
        # einops sees cupy in sys.modules and asks whether a tensor is a cupy.ndarray: never.
        cupy.ndarray = type("ndarray", (), {})
        sys.modules["cupy"] = cupy

    import torch
    import torch.cuda.nvtx as nvtx
    nvtx.range = lambda *a, **k: contextlib.nullcontext()
    nvtx.range_push = lambda *a, **k: None
    nvtx.range_pop = lambda *a, **k: None
    if not torch.cuda.is_available():
        # test.py splits the cars across GPUs by torch.cuda.current_device(); one CPU is device 0.
        torch.cuda.current_device = lambda: 0


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: cpu_shim.py <domino-src>/<script>.py [hydra overrides ...]")
    install()
    script = pathlib.Path(sys.argv[1]).resolve()
    rest = sys.argv[2:]
    # Hydra looks for conf/ next to the calling file; point it there, since the caller is this file.
    if "--config-path" not in rest:
        rest = ["--config-path", str(script.parent / "conf"), *rest]
    sys.argv = [str(script), *rest]
    sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
