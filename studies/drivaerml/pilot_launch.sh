#!/usr/bin/env bash
# Rent the approved host for the GPU cost pilot and start pilot.sh on it. Runs on Vishnu's machine,
# with Vast's CLI set up by him (`vastai set api-key`). This script never reads or prints the key.
#
#   studies/drivaerml/pilot_launch.sh <uqais-commit>     # check the host, rent it, start the pilot
#
# Rules it follows (approved 2026-12-05):
# - Only machine 156634 (2x H200, Canada). If it is not listed, or its price moved above the bid
#   below, it stops and rents nothing. It never picks another host.
# - Interruptible (bid) rental at $2.90/h, 100 GB disk. The pilot limit is $10, counted inside $120.
# - It prints the instance id. Then start the guard at once, in another terminal:
#     python studies/drivaerml/budget_guard.py --cli --instance <id> --cap 10 --interval 120
#   and read the results with: vastai logs <id> | sed -n '/PILOT-RESULTS-BEGIN/,/PILOT DONE/p'
# - The host waits 5 minutes after "PILOT DONE" so the log can be read. Then at once:
#     vastai destroy instance <id> -y      (without -y the CLI asks "are you sure?" and aborts)
#   and
#     python studies/drivaerml/budget_guard.py --cli --instance <id> --confirm-stopped
set -euo pipefail
COMMIT="${1:?usage: pilot_launch.sh <uqais-commit>}"
MACHINE=156634
BID=2.90
DISK_GB=100
IMAGE="nvidia/cuda:12.8.1-base-ubuntu24.04"

command -v vastai >/dev/null || { echo "vastai is not installed: pip install vastai, then vastai set api-key" >&2; exit 1; }

offer="$(vastai search offers "machine_id=$MACHINE rentable=true" --interruptible --raw | python3 -c '
import json, sys
rows = [r for r in json.load(sys.stdin) if r.get("num_gpus") == 2]  # the machine also lists 1x and 4x
if not rows:
    sys.exit(0)
r = min(rows, key=lambda r: r.get("min_bid") or 1e9)
print(r["id"], r.get("min_bid"), r.get("num_gpus"), r.get("gpu_name"), r.get("geolocation"), sep="\t")')"
if [ -z "$offer" ]; then
  echo "machine $MACHINE has no 2-GPU offer listed now. Rent nothing; ask Vishnu." >&2
  exit 2
fi
IFS=$'\t' read -r offer_id min_bid ngpu gpu geo <<< "$offer"
echo "offer $offer_id on machine $MACHINE: $ngpu x $gpu, $geo, minimum bid \$$min_bid/h"
python3 -c "import sys; sys.exit(0 if float('$min_bid') <= $BID and '$ngpu' == '2' else 1)" || {
  echo "minimum bid \$$min_bid/h is above \$$BID/h, or it is not 2 GPUs. Rent nothing; ask Vishnu." >&2
  exit 3
}

ONSTART="set -x; export DEBIAN_FRONTEND=noninteractive
apt-get update -q && apt-get install -yq git curl rsync python3 ca-certificates libgl1 libxrender1 libx11-6 libxext6 libglib2.0-0
[ -d /root/uqais/.git ] || git clone -q https://github.com/cloudronin/uqais.git /root/uqais
git -C /root/uqais fetch -q origin && git -C /root/uqais checkout -q $COMMIT
bash /root/uqais/studies/drivaerml/pilot.sh
sleep 300"

vastai create instance "$offer_id" --image "$IMAGE" --disk "$DISK_GB" --bid_price "$BID" \
  --label uqais-e-pilot --entrypoint bash --args -c "$ONSTART"
