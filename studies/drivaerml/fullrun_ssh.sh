#!/usr/bin/env bash
# Reach the full-run host over SSH, with the key made for this run (fullrun_launch.sh put its public
# half on the host). Runs on Vishnu's machine.
#
#   studies/drivaerml/fullrun_ssh.sh addr      <instance> <key>            # prints "ip port"
#   studies/drivaerml/fullrun_ssh.sh events    <instance> <key> [lines]    # the host's progress log
#   studies/drivaerml/fullrun_ssh.sh pull      <instance> <key> <local-dir> # copies, results, progress log
#   studies/drivaerml/fullrun_ssh.sh collected <instance> <key>            # tell the host the copy is done
#   studies/drivaerml/fullrun_ssh.sh moneystop <instance> <key> <why>      # stop training: money trigger hit
#   studies/drivaerml/fullrun_ssh.sh stoplimit <instance> <key> <hours>    # new running-time limit (hours)
#
# moneystop writes state/money_stop; fullrun.sh checks for it every 15 s, ends training, and scores
# the last save as "stopped by budget" (the frozen rule in split.json). Writing it twice is harmless.
#
# The progress log and the copies never hold a loss value. Results (with drag) exist only after the
# checkpoint is fixed.
set -uo pipefail
CMD="${1:?usage: fullrun_ssh.sh addr|events|pull|collected|moneystop|stoplimit <instance> <key> [...]}"
I="${2:?instance id}"; KEY="${3:?private key file}"
KNOWN="$(dirname "$KEY")/uqais_vast_e_known_hosts"

read -r IP PORT <<< "$(vastai show instance "$I" --raw 2>/dev/null | python3 -c '
import json, sys
d = json.load(sys.stdin); d = d[0] if isinstance(d, list) else d
p = (d.get("ports") or {}).get("2222/tcp") or [{}]
print(d.get("public_ipaddr") or "-", p[0].get("HostPort") or "-")' 2>/dev/null || echo "- -")"
[ "$IP" != "-" ] && [ "$PORT" != "-" ] || { echo "no address for instance $I (not running, or port 2222 not mapped)" >&2; exit 2; }
# ServerAlive: a bump can cut the host off mid-copy without closing the connection; without these,
# ssh (and the rsync over it) waits forever (seen 2026-12-07: a pull hung 1.5 h after bump 27).
SSH=(ssh -i "$KEY" -p "$PORT" -o BatchMode=yes -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new
     -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o UserKnownHostsFile="$KNOWN" -o LogLevel=ERROR)

case "$CMD" in
  addr) echo "$IP $PORT" ;;
  events) "${SSH[@]}" "root@$IP" "tail -n ${4:-20} /root/e/state/events.log" ;;
  pull)
    L="${4:?local dir}"; mkdir -p "$L/copied"
    rsync -a --partial -e "${SSH[*]}" "root@$IP:/root/e/copied/" "$L/copied/" \
      && rsync -a -e "${SSH[*]}" "root@$IP:/root/e/state/events.log" "$L/events.log" \
      && echo "pulled at $(date -u +%H:%M:%SZ): $(du -sh "$L/copied" | cut -f1)" ;;
  collected) "${SSH[@]}" "root@$IP" "date -u > /root/e/state/collected" && echo "host told: collected" ;;
  moneystop)
    WHY="${4:?why}"; WHY="${WHY//[^A-Za-z0-9 .,:;\$()=+_-]/}"   # one line, no quotes; it sits in '...' below
    "${SSH[@]}" "root@$IP" "cd /root/e/state || exit 1
      if [ -f train.done ]; then echo 'training already done; nothing to stop'; exit 0; fi
      if [ ! -f money_stop ]; then
        echo '$WHY' > money_stop.tmp && mv money_stop.tmp money_stop || exit 1
        echo \"OPERATOR [\$(date -u +%Y-%m-%dT%H:%M:%SZ)] money stop written: \$(head -1 money_stop)\" >> events.log
      fi
      echo \"host has state/money_stop: \$(head -1 money_stop)\"" ;;
  stoplimit)
    H="${4:?hours}"; [[ "$H" =~ ^[0-9]+(\.[0-9]+)?$ ]] || { echo "hours must be a number" >&2; exit 1; }
    "${SSH[@]}" "root@$IP" "cd /root/e/state || exit 1
      echo '$H' > stop_running_h.tmp && mv stop_running_h.tmp stop_running_h || exit 1
      echo \"OPERATOR [\$(date -u +%Y-%m-%dT%H:%M:%SZ)] running-time limit set to $H h (state/stop_running_h)\" >> events.log
      echo \"host has state/stop_running_h: \$(cat stop_running_h) h\"" ;;
  *) echo "unknown command $CMD" >&2; exit 1 ;;
esac
