#!/usr/bin/env bash
# Download and convert the cars for surface-only DoMINO training, then compute the scaling factors.
#
#   studies/drivaerml/prepare.sh <domino-src> <work-dir> <train-ids> <val-ids> [held-out-ids]
#
# Steps:
#   1. fetch.sh: STL, boundary VTP and reference files for every listed car, SHA-256 checked,
#      into <work-dir>/raw (never the volume files). Files already there and correct are skipped.
#   2. prepare.py: one .npz per training and validation car, into <work-dir>/data/train and
#      <work-dir>/data/val. Held-out cars stay raw; predict.py reads them as they are.
#   3. stats.py: scaling factors from the training cars only, into <work-dir>/stats/scaling_factors.pkl.
#
# Why this route: PhysicsNeMo v2.3.0's raw VTK reader is a stub, DoMINO's compute_statistics.py
# needs volume files, and Curator's main-branch DrivAerML recipe reads the 49 GB volume files.
# All three measured in the dry run (gate-report.md).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${1:?usage: prepare.sh <domino-src> <work-dir> <train-ids> <val-ids> [held-out-ids]}"
WORK="${2:?}"; TRAIN_IDS="${3:?}"; VAL_IDS="${4:?}"; HELD_IDS="${5:-}"
PY="${PYTHON:-python}"
mkdir -p "$WORK"

all_ids="$WORK/all_ids.txt"
cat "$TRAIN_IDS" "$VAL_IDS" ${HELD_IDS:+"$HELD_IDS"} | sed 's/^run_//; /^$/d; s/^/run_/' | sort -u > "$all_ids"
echo "cars: $(wc -l < "$all_ids" | tr -d ' ')"

"$HERE/fetch.sh" "$all_ids" "$WORK/raw"
"$PY" "$HERE/prepare.py" "$WORK/raw" "$TRAIN_IDS" "$WORK/data/train"
"$PY" "$HERE/prepare.py" "$WORK/raw" "$VAL_IDS" "$WORK/data/val"
"$PY" "$HERE/stats.py" "$SRC" "$WORK/data/train" "$WORK/stats/scaling_factors.pkl"
shasum -a 256 "$WORK/stats/scaling_factors.pkl" > "$WORK/stats/scaling_factors.sha256"
echo "prepared: $WORK/data/train, $WORK/data/val, $WORK/stats/scaling_factors.pkl"
