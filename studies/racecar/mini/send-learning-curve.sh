#!/bin/sh
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
# Puts the learning curve's files (cfd/learning_curve.py, D-111) into the Dropbox folder, beside the heartbeat:
# cases.json every time, and learning-curve.txt, .json and .png when the finished training cases have changed.
# NOT INSTALLED ON THE MINI YET (2026-12-26). To use it, send-heartbeat.sh there gets one line before its last:
#     ( sh "$(dirname "$0")/send-learning-curve.sh" >/dev/null 2>&1 & )
# It runs in the background, at the lowest priority and on one processor, so it cannot hold up a heartbeat or
# a case. It reads summary.json files only and installs nothing. Not tried on the mini.
here="$(cd "$(dirname "$0")" && pwd)"
root="${RACECAR_ROOT:-$(dirname "$here")}"
to="${HEARTBEAT_TO:-/Users/vishnu/Dropbox/uqais-heartbeat}"
[ -d "$(dirname "$to")" ] || exit 4                 # no Dropbox folder
lock="$root/learning-curve.lock"
mkdir "$lock" 2>/dev/null || exit 0                 # the last one is still running
trap 'rmdir "$lock"' EXIT
cd "$root/uqais/studies/racecar" || exit 6
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLBACKEND=Agg \
    nice -n 19 "$root/.venv/bin/python" -m cfd.learning_curve send "$root" "$to" >"$root/learning-curve-last.txt" 2>&1
