#!/usr/bin/env bash
# Rent the approved host for the full run and start fullrun.sh on it. Runs on Vishnu's machine with
# Vast's CLI set up by him; this script never reads or prints the account key.
#
#   studies/drivaerml/fullrun_launch.sh <uqais-commit> <ssh-public-key-file> [pilot-spend]
#
# Rules (Vishnu, 2026-12-06):
# - Only machine 156634, 2 GPUs, interruptible at a $2.90/h bid. If it is not listed, or its minimum
#   bid is above $2.90, rent nothing and ask. Never raise the bid.
# - Stop line $108 for all of E, counting the pilot. The guard runs at $108 minus the pilot spend.
# - The host must finish training early enough to pay for inference and the controls: training
#   stops at TRAIN_STOP_RUNNING_H hours of running time, worked out below and printed.
# - Copies come off over SSH with a key made for this run only. Only its public half goes to the
#   host (an sshd on container port 2222). The private half stays on this machine.
#
# After it prints the instance id, start at once:
#   python studies/drivaerml/budget_guard.py --cli --instance <id> --cap <guard cap printed below>
set -euo pipefail
COMMIT="${1:?usage: fullrun_launch.sh <uqais-commit> <ssh-public-key-file> [pilot-spend]}"
PUBKEY_FILE="${2:?usage: fullrun_launch.sh <uqais-commit> <ssh-public-key-file> [pilot-spend]}"
PILOT_SPEND="${3:-1.37}"
MACHINE=156634
BID=2.90
DISK_GB=800
IMAGE="nvidia/cuda:12.8.1-base-ubuntu24.04"

command -v vastai >/dev/null || { echo "vastai is not installed" >&2; exit 1; }
PUBKEY="$(cat "$PUBKEY_FILE")"
case "$PUBKEY" in ssh-ed25519\ *|ssh-rsa\ *) ;; *) echo "$PUBKEY_FILE is not an SSH public key" >&2; exit 1 ;; esac

# Budget arithmetic (inputs: the GPU cost pilot and the offer; see price_full_run.py)
read -r GUARD_CAP TRAIN_STOP_H RATE <<< "$(python3 -c "
stop_line, pilot = 108.0, float('$PILOT_SPEND')
rate = $BID + 0.19737 * $DISK_GB / 730          # bid + disk, \$/h
download = 404 * 0.002570                       # 484 cars x 835 MB, \$/GB
margin = 3.0                                    # paused disk time, billing lag
after_training_h = 145 * 79 / 2 / 3600 + 15 * 79 / 3600 + 0.05 + 0.5 + 0.5
# inference on 2 GPUs, repeat control, bundle, copy-off and teardown, safety
guard = stop_line - pilot
stop_h = (guard - margin - download) / rate - after_training_h
print(f'{guard:.2f} {stop_h:.2f} {rate:.3f}')")"
echo "rate \$$RATE/h; guard cap \$$GUARD_CAP (\$108 - \$$PILOT_SPEND pilot); training stops at $TRAIN_STOP_H h of running time"
echo "  = (\$$GUARD_CAP - \$3.00 margin - \$1.04 download) / \$$RATE/h - 2.98 h after training (inference, repeat control, copy-off, safety)"

offer="$(vastai search offers "machine_id=$MACHINE rentable=true" --interruptible --raw | python3 -c '
import json, sys
rows = [r for r in json.load(sys.stdin) if r.get("num_gpus") == 2]
if rows:
    r = min(rows, key=lambda r: r.get("min_bid") or 1e9)
    print(r["id"], r.get("min_bid"), r.get("gpu_name"), sep="\t")')"
[ -n "$offer" ] || { echo "machine $MACHINE has no 2-GPU offer listed. Rent nothing; ask Vishnu." >&2; exit 2; }
IFS=$'\t' read -r offer_id min_bid gpu <<< "$offer"
echo "offer $offer_id on machine $MACHINE: 2 x $gpu, minimum bid \$$min_bid/h"
python3 -c "import sys; sys.exit(0 if float('$min_bid') <= $BID else 1)" || {
  echo "minimum bid \$$min_bid/h is above \$$BID/h. Rent nothing; ask Vishnu." >&2; exit 3; }

ONSTART="set -x; export DEBIAN_FRONTEND=noninteractive
apt-get update -q && apt-get install -yq git curl rsync python3 ca-certificates libgl1 libxrender1 libx11-6 libxext6 libglib2.0-0 openssh-server
mkdir -p /root/.ssh /run/sshd && chmod 700 /root/.ssh
echo '$PUBKEY' > /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys
/usr/sbin/sshd -p 2222 -o PasswordAuthentication=no -o PermitRootLogin=prohibit-password
[ -d /root/uqais/.git ] || git clone -q https://github.com/cloudronin/uqais.git /root/uqais
git -C /root/uqais fetch -q origin && git -C /root/uqais checkout -q $COMMIT
TRAIN_STOP_RUNNING_H=$TRAIN_STOP_H bash /root/uqais/studies/drivaerml/fullrun.sh
sleep infinity"

vastai create instance "$offer_id" --image "$IMAGE" --disk "$DISK_GB" --bid_price "$BID" \
  --label uqais-e-fullrun --env '-p 2222:2222' --entrypoint bash --args -c "$ONSTART"
