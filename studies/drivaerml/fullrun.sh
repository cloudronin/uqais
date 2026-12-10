#!/usr/bin/env bash
# Full run for work package E, on the rented host. fullrun_launch.sh starts it, and Vast starts it
# again after every restart (a bump). It resumes instead of starting over:
# - each step writes state/<step>.done when it finishes, and is skipped next time;
# - fetch.sh keeps files that already match their SHA-256; prepare.py --skip-existing keeps .npz
#   files already written (each is written whole, then renamed);
# - training resumes from DoMINO's last save by itself (weights, optimizer, scheduler, scaler), so
#   a bump loses at most one save interval. A save left broken by a bump is set aside first.
#
#   TRAIN_STOP_RUNNING_H=<hours> bash studies/drivaerml/fullrun.sh          # on the host
#   FULLRUN_LOCAL=1 WORK=<dir> PYTHON=<py> DOMINO_SRC=<src> RAW=<fetch-dir> \
#     [FULLRUN_EPOCHS=6] [TRAIN_STOP_RUNNING_H=<h>] bash studies/drivaerml/fullrun.sh   # $0 rehearsal
#
# The rules come from split.json: 500 epochs, a save every 5, seed 42, the last save is scored.
# Budget stop, two triggers, whichever comes first:
# - running time: the host counts its own running time (state/running_seconds, kept across
#   restarts) and stops training at TRAIN_STOP_RUNNING_H (set at launch from the money left, after
#   reserving the cost of inference and the controls), or at the hours in state/stop_running_h if
#   the operator wrote one (added 2026-12-08, approved by Vishnu, when the cap went to $150);
# - money: the operator writes state/money_stop (one line: why) when the guard's spend reaches the
#   trigger that still leaves enough for inference and the controls. Pauses bill disk and bumps
#   waste running time, so money can run out before the running-time limit does (added 2026-12-07,
#   approved by Vishnu).
# Either way training stops, the last saved checkpoint is scored, and the result is labeled
# "stopped by budget". The checkpoint is fixed (name and SHA-256 in state/checkpoint_fixed.txt)
# before any inference runs, and is never picked again after that.
#
# stdout and state/events.log get progress lines only. Training and inference logs stay in files on
# the host, so no loss and no drag value is shown while the run is going.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCAL="${FULLRUN_LOCAL:-0}"
WORK="${WORK:-/root/e}"
STATE="$WORK/state"; COPY="$WORK/copied"; RES="$WORK/results"; MODELS="$WORK/outputs/train/models"
mkdir -p "$STATE" "$COPY" "$RES"

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { local m="FULLRUN [$(now)] $*"; echo "$m"; echo "$m" >> "$STATE/events.log"; }
isdone() { [ -f "$STATE/$1.done" ]; }
mark() { now > "$STATE/$1.done"; log "step $1 done"; }
running_s() { cat "$STATE/running_seconds" 2>/dev/null || echo 0; }
tmo() { if command -v timeout >/dev/null; then timeout "$@"; else shift; "$@"; fi; }
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }

self_stop() {  # stop this instance from inside: GPU billing ends, disk keeps billing, files stay
  if [ "$LOCAL" = "1" ]; then log "self-stop skipped in the rehearsal ($1)"; return 0; fi
  if [ -n "${CONTAINER_API_KEY:-}" ] && [ -n "${CONTAINER_ID:-}" ]; then
    if curl -fsS -X PUT -H "Authorization: Bearer $CONTAINER_API_KEY" -H "Content-Type: application/json" \
         -d '{"state": "stopped"}' "https://console.vast.ai/api/v0/instances/$CONTAINER_ID/" >/dev/null 2>&1; then
      log "self-stop requested ($1)"
    else log "self-stop refused by Vast ($1)"; fi
  else log "self-stop not available ($1)"; fi
}
fail() { log "FAILED: $*"; now > "$STATE/failed"; self_stop "failed: $*"; exit 1; }

# Running-time ticker: adds the seconds this script runs, across restarts (a bump loses at most 30 s).
( last=$(date +%s)
  while true; do sleep 30; t=$(date +%s)
    echo $(( $(running_s) + t - last )) > "$STATE/running_seconds.tmp" && mv "$STATE/running_seconds.tmp" "$STATE/running_seconds"
    last=$t; done ) &
TICKER=$!
trap 'kill $TICKER 2>/dev/null' EXIT

starts=$(( $(cat "$STATE/starts" 2>/dev/null || echo 0) + 1 )); echo "$starts" > "$STATE/starts"
rm -f "$STATE/failed"
log "start $starts; commit $(git -C "$HERE" rev-parse --short HEAD 2>/dev/null || echo unknown); running so far $(running_s) s"
if [ "$LOCAL" != "1" ]; then
  if [ -n "${CONTAINER_API_KEY:-}" ] && [ -n "${CONTAINER_ID:-}" ] && curl -fsS -o /dev/null \
       -H "Authorization: Bearer $CONTAINER_API_KEY" "https://console.vast.ai/api/v0/instances/$CONTAINER_ID/" 2>/dev/null; then
    log "self-stop available: yes"
  else log "self-stop available: no"; fi
fi

SPLIT="$HERE/split.json"
jget() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1]))
for k in sys.argv[2:]: d = d[k]
print("\n".join(d) if isinstance(d, list) else d)' "$SPLIT" "$@"; }
EPOCHS=$(jget epochs value); INTERVAL=$(jget training checkpoint_interval_epochs); SEED=$(jget training seed)
if [ "$LOCAL" = "1" ]; then EPOCHS="${FULLRUN_EPOCHS:-6}"; INTERVAL="${FULLRUN_INTERVAL:-2}"; fi
STOP_S=$(python3 -c "print(int(float('${TRAIN_STOP_RUNNING_H:-1e9}') * 3600))")
# Operator override (added 2026-12-08, approved by Vishnu: train to 500 under a $150 cap): if
# state/stop_running_h holds a number of hours, it replaces TRAIN_STOP_RUNNING_H. It is read at every
# check, so a new value needs no restart.
stop_s() {
  local h; h=$(head -1 "$STATE/stop_running_h" 2>/dev/null | tr -dc '0-9.')
  if [ -n "$h" ]; then awk -v h="$h" 'BEGIN { printf "%d\n", h * 3600 }'; else echo "$STOP_S"; fi
}
log "plan: $EPOCHS epochs, a save every $INTERVAL, seed $SEED; training stops at $(stop_s) s of running time$([ -f "$STATE/stop_running_h" ] && echo " (operator override in state/stop_running_h)")"
log "money stop: training also stops if state/money_stop appears$([ -f "$STATE/money_stop" ] && echo " (it is there now)")"
budget_reached() {  # prints why training must stop now, if it must
  if [ -f "$STATE/money_stop" ]; then echo "money stop from the operator ($(head -1 "$STATE/money_stop"))"; return 0; fi
  local lim; lim=$(stop_s)
  if [ "$(running_s)" -ge "$lim" ]; then echo "running time $(running_s) s reached $lim s"; return 0; fi
  return 1
}

# 1. Environment
if [ "$LOCAL" = "1" ]; then
  PY="${PYTHON:?set PYTHON}"; D="${DOMINO_SRC:?set DOMINO_SRC}"; RAW="${RAW:?set RAW}"
else
  PY="$WORK/venv/bin/python"; D="$WORK/physicsnemo/examples/cfd/external_aerodynamics/domino/src"; RAW="$WORK/raw"
  if ! isdone env; then
    log "environment"
    tmo 2400 bash "$HERE/pilot_env.sh" "$WORK/venv" "$WORK/physicsnemo" > "$STATE/env.log" 2>&1 || fail "environment"
    grep -E "^(versions|knn backend):" "$STATE/env.log" | while read -r l; do log "env $l"; done
    mark env
  fi
fi
export PYTHON="$PY"

# 2. Car lists, all from split.json
if [ "$LOCAL" = "1" ]; then
  printf 'run_18\nrun_415\n' > "$WORK/ids_train.txt"; printf 'run_415\n' > "$WORK/ids_monitor.txt"
  printf 'run_415\n' > "$WORK/ids_held.txt"; printf 'run_415\n' > "$WORK/ids_repeat.txt"
  [ -n "${FULLRUN_HELD:-}" ] && cp "$FULLRUN_HELD" "$WORK/ids_held.txt"   # rehearsal of the chunking only
  cp "$WORK/ids_train.txt" "$WORK/ids_all.txt"
else
  jget train > "$WORK/ids_train.txt"; jget monitoring > "$WORK/ids_monitor.txt"
  { jget in_range; jget out_of_range; } > "$WORK/ids_held.txt"; jget repeat_control > "$WORK/ids_repeat.txt"
  cat "$WORK/ids_train.txt" "$WORK/ids_held.txt" > "$WORK/ids_all.txt"
fi
n_train=$(wc -l < "$WORK/ids_train.txt" | tr -d ' '); n_held=$(wc -l < "$WORK/ids_held.txt" | tr -d ' ')

# 3. Download (surface files only), 8 cars at a time
if ! isdone fetch; then
  if [ "$LOCAL" = "1" ]; then log "download skipped in the rehearsal"
  else
    log "download: $(wc -l < "$WORK/ids_all.txt" | tr -d ' ') cars"
    t=$(date +%s)
    JOBS=8 tmo 10800 "$HERE/fetch.sh" "$WORK/ids_all.txt" "$RAW" > "$STATE/fetch.log" 2>&1 || fail "download"
    log "download: $("$PY" "$HERE/pilot_measure.py" bytes "$RAW/fetch-manifest.tsv") in $(( $(date +%s) - t )) s"
    cp "$RAW/fetch-manifest.tsv" "$RES/fetch-manifest.tsv"
  fi
  mark fetch
fi

# 4. Prep: training cars to .npz, 8 at a time; the monitoring cars are also the validation folder
if ! isdone prep; then
  log "prep: $n_train cars"
  t=$(date +%s)
  "$PY" "$HERE/prepare.py" "$RAW" "$WORK/ids_train.txt" "$WORK/data/train" --jobs 8 --skip-existing \
    > "$STATE/prep.log" 2>&1 || fail "prep"
  mkdir -p "$WORK/data/val"
  while read -r r; do ln -f "$WORK/data/train/$r.npz" "$WORK/data/val/$r.npz"; done < "$WORK/ids_monitor.txt"
  cp "$WORK/data/train.manifest.tsv" "$RES/prepare-manifest.tsv"
  log "prep: $n_train cars in $(( $(date +%s) - t )) s"
  mark prep
fi

# 5. Scaling factors
if ! isdone stats; then
  "$PY" "$HERE/stats.py" "$D" "$WORK/data/train" "$WORK/stats/scaling_factors.pkl" > "$STATE/stats.log" 2>&1 || fail "scaling factors"
  mark stats
fi

# 6. Training
last_ckpt() { ls "$MODELS" 2>/dev/null | grep -E '^DoMINO\.0\.[0-9]+\.mdlus$' | sort -t. -k3 -n | tail -1; }
ckpt_epoch() { local n="${1#DoMINO.0.}"; echo "${n%.mdlus}"; }
set_aside_broken() {  # a bump during a save can leave a broken pair; DoMINO would fail to load it
  while true; do
    local c; c=$(last_ckpt); [ -z "$c" ] && return 0
    local e; e=$(ckpt_epoch "$c")
    if "$PY" - "$MODELS/$c" "$MODELS/checkpoint.0.$e.pt" <<'EOF' 2>/dev/null; then return 0; fi
import sys, zipfile, torch
assert zipfile.ZipFile(sys.argv[1]).testzip() is None
torch.load(sys.argv[2], map_location="cpu", weights_only=False)
EOF
    mkdir -p "$WORK/outputs/train/broken"
    mv "$MODELS/$c" "$MODELS/checkpoint.0.$e.pt" "$WORK/outputs/train/broken/" 2>/dev/null
    log "set aside a broken save from epoch index $e"
  done
}
train_once() {  # returns 0 when training ended (finished or budget-stopped), 1 when it failed
  set_aside_broken
  local c; c=$(last_ckpt)
  log "training: resuming after ${c:-no save yet}"
  local why
  if why=$(budget_reached); then log "budget: $why; training not started again"; echo budget > "$STATE/train_end"; return 0; fi
  local envs=(SEED="$SEED" EPOCHS="$EPOCHS" CHECKPOINT_INTERVAL="$INTERVAL" COPY_TO="$COPY/train")
  [ "$LOCAL" = "1" ] && envs+=(DRY_RUN=1)
  set -m   # job control: training gets its own process group, so a budget stop can end all of it
  env "${envs[@]}" "$HERE/train.sh" "$D" "$WORK" >> "$STATE/train.log" 2>&1 &
  local pid=$! seen=""
  set +m
  local from; from=$(( $(wc -l < "$WORK/outputs/train/train_stdout.log" 2>/dev/null || echo 0) + 1 ))  # this start's lines only
  while kill -0 "$pid" 2>/dev/null; do
    sleep 15
    # progress: epoch times from rank 0's log lines only (never the loss lines)
    local line; line=$(tail -n +"$from" "$WORK/outputs/train/train_stdout.log" 2>/dev/null \
      | grep -E "Epoch [0-9]+ took [0-9.]+ seconds" | grep -vE "cuda:[1-9]" | tail -1)
    if [ -n "$line" ] && [ "$line" != "$seen" ]; then
      seen="$line"
      log "$(echo "$line" | sed -E 's/.*Epoch ([0-9]+) took ([0-9.]+) seconds.*/epoch \1 of '"$EPOCHS"' (0-based) took \2 s/'); last save: $(last_ckpt)"
    fi
    if why=$(budget_reached); then
      log "budget: $why; stopping training"
      kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null
      sleep 30; kill -KILL -- "-$pid" 2>/dev/null
      echo budget > "$STATE/train_end"; wait "$pid" 2>/dev/null; return 0
    fi
  done
  local status=0; wait "$pid" || status=$?
  c=$(last_ckpt)
  if [ "$status" -eq 0 ] && [ -n "$c" ] && [ "$(ckpt_epoch "$c")" -eq $((EPOCHS - 1)) ]; then
    echo complete > "$STATE/train_end"; return 0
  fi
  log "training exited with $status; last save ${c:-none}"
  return 1
}
if ! isdone train; then
  rm -f "$STATE/train_end"
  tries=0
  until train_once; do
    tries=$((tries + 1)); [ "$tries" -ge 3 ] && fail "training failed 3 times in a row (see state/train.log)"
    sleep 30
  done
  rsync -a "$MODELS" "$COPY/train/" 2>/dev/null || cp -r "$MODELS" "$COPY/train/"
  mark train
fi

# 7. Fix the checkpoint, before any inference: the last save, never picked again
if ! isdone fix; then
  c=$(last_ckpt); [ -n "$c" ] || fail "no checkpoint was saved before training stopped"
  e=$(ckpt_epoch "$c")
  if [ "$(cat "$STATE/train_end")" = "complete" ]; then label="complete"; else label="stopped by budget"; fi
  sha=$(sha "$MODELS/$c")
  { echo "checkpoint	$c"; echo "epoch_index	$e"; echo "epochs_completed	$((e + 1))"; echo "epochs_planned	$EPOCHS"
    echo "label	$label"; echo "sha256	$sha"; echo "fixed_at	$(now)"; echo "seed	$SEED"; } > "$STATE/checkpoint_fixed.txt"
  cp "$STATE/checkpoint_fixed.txt" "$RES/"
  mkdir -p "$COPY/final"; cp "$MODELS/$c" "$MODELS/checkpoint.0.$e.pt" "$COPY/final/"
  log "checkpoint fixed: $c, $((e + 1)) of $EPOCHS epochs, $label, SHA-256 $sha"
  mark fix
fi
FIXED="$MODELS/$(awk -F'\t' '$1 == "checkpoint" {print $2}' "$STATE/checkpoint_fixed.txt")"

# 8. Inference on the held-out cars (chunks of 12, or the size in state/chunk_cars; one chunk per GPU at a time), with the
#    integration control on the CPU alongside, then the repeat control (3 runs on 5 cars).
predict() {  # predict <gpu> <ids> <work> <out> [extra]
  local gpu="$1" ids="$2" w="$3" out="$4"; shift 4
  if [ "$LOCAL" = "1" ] && [ "${FULLRUN_REAL_PREDICT:-0}" != "1" ]; then  # rehearsal stub: no 16-minute CPU inference
    sleep "${FULLRUN_STUB_SLEEP:-2}"; while read -r r; do echo "{\"run\": \"$r\", \"stub\": true}"; done < "$ids" > "$out"; return 0
  fi
  CUDA_VISIBLE_DEVICES="$gpu" "$PY" "$HERE/predict.py" --domino-src "$D" --train-output "$WORK/outputs/train" \
    --checkpoint "$FIXED" --data "$RAW" --ids "$ids" --work "$w" --out "$out" --seed "$SEED" \
    --scaling-factors "$WORK/stats/scaling_factors.pkl" "$@"
}
worker() {  # worker <gpu> <chunk files...>
  local gpu="$1"; shift
  for ch in "$@"; do
    local k; k=$(basename "$ch" .txt)
    isdone "infer_$k" && continue
    local t; t=$(date +%s)
    if predict "$gpu" "$ch" "$WORK/infer/$k" "$RES/predictions_$k.jsonl" > "$STATE/infer_$k.log" 2>&1; then
      log "inference $k: $(wc -l < "$ch" | tr -d ' ') cars in $(( $(date +%s) - t )) s on GPU $gpu"; mark "infer_$k"
    else log "inference $k failed on GPU $gpu (see state/infer_$k.log)"; return 1; fi
  done
}
if ! isdone infer; then
  # Chunk size: 12 cars, unless the operator wrote another in state/chunk_cars (added 2026-12-10,
  # approved by Vishnu, after bumps kept killing 12-car chunks before they finished; chunking cannot
  # change a prediction, the pilot scored the same car twice to the same file). Chunks done at any
  # earlier size are kept: their cars are left out, and the rest are split at the new size. Names
  # carry the size (c00 at 12, c5s00 at 5), so a done marker never stands for other cars.
  size=$(tr -dc '0-9' < "$STATE/chunk_cars" 2>/dev/null); size="${size:-12}"; [ "$size" -ge 1 ] || size=12
  pre=c; [ "$size" -ne 12 ] && pre="c${size}s"
  mkdir -p "$WORK/chunks"; rm -f "$WORK/chunks/"*.txt "$WORK/chunks/"c*
  : > "$WORK/chunks_kept.txt"
  for m in "$STATE"/infer_c*.done; do
    [ -e "$m" ] || continue; k=$(basename "$m" .done); k="${k#infer_}"
    [[ "$k" =~ ^${pre}[0-9][0-9]$ ]] && continue   # a chunk at this size: its own marker skips it
    grep -o '"run": "[^"]*"' "$RES/predictions_$k.jsonl" | cut -d'"' -f4 >> "$WORK/chunks_kept.txt"
  done
  grep -vxF -f "$WORK/chunks_kept.txt" "$WORK/ids_held.txt" > "$WORK/ids_to_chunk.txt" || true
  if [ -s "$WORK/ids_to_chunk.txt" ]; then
    split -l "$size" -d -a 2 "$WORK/ids_to_chunk.txt" "$WORK/chunks/$pre"
    for f in "$WORK/chunks/$pre"??; do mv "$f" "$f.txt"; done
  fi
  chunks=(); for f in "$WORK/chunks/$pre"??.txt; do [ -e "$f" ] && chunks+=("$f"); done
  even=(); odd=()
  for i in "${!chunks[@]}"; do if [ $((i % 2)) -eq 0 ]; then even+=("${chunks[$i]}"); else odd+=("${chunks[$i]}"); fi; done
  log "inference: $n_held cars; $(wc -l < "$WORK/chunks_kept.txt" | tr -d ' ') kept from chunks done at another size; the rest in ${#chunks[@]} chunks of up to $size on 2 GPUs; integration control alongside on the CPU"
  if ! isdone integration; then
    ( "$PY" "$HERE/integrate.py" "$RAW" "$WORK/ids_held.txt" --out "$RES/integration_control.jsonl" \
        > "$STATE/integration.log" 2>&1 && mark integration || log "integration control failed (see state/integration.log)" ) &
    ipid=$!
  fi
  for attempt in 1 2; do
    worker 0 "${even[@]}" & w0=$!
    okw=0; [ ${#odd[@]} -gt 0 ] && { worker 1 "${odd[@]}" || okw=1; }
    wait "$w0" || okw=1
    [ "$okw" -eq 0 ] && break
    [ "$attempt" -eq 2 ] && fail "inference failed twice"
  done
  [ -n "${ipid:-}" ] && wait "$ipid"
  : > "$RES/predictions.jsonl"   # only chunks marked done; every held-out car exactly once
  for m in "$STATE"/infer_c*.done; do k=$(basename "$m" .done); cat "$RES/predictions_${k#infer_}.jsonl" >> "$RES/predictions.jsonl"; done
  got=$(grep -o '"run": "[^"]*"' "$RES/predictions.jsonl" | sort | uniq | wc -l | tr -d ' ')
  [ "$got" -eq "$n_held" ] && [ "$(wc -l < "$RES/predictions.jsonl" | tr -d ' ')" -eq "$n_held" ] \
    || fail "predictions: $(wc -l < "$RES/predictions.jsonl" | tr -d ' ') rows, $got distinct cars, expected $n_held each"
  log "inference: $(wc -l < "$RES/predictions.jsonl" | tr -d ' ') prediction rows"
  mark infer
fi
isdone integration || { "$PY" "$HERE/integrate.py" "$RAW" "$WORK/ids_held.txt" --out "$RES/integration_control.jsonl" \
  > "$STATE/integration.log" 2>&1 && mark integration || fail "integration control"; }
if ! isdone repeat; then
  log "repeat control: 3 runs on $(wc -l < "$WORK/ids_repeat.txt" | tr -d ' ') cars"
  for k in 1 2 3; do
    isdone "repeat_r$k" && continue
    gpu=$(( (k - 1) % 2 ))
    predict "$gpu" "$WORK/ids_repeat.txt" "$WORK/repeat/r$k" "$RES/repeat_r$k.jsonl" > "$STATE/repeat_r$k.log" 2>&1 \
      && mark "repeat_r$k" || fail "repeat control run $k"
  done
  mark repeat
fi

# 9. Results bundle, then wait for the operator to copy it off and destroy the instance
if ! isdone done; then
  cp "$WORK/outputs/train/train_command.txt" "$RES/" 2>/dev/null
  cp -r "$WORK/outputs/train/hydra" "$RES/" 2>/dev/null
  cp "$WORK/stats/scaling_factors.pkl" "$RES/" 2>/dev/null
  "$PY" "$HERE/pilot_measure.py" train-log "$WORK/outputs/train/train_stdout.log" > "$RES/train_timing.json" 2>/dev/null
  cp "$STATE/events.log" "$RES/"
  rsync -a "$RES/" "$COPY/results/" 2>/dev/null || cp -r "$RES/." "$COPY/results/"
  log "results: $(ls "$COPY/results" | wc -l | tr -d ' ') files in $COPY/results; running time $(running_s) s"
  mark done
  log "FULLRUN DONE"
fi
waited=0
while [ ! -f "$STATE/collected" ]; do
  [ "$LOCAL" = "1" ] && break
  sleep 60; waited=$((waited + 60))
  if [ "$waited" -ge $(( ${COLLECT_WAIT_H:-3} * 3600 )) ]; then self_stop "done, not collected after ${COLLECT_WAIT_H:-3} h"; break; fi
done
