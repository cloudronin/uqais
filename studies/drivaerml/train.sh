#!/usr/bin/env bash
# Train DoMINO (surface only) with NVIDIA's unmodified train.py, and copy every checkpoint off the machine.
#
#   EPOCHS=<n> COPY_TO=<rsync-target> studies/drivaerml/train.sh <domino-src> <work-dir> [hydra overrides ...]
#   DRY_RUN=1 COPY_TO=<local-dir>      studies/drivaerml/train.sh <domino-src> <work-dir>
#
# <domino-src>  PhysicsNeMo v2.3.0's examples/cfd/external_aerodynamics/domino/src.
# <work-dir>    holds data/train/*.npz, data/val/*.npz (from prepare.py) and stats/scaling_factors.pkl
#               (from stats.py). Training writes to <work-dir>/outputs/train.
# EPOCHS        the frozen epoch count. The last epoch's checkpoint is the one scored. No default.
# COPY_TO       where checkpoints go (a local folder, or user@host:path for rsync over ssh).
# CHECKPOINT_INTERVAL  epochs between saves (default 2). Set it from the pilot's epoch time so a
#               lost instance loses under 30 minutes.
# NGPU          GPUs to use (default: all that nvidia-smi lists). More than 1 runs under torchrun.
# SEED          if set, every process seeds random, numpy and torch with it first (seeded.py).
# DRY_RUN=1     CPU, 1 epoch, small point samples, through cpu_shim.py. For the $0 dry run only.
#
# Settings: PhysicsNeMo v2.3.0 defaults plus the three ways NVIDIA's published surface checkpoint
# differs (surface model, 256,000 surface points per step, SDF scale 0.04). Batch size 1 per GPU.
# Re-running the same command resumes from the latest checkpoint (train.py does that by itself).
# train.py sets no random seed of its own: without SEED, two runs are not identical. Saves are kept, all of them:
# about 113 MB each (40 MB weights + 73 MB optimizer state), measured in the dry run.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "${1:?usage: train.sh <domino-src> <work-dir> [overrides]}" && pwd)"
WORK="$(cd "${2:?usage: train.sh <domino-src> <work-dir> [overrides]}" && pwd)"
shift 2
: "${COPY_TO:?set COPY_TO to a folder or rsync target for checkpoint copies}"
PY="${PYTHON:-python}"
OUT="$WORK/outputs/train"
mkdir -p "$OUT"

overrides=(
  "project.name=drivaerml_e" "output=$OUT" "hydra.run.dir=$OUT" "resume_dir=$OUT/models"
  "data.input_dir=$WORK/data/train" "data.input_dir_val=$WORK/data/val"
  "data.scaling_factors=$WORK/stats/scaling_factors.pkl"
  "model.model_type=surface" "model.geometry_rep.geo_processor.surface_sdf_scaling_factor=[0.04]"
  "data.volume_sample_from_disk=false"
)
prefix=("$PY")
wrapper=()
[ -n "${SEED:-}" ] && wrapper=("$HERE/seeded.py" --seed "$SEED")
if [ "${DRY_RUN:-0}" = "1" ]; then
  overrides+=("train.epochs=${EPOCHS:-1}" "train.checkpoint_interval=${CHECKPOINT_INTERVAL:-1}" "train.amp.enabled=false"
              "train.dataloader.pin_memory=false" "data.gpu_preprocessing=false" "data.gpu_output=false"
              "model.surface_points_sample=1024" "model.geom_points_sample=20000")
  if [ ${#wrapper[@]} -gt 0 ]; then wrapper+=(--cpu); else wrapper=("$HERE/cpu_shim.py"); fi
  NGPU="${NGPU:-1}"   # NGPU=2 in a dry run tests the 2-process launch on CPU
else
  : "${EPOCHS:?set EPOCHS to the frozen epoch count}"
  overrides+=("model.surface_points_sample=256000"
              "train.epochs=$EPOCHS" "train.checkpoint_interval=${CHECKPOINT_INTERVAL:-2}")
  NGPU="${NGPU:-$(nvidia-smi -L | wc -l | tr -d ' ')}"
fi
# torch's launcher through the venv's python: a bare `torchrun` is not on PATH unless the venv is
# activated (exit 127 on the first GPU pilot attempt, 2026-12-06).
if [ "$NGPU" -gt 1 ]; then prefix=("$PY" -m torch.distributed.run --standalone --nproc_per_node="$NGPU"); fi
launcher=("${prefix[@]}" ${wrapper[@]+"${wrapper[@]}"})

copy() {  # rsync sends only new or changed files. A failed copy is logged and retried next minute.
  rsync -a "$WORK/stats/scaling_factors.pkl" "$OUT/hydra" "$OUT/train_command.txt" "$COPY_TO/" 2>/dev/null || true
  if [ -d "$OUT/models" ]; then
    rsync -a "$OUT/models" "$COPY_TO/" || echo "copy to $COPY_TO failed at $(date -u +%H:%M:%SZ); retrying" >&2
  fi
  return 0
}

case "$COPY_TO" in
  *:*) ;;                  # remote rsync target: it must already exist
  *) mkdir -p "$COPY_TO" ;;
esac
{
  echo "started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "physicsnemo $("$PY" -c 'import physicsnemo; print(physicsnemo.__version__)')"
  echo "domino-src $SRC"
  echo "cmd ${launcher[*]} $SRC/train.py ${overrides[*]} $*"
} >> "$OUT/train_command.txt"

cd "$SRC"
"${launcher[@]}" "$SRC/train.py" "${overrides[@]}" "$@" > >(tee -a "$OUT/train_stdout.log") 2>&1 &
pid=$!
while kill -0 "$pid" 2>/dev/null; do copy; sleep 60 & wait $! || true; done
status=0
wait "$pid" || status=$?
copy
echo "train.py exited with $status; checkpoints copied to $COPY_TO"
exit "$status"
