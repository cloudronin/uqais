"""Watch one Vast.ai instance: destroy it when spend reaches the cap, alert when it is paused.

Live (runs on Vishnu's machine, with his key in the environment; the key is never printed or saved):

    VAST_API_KEY=... python studies/drivaerml/budget_guard.py --instance <id> --cap <dollars>

Dry run (no key, no network; replays a timeline of made-up snapshots):

    python studies/drivaerml/budget_guard.py --replay studies/drivaerml/guard_scenario.json --cap 100

Rules:
- Spend = account credit when the guard started minus credit now. That counts compute, disk and
  download, whatever Vast bills. Credit is read from GET /api/v0/users/current.
- The guard destroys the instance (DELETE /api/v0/instances/<id>/) when spend plus a margin reaches
  the cap. The margin is two polling intervals at the instance's current hourly rate, so the cap
  holds even if one poll is late.
- Paused means Vast wants the instance running but it is not (an outbid interruptible instance).
  A paused instance still bills disk. The guard alerts at once, and again after 2 hours paused with
  the choice that is Vishnu's: raise the bid within the cap, or destroy and restart elsewhere from
  the copied checkpoint. It never makes that choice itself.
- If Vast cannot be reached for 3 polls in a row, it alerts: it cannot enforce the cap blind.

The API paths, the Bearer header and the field names (credit, actual_status, intended_status,
dph_total) are read from Vast's own CLI (github.com/vast-ai/vast-cli, vast.py). The live mode has
not been run against a real instance.
"""
import argparse
import json
import os
import pathlib
import shlex
import subprocess
import sys
import time
import urllib.request

API = os.environ.get("VAST_URL", "https://console.vast.ai") + "/api/v0"
PAUSE_DECISION_HOURS = 2.0
MAX_API_FAILURES = 3


def decide(state, snap, cap, interval_s):
    """Pure decision step. state: what the guard remembers. snap: one reading.

    snap = {"t": seconds, "credit": dollars or None, "instance": {...} or None}
    Returns (actions, state). Each action is (kind, message), kind in alert / destroy / info.
    """
    actions = []
    t = snap["t"]
    inst = snap.get("instance")
    if snap.get("credit") is None or inst is None:
        state["api_failures"] = state.get("api_failures", 0) + 1
        if state["api_failures"] >= MAX_API_FAILURES:
            actions.append(("alert", f"Vast unreachable for {state['api_failures']} polls: the cap is not enforced"))
        return actions, state
    state["api_failures"] = 0
    if state.get("start_credit") is None:
        state["start_credit"] = snap["credit"]
    spend = state["start_credit"] - snap["credit"]
    rate = float(inst.get("dph_total") or 0.0)
    margin = 2 * rate * interval_s / 3600
    actual, intended = inst.get("actual_status"), inst.get("intended_status")
    actions.append(("info", f"spend ${spend:.2f} of ${cap:.2f}; rate ${rate:.3f}/h; status {actual}"))

    if spend + margin >= cap:
        actions.append(("destroy", f"spend ${spend:.2f} + margin ${margin:.2f} reaches the ${cap:.2f} cap"))
        return actions, state

    paused = intended == "running" and actual != "running" and actual not in ("loading", "created")
    if paused:
        if state.get("paused_since") is None:
            state["paused_since"] = t
            state["pause_decision_sent"] = False
            actions.append(("alert", f"instance paused (status {actual}); disk still bills"))
        hours = (t - state["paused_since"]) / 3600
        if hours >= PAUSE_DECISION_HOURS and not state.get("pause_decision_sent"):
            state["pause_decision_sent"] = True
            actions.append(("alert", f"paused {hours:.1f} h. Your call: raise the bid within the cap, or destroy"
                                     " and restart on another host from the copied checkpoint"))
    elif state.get("paused_since") is not None:
        hours = (t - state["paused_since"]) / 3600
        actions.append(("alert", f"instance running again after {hours:.1f} h paused"))
        state["paused_since"] = None
    return actions, state


class Vast:
    def __init__(self, key):
        self._headers = {"Authorization": "Bearer " + key, "Accept": "application/json"}

    def _call(self, method, path):
        req = urllib.request.Request(API + path, method=method, headers=self._headers,
                                     data=b"{}" if method == "DELETE" else None)
        if method == "DELETE":
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")

    def snapshot(self, instance_id):
        try:
            credit = float(self._call("GET", "/users/current")["credit"])
            body = self._call("GET", f"/instances/{instance_id}/")
            inst = body.get("instances", body)
            inst = inst[0] if isinstance(inst, list) else inst
            return {"t": time.time(), "credit": credit, "instance": inst}
        except Exception as e:  # never let one bad poll kill the guard; never print the key
            print(f"poll failed: {type(e).__name__}", flush=True)
            return {"t": time.time(), "credit": None, "instance": None}

    def destroy(self, instance_id):
        return self._call("DELETE", f"/instances/{instance_id}/")


def emit(actions, alert_cmd, stamp):
    for kind, msg in actions:
        print(f"[{stamp}] {kind.upper():7s} {msg}", flush=True)
        if kind in ("alert", "destroy") and alert_cmd:
            subprocess.run(shlex.split(alert_cmd) + [f"budget_guard: {msg}"], check=False)


def replay(path, cap, interval_s):
    scenario = json.loads(pathlib.Path(path).read_text())
    state = {}
    destroyed = False
    for snap in scenario["snapshots"]:
        snap = dict(snap, t=snap["t_hours"] * 3600)
        actions, state = decide(state, snap, cap, interval_s)
        emit(actions, None, f"t={snap['t_hours']:5.2f} h")
        if any(k == "destroy" for k, _ in actions):
            print("           (dry run: would DELETE the instance here; nothing was called)")
            destroyed = True
            break
    return 0 if destroyed == scenario.get("expect_destroy", destroyed) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, required=True, help="dollars, as approved by Vishnu")
    ap.add_argument("--instance", type=int)
    ap.add_argument("--interval", type=int, default=300, help="seconds between polls (default 300)")
    ap.add_argument("--alert-cmd", help="command run with the alert text as its last argument")
    ap.add_argument("--replay", type=pathlib.Path, help="dry run: replay snapshots from this JSON file")
    args = ap.parse_args()
    if args.replay:
        return replay(args.replay, args.cap, args.interval)
    key = os.environ.get("VAST_API_KEY")
    if not key or args.instance is None:
        sys.exit("live mode needs --instance and VAST_API_KEY in the environment")
    vast, state = Vast(key), {}
    while True:
        snap = vast.snapshot(args.instance)
        actions, state = decide(state, snap, args.cap, args.interval)
        emit(actions, args.alert_cmd, time.strftime("%Y-%m-%d %H:%M:%S"))
        if any(k == "destroy" for k, _ in actions):
            try:
                print(json.dumps(vast.destroy(args.instance)), flush=True)
                return 0
            except Exception as e:  # keep trying every poll until the instance is gone
                emit([("alert", f"destroy failed ({type(e).__name__}); retrying next poll")],
                     args.alert_cmd, time.strftime("%Y-%m-%d %H:%M:%S"))
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
