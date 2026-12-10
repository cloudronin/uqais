"""Run an unmodified DoMINO script with every random number generator seeded first.

    python studies/drivaerml/seeded.py --seed 42 [--cpu] <domino-src>/train.py [hydra overrides ...]
    torchrun --nproc_per_node=2 studies/drivaerml/seeded.py --seed 42 <domino-src>/train.py [...]

PhysicsNeMo v2.3.0's train.py sets no seed. This seeds Python's random, numpy and torch (which
seeds every CUDA device too) with the same number in every process, then runs the script as it is.
The data order is already fixed: DoMINO's distributed sampler shuffles from its own fixed seed.

It does not switch on torch's deterministic-only mode, so GPU kernels that add in parallel may still
change the last bits between runs. The cost pilot measures whether two seeded runs match.
--cpu also applies cpu_shim.py's stand-ins, for a machine with no NVIDIA GPU.
"""
import pathlib
import random
import runpy
import sys

HERE = pathlib.Path(__file__).resolve().parent


def main():
    argv = sys.argv[1:]
    if len(argv) < 3 or argv[0] != "--seed":
        sys.exit("usage: seeded.py --seed N [--cpu] <script.py> [hydra overrides ...]")
    seed = int(argv[1])
    rest = argv[2:]
    if rest[0] == "--cpu":
        sys.path.insert(0, str(HERE))
        import cpu_shim
        cpu_shim.install()
        rest = rest[1:]

    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    script = pathlib.Path(rest[0]).resolve()
    overrides = rest[1:]
    # Hydra looks for conf/ next to the calling file; point it there, since the caller is this file.
    if "--config-path" not in overrides:
        overrides = ["--config-path", str(script.parent / "conf"), *overrides]
    sys.argv = [str(script), *overrides]
    sys.path.insert(0, str(script.parent))
    print(f"seeded.py: seed {seed} set for random, numpy and torch", flush=True)
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
