#!/usr/bin/env bash
# GPU cost pilot for work package E. Runs unattended on the rented host, from a clone of uqais.
#
#   bash studies/drivaerml/pilot.sh                     # on the rented host
#   PILOT_LOCAL=1 PYTHON=<venv-python> DOMINO_SRC=<src> RAW=<fetch-dir> bash studies/drivaerml/pilot.sh
#                                                       # $0 laptop rehearsal on the two dry-run cars
#
# Measures cost inputs only, and prints them between PILOT-RESULTS-BEGIN and PILOT-RESULTS-END (the
# operator reads them with `vastai logs`). It never computes or prints an accuracy number: training
# logs stay on the host, and inference runs with predict.py --no-score.
#
# Steps: environment (pilot_env.sh), download speed (1 car alone, then 19 cars 8 at a time), prep
# time per car (alone, then 8 at a time), scaling factors, two seeded 3-epoch trainings on the 20
# pilot cars at the planned settings (2 GPUs; 1 GPU if the 2-GPU launch fails) with GPU memory sampled every 0.5 s, a weight comparison of the
# two, and inference on one car twice. A failed step is recorded and the next one still runs.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCAL="${PILOT_LOCAL:-0}"
WORK="${WORK:-/root/pilot}"
EPOCHS="${PILOT_EPOCHS:-3}"
SEED="${PILOT_SEED:-42}"
mkdir -p "$WORK"
RES="$WORK/results.tsv"
: > "$RES"
T0=$(date +%s)

now() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
since() { python3 -c "import sys; print(f'{float(sys.argv[2]) - float(sys.argv[1]):.1f}')" "$1" "$(now)"; }
rec() { printf '%s\t%s\n' "$1" "$2" >> "$RES"; echo "PILOT $1 = $2"; }
step() { echo "PILOT [+$(( $(date +%s) - T0 ))s] $*"; }
tmo() { if command -v timeout >/dev/null; then timeout "$@"; else shift; "$@"; fi; }
finish() {
  echo "PILOT-RESULTS-BEGIN"
  cat "$RES"
  echo "PILOT-RESULTS-END"
  echo "PILOT DONE after $(( $(date +%s) - T0 )) s"
}
trap finish EXIT

# 0. Host
if [ "$LOCAL" = "1" ]; then
  rec mode "local rehearsal (CPU, 2 dry-run cars, tiny settings)"
else
  rec mode "GPU pilot"
  rec gpus "$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | paste -sd ';' -)"
  rec cpus "$(nproc)"
  rec ram_gb "$(free -g | awk '/Mem:/ {print $2}')"
fi
rec uqais_commit "$(git -C "$HERE" rev-parse HEAD 2>/dev/null || echo unknown)"

# 1. Environment
if [ "$LOCAL" = "1" ]; then
  PY="${PYTHON:?set PYTHON}"; D="${DOMINO_SRC:?set DOMINO_SRC}"
else
  step "environment"
  t=$(now)
  if ! tmo 2400 bash "$HERE/pilot_env.sh" "$WORK/venv" "$WORK/physicsnemo" > "$WORK/env.log" 2>&1; then
    rec failed_environment "$(tail -3 "$WORK/env.log" | tr '\t\n' '  ')"
    exit 1
  fi
  rec env_setup_seconds "$(since "$t")"
  grep -E "^(versions|gpus|knn backend):" "$WORK/env.log" | while read -r line; do rec env "$line"; done
  PY="$WORK/venv/bin/python"; D="$WORK/physicsnemo/examples/cfd/external_aerodynamics/domino/src"
fi
export PYTHON="$PY"

# 2. Cars
if [ "$LOCAL" = "1" ]; then
  printf 'run_18\nrun_415\n' > "$WORK/pilot_ids.txt"; printf 'run_415\n' > "$WORK/monitor_ids.txt"
else
  "$PY" "$HERE/pilot_measure.py" ids "$HERE/split.json" pilot > "$WORK/pilot_ids.txt"
  "$PY" "$HERE/pilot_measure.py" ids "$HERE/split.json" monitoring > "$WORK/monitor_ids.txt"
fi
head -1 "$WORK/pilot_ids.txt" > "$WORK/first_id.txt"
tail -n +2 "$WORK/pilot_ids.txt" > "$WORK/rest_ids.txt"
rec pilot_cars "$(wc -l < "$WORK/pilot_ids.txt" | tr -d ' ')"

# 3. Download speed
if [ "$LOCAL" = "1" ]; then
  RAW="${RAW:?set RAW to the dry run fetch folder}"
  rec download "skipped in the rehearsal (files already on disk)"
else
  RAW="$WORK/raw"
  step "download: 1 car, one stream"
  t=$(now)
  if JOBS=1 tmo 1800 "$HERE/fetch.sh" "$WORK/first_id.txt" "$RAW" > "$WORK/fetch1.log" 2>&1; then
    s=$(since "$t"); cp "$RAW/fetch-manifest.tsv" "$WORK/fetch1.tsv"
    rec download_one_stream "$("$PY" "$HERE/pilot_measure.py" bytes "$WORK/fetch1.tsv") in ${s} s"
  else rec failed_download_one_stream "$(tail -2 "$WORK/fetch1.log" | tr '\t\n' '  ')"; fi
  step "download: other cars, 8 at a time"
  t=$(now)
  if JOBS=8 tmo 3600 "$HERE/fetch.sh" "$WORK/rest_ids.txt" "$RAW" > "$WORK/fetch8.log" 2>&1; then
    s=$(since "$t"); cp "$RAW/fetch-manifest.tsv" "$WORK/fetch8.tsv"
    rec download_8_streams "$("$PY" "$HERE/pilot_measure.py" bytes "$WORK/fetch8.tsv") in ${s} s"
  else rec failed_download_8_streams "$(tail -2 "$WORK/fetch8.log" | tr '\t\n' '  ')"; exit 1; fi
fi

# 4. Prep time per car
step "prep: 1 car alone"
if "$PY" "$HERE/prepare.py" "$RAW" "$WORK/first_id.txt" "$WORK/prep_alone" > "$WORK/prep1.log" 2>&1; then
  rec prep_one_car_alone_seconds "$(awk -F'\t' 'NR==2 {print $7}' "$WORK/prep_alone.manifest.tsv")"
else rec failed_prep_alone "$(tail -2 "$WORK/prep1.log" | tr '\t\n' '  ')"; fi
PJ=$([ "$LOCAL" = "1" ] && echo 2 || echo 8)
step "prep: all pilot cars, $PJ at a time"
t=$(now)
if "$PY" "$HERE/prepare.py" "$RAW" "$WORK/pilot_ids.txt" "$WORK/data/train" --jobs "$PJ" > "$WORK/prep.log" 2>&1; then
  rec prep_all_wall_seconds "$(since "$t") for $(wc -l < "$WORK/pilot_ids.txt" | tr -d ' ') cars, $PJ at a time"
  rec prep_seconds_per_car_in_parallel "$(awk -F'\t' 'NR>1 {s+=$7; n++} END {printf "%.1f mean over %d cars", s/n, n}' "$WORK/data/train.manifest.tsv")"
  rec npz_bytes_total "$(awk -F'\t' 'NR>1 {s+=$3} END {print s}' "$WORK/data/train.manifest.tsv")"
else rec failed_prep "$(tail -2 "$WORK/prep.log" | tr '\t\n' '  ')"; exit 1; fi
mkdir -p "$WORK/data/val"
while read -r r; do ln -f "$WORK/data/train/$r.npz" "$WORK/data/val/$r.npz"; done < "$WORK/monitor_ids.txt"

# 5. Scaling factors
t=$(now)
if "$PY" "$HERE/stats.py" "$D" "$WORK/data/train" "$WORK/stats/scaling_factors.pkl" > "$WORK/stats.log" 2>&1; then
  rec stats_seconds "$(since "$t")"
else rec failed_stats "$(tail -2 "$WORK/stats.log" | tr '\t\n' '  ')"; exit 1; fi

# 6. Two seeded trainings at the planned settings, with GPU memory sampled
train_run() {  # train_run <name> <gpus>
  local name="$1" ngpu="$2" dir="$WORK/$1" sampler=""
  mkdir -p "$dir"; ln -sfn "$WORK/data" "$dir/data"; ln -sfn "$WORK/stats" "$dir/stats"
  if [ "$LOCAL" != "1" ]; then
    nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits -lms 500 > "$WORK/gpu_mem_$name.csv" &
    sampler=$!
  fi
  step "training $name: seed $SEED, $EPOCHS epochs, $ngpu GPU(s)"
  local t; t=$(now)
  if [ "$LOCAL" = "1" ]; then
    SEED="$SEED" DRY_RUN=1 COPY_TO="$dir/copied" tmo 3600 "$HERE/train.sh" "$D" "$dir" > "$WORK/train_$name.log" 2>&1
  else
    NGPU="$ngpu" SEED="$SEED" EPOCHS="$EPOCHS" CHECKPOINT_INTERVAL="$EPOCHS" COPY_TO="$dir/copied" \
      tmo 3600 "$HERE/train.sh" "$D" "$dir" > "$WORK/train_$name.log" 2>&1
  fi
  local status=$?
  [ -n "$sampler" ] && kill "$sampler" 2>/dev/null
  rec "train_${name}_wall_seconds" "$(since "$t") (exit $status)"
  if [ "$status" -ne 0 ]; then
    # the last lines of the log, never a loss line
    rec "failed_train_$name" "$(grep -viE "loss" "$WORK/train_$name.log" | grep -v '^[[:space:]]*$' | tail -4 | cut -c1-200 | tr '\t\n' '  ')"
    return 1
  fi
  rec "train_${name}_timing" "$("$PY" "$HERE/pilot_measure.py" train-log "$dir/outputs/train/train_stdout.log")"
  [ -n "$sampler" ] && rec "train_${name}_gpu_memory" "$("$PY" "$HERE/pilot_measure.py" gpu-mem "$WORK/gpu_mem_$name.csv")"
  return 0
}
# Planned: 2 GPUs. If that fails, measure on 1 GPU so one launch bug does not waste the rental.
RA=A; RB=B; NG=2; [ "$LOCAL" = "1" ] && NG=1
train_run "$RA" "$NG"; okA=$?
if [ "$okA" -ne 0 ] && [ "$NG" -eq 2 ]; then
  rec note "2-GPU training failed; measuring on 1 GPU instead"
  RA=A1; RB=B1; NG=1
  train_run "$RA" "$NG"; okA=$?
fi
okB=1
[ "$okA" -eq 0 ] && { train_run "$RB" "$NG"; okB=$?; }
if [ "$okA" -eq 0 ]; then
  name=$(ls "$WORK/$RA/outputs/train/models" | grep -E '^DoMINO\.0\.[0-9]+\.mdlus$' | sort -t. -k3 -n | tail -1)
  last="$WORK/$RA/outputs/train/models/$name"
  ep="${name#DoMINO.}"; ep="${ep%.mdlus}"
  rec checkpoint_bytes "$(wc -c < "$last" | tr -d ' ') weights + $(wc -c < "$WORK/$RA/outputs/train/models/checkpoint.$ep.pt" | tr -d ' ') optimizer state"
  [ "$okB" -eq 0 ] && rec seed_repeat_weights "$("$PY" "$HERE/pilot_measure.py" compare "$last" "$WORK/$RB/outputs/train/models/$name")"
fi

# 7. Inference on one car, twice (time, and whether it repeats). No drag is computed.
if [ "$okA" -eq 0 ] && [ "${PILOT_SKIP_INFERENCE:-0}" != "1" ]; then
  for k in 1 2; do
    step "inference $k"
    t=$(now)
    if tmo 3600 "$PY" "$HERE/predict.py" --no-score --domino-src "$D" --train-output "$WORK/$RA/outputs/train" \
        --checkpoint "$last" --data "$RAW" --ids "$WORK/first_id.txt" --work "$WORK/infer$k" \
        --scaling-factors "$WORK/stats/scaling_factors.pkl" > "$WORK/infer$k.log" 2>&1; then
      rec "inference_${k}_seconds" "$(since "$t") for 1 car, including model load"
      rec "inference_${k}_file" "$(grep -o 'SHA-256 [0-9a-f]*' "$WORK/infer$k.log" | head -1)"
    else rec "failed_inference_$k" "$(tail -2 "$WORK/infer$k.log" | tr '\t\n' '  ')"; fi
  done
fi
rec disk_used "$(du -sh "$WORK" 2>/dev/null | cut -f1)"
