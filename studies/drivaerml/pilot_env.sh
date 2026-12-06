#!/usr/bin/env bash
# Build the Python environment for DoMINO on a Linux GPU host. Used by pilot.sh; the full run uses it too.
#
#   studies/drivaerml/pilot_env.sh <venv-dir> <domino-src-dir>
#
# Pins the versions the $0 dry run used (PhysicsNeMo 2.3.0, torch 2.15.0, ...), plus what the dry
# run showed DoMINO needs and its requirements list leaves out:
# - cuml and cupy: on a GPU, DoMINO's neighbour search uses cuml (>= 26.2). Without it, it falls
#   back to a brute-force search that builds a points x queries distance table (about 22 TB for one
#   car), so training cannot run. The CUDA major version is matched to torch's.
# - pandas (imported by test.py) and nvidia-ml-py (train.py's GPU memory log).
# It clones DoMINO's source at the PhysicsNeMo v2.3.0 tag. It exits non-zero if CUDA or cuml is not
# usable, so nothing is spent on a run that would fail.
set -euo pipefail
VENV="${1:?usage: pilot_env.sh <venv-dir> <domino-src-dir>}"
SRC_DIR="${2:?usage: pilot_env.sh <venv-dir> <domino-src-dir>}"
PNM_TAG_SHA="84ffe103a9e228335ca59987ed3674c0c2715195"  # PhysicsNeMo v2.3.0

command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
uv venv --allow-existing --python 3.12 "$VENV"  # a restarted instance keeps its disk
PY="$VENV/bin/python"
uv pip install --python "$PY" \
  "nvidia-physicsnemo==2.3.0" "torch==2.15.0" "warp-lang==1.20.0" "numpy==2.5.5" \
  "pyvista==0.49.3" "vtk==9.7.2" "hydra-core==1.3.8" "omegaconf==2.3.1" "pandas==3.1.2" "scipy==1.18.1" \
  "tabulate==0.10.0" "torchinfo==1.8.0" "tensorboard==2.22.0" "einops==0.8.2" "zarr==3.4.2" \
  "tensorstore==0.1.87" "numcodecs==0.17.1" "natsort==8.4.0" "nvidia-ml-py"
CUDA_MAJOR="$("$PY" -c 'import torch; print(torch.version.cuda.split(".")[0])')"
uv pip install --python "$PY" --extra-index-url https://pypi.nvidia.com \
  "cuml-cu${CUDA_MAJOR}>=26.2" "cupy-cuda${CUDA_MAJOR}x>=13.6"

if [ ! -d "$SRC_DIR/.git" ]; then
  git clone -q --filter=blob:none --no-checkout https://github.com/NVIDIA/physicsnemo.git "$SRC_DIR"
  git -C "$SRC_DIR" sparse-checkout set examples/cfd/external_aerodynamics/domino
  git -C "$SRC_DIR" checkout -q "$PNM_TAG_SHA"
fi

"$PY" - <<'EOF'
import sys
import torch
import physicsnemo
from physicsnemo.core.version_check import check_version_spec
from physicsnemo.nn.functional import knn
print("versions: physicsnemo", physicsnemo.__version__, "torch", torch.__version__, "cuda", torch.version.cuda)
if not torch.cuda.is_available():
    sys.exit("CUDA is not available")
print("gpus:", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
# The same checks DoMINO's knn makes before it picks cuml on a GPU.
if not (check_version_spec("cuml", "26.2.0", hard_fail=False) and check_version_spec("cupy", "13.6.0", hard_fail=False)):
    sys.exit("cuml >= 26.2 or cupy >= 13.6 is not usable: DoMINO would fall back to brute-force search")
p = torch.rand(100_000, 3, device="cuda")
idx, _ = knn(points=p, queries=p[:1000], k=7, implementation="cuml")
import cuml, cupy
print("knn backend: cuml", cuml.__version__, "cupy", cupy.__version__, "ok, result shape", tuple(idx.shape))
EOF
echo "environment ready: $VENV"
