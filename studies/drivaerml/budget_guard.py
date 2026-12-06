"""Watch one Vast.ai instance: destroy it when spend reaches the cap, alert when it is paused.

Live, through Vast's own CLI (the key stays in the CLI's config, set by Vishnu with
`vastai set api-key`; this script never reads, prints or saves it):

    python studies/drivaerml/budget_guard.py --cli --instance <id> --cap <dollars>

Live, through the REST API with the key in the environment (never printed or saved):

    VAST_API_KEY=... python studies/drivaerml/budget_guard.py --instance <id> --cap <dollars>

After the instance is destroyed, confirm the charges have stopped (instance gone, credit unchanged
over 10 minutes):

    python studies/drivaerml/budget_guard.py --cli --instance <id> --confirm-stopped

Dry run (no key, no network; replays a timeline of made-up snapshots):

    python studies/drivaerml/budget_guard.py --replay studies/drivaerml/guard_scenario.json --cap 100

Rules:
- Spend = the larger of two readings: account credit when the guard started, plus any top-ups (a
  rise in credit of more than $1 between polls), minus credit now
  (counts compute, disk and download, whatever Vast bills; GET /api/v0/users/current), and the
  instance's hourly rate added up over time (in case the credit balance updates late). While the
  instance is paused that rate is its disk cost (storage_total_cost), not dph_total: Vast keeps
  showing the full dph_total for an outbid instance but bills it disk only (seen 2026-12-06).
  A restarted guard takes --start-credit and --accrued so it keeps both totals.
- The guard destroys the instance (DELETE /api/v0/instances/<id>/) when spend plus a margin reaches
  the cap. The margin is two polling intervals at the instance's current hourly rate, so the cap
  holds even if one poll is late.
- Paused means Vast wants the instance running but it is not (an outbid interruptible instance).
  A paused instance still bills disk. The guard alerts at once, and again after 2 hours paused with
  the choice that is Vishnu's: raise the bid within the cap, or destroy and restart elsewhere from
  the copied checkpoint. It never makes that choice itself. After 24 hours paused it alerts again:
  Vishnu's rule is that a paused run must not sit for more than a day.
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
    actual, intended = inst.get("actual_status"), inst.get("intended_status")
    # We never stop the instance on purpose (only destroy it), so any other state is a pause. When Vast
    # outbids an interruptible instance it reports intended "stopped", actual "exited" (seen 2026-12-06).
    paused = actual not in (None, "running", "loading", "created")  # None: just created, no status yet
    full_rate = float(inst.get("dph_total") or 0.0)
    # A paused instance bills disk only, but Vast keeps showing the full dph_total for it (seen
    # 2026-12-06: dph_total stayed $3.119 while outbid). storage_total_cost is the disk part of it.
    rate = full_rate
    if paused and inst.get("storage_total_cost") is not None:
        rate = float(inst["storage_total_cost"])
    if state.get("prev") is not None:
        prev_t, prev_rate = state["prev"]
        # The status can change at any moment between two polls: charge the gap at the higher rate.
        state["accrued"] = state.get("accrued", 0.0) + max(prev_rate, rate) * (t - prev_t) / 3600
    state["prev"] = (t, rate)
    # Auto top-up (Vishnu's account adds $50 below $25): a rise in credit is money added, not spend
    # coming back. Count it, so "credit at start - credit now" stays the spend.
    last_credit = state.get("last_credit")
    if last_credit is not None and snap["credit"] > last_credit + 1.0:
        added = snap["credit"] - last_credit
        state["topups"] = state.get("topups", 0.0) + added
        actions.append(("alert", f"credit rose by ${added:.2f} (a top-up); counted as added money, not as spend"))
    state["last_credit"] = snap["credit"]
    spend = max(state["start_credit"] + state.get("topups", 0.0) - snap["credit"], state.get("accrued", 0.0))
    margin = 2 * full_rate * interval_s / 3600  # full rate: a paused instance can restart before the next poll
    actions.append(("info", f"spend ${spend:.2f} of ${cap:.2f}; rate ${rate:.3f}/h; status {actual}"))

    if spend + margin >= cap:
        actions.append(("destroy", f"spend ${spend:.2f} + margin ${margin:.2f} reaches the ${cap:.2f} cap"))
        return actions, state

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
        if hours >= 24 and not state.get("pause_day_sent"):
            state["pause_day_sent"] = True
            actions.append(("alert", f"paused {hours:.1f} h, more than a day: tell Vishnu, do not let it sit"))
    elif state.get("paused_since") is not None:
        hours = (t - state["paused_since"]) / 3600
        actions.append(("alert", f"instance running again after {hours:.1f} h paused"))
        state["paused_since"] = None
        state["pause_day_sent"] = False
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


class VastCLI:
    """The same calls through Vast's own CLI, so the key never leaves the CLI's config."""

    def __init__(self, exe="vastai"):
        self.exe = exe

    def _run(self, *args):
        done = subprocess.run([self.exe, *args, "--raw"], capture_output=True, text=True, timeout=120)
        if done.returncode != 0:
            raise RuntimeError(f"vastai {' '.join(args[:2])} failed with exit code {done.returncode}")
        return json.loads(done.stdout)

    def credit(self):
        return float(self._run("show", "user")["credit"])

    def instance(self, instance_id):
        body = self._run("show", "instance", str(instance_id))
        inst = body.get("instances", body) if isinstance(body, dict) else body
        return inst[0] if isinstance(inst, list) else inst

    def instance_ids(self):
        body = self._run("show", "instances")
        rows = body.get("instances", body) if isinstance(body, dict) else body
        return {int(r["id"]) for r in rows}

    def snapshot(self, instance_id):
        try:
            return {"t": time.time(), "credit": self.credit(), "instance": self.instance(instance_id)}
        except Exception as e:  # never let one bad poll kill the guard
            print(f"poll failed: {type(e).__name__}: {e}", flush=True)
            return {"t": time.time(), "credit": None, "instance": None}

    def destroy(self, instance_id):
        # -y: without it the CLI asks "are you sure?", gets no answer and aborts (seen 2026-12-06).
        done = subprocess.run([self.exe, "destroy", "instance", str(instance_id), "-y"],
                              capture_output=True, text=True, timeout=120)
        time.sleep(5)
        if instance_id in self.instance_ids():  # never trust the exit code alone: check it is gone
            raise RuntimeError(f"instance {instance_id} still on the account after destroy "
                               f"(exit {done.returncode}: {done.stdout.strip()[-80:]})")
        return {"destroyed": instance_id}


def confirm_stopped(vast, instance_id, wait_s=600):
    """Instance gone from the account, and credit unchanged over wait_s seconds."""
    gone = instance_id not in vast.instance_ids()
    c0 = vast.credit()
    print(f"instance {instance_id} gone from the account: {gone}; credit now ${c0:.4f}", flush=True)
    time.sleep(wait_s)
    c1 = vast.credit()
    same = abs(c1 - c0) < 0.005
    print(f"credit after {wait_s // 60} min: ${c1:.4f} ({'unchanged: charges have stopped' if same else 'STILL FALLING'})")
    return 0 if gone and same else 1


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
    ap.add_argument("--cap", type=float, help="dollars, as approved by Vishnu")
    ap.add_argument("--cli", action="store_true", help="use Vast's CLI (vastai) instead of the REST API")
    ap.add_argument("--confirm-stopped", action="store_true", help="check the destroyed instance stopped billing")
    ap.add_argument("--instance", type=int)
    ap.add_argument("--start-credit", type=float,
                    help="credit before the rental, so a restarted guard still counts what was already spent")
    ap.add_argument("--accrued", type=float,
                    help="dollars an earlier guard already added up for this instance (for a restarted guard)")
    ap.add_argument("--interval", type=int, default=300, help="seconds between polls (default 300)")
    ap.add_argument("--alert-cmd", help="command run with the alert text as its last argument")
    ap.add_argument("--replay", type=pathlib.Path, help="dry run: replay snapshots from this JSON file")
    args = ap.parse_args()
    if args.cap is None and not args.confirm_stopped:
        sys.exit("--cap is required")
    if args.replay:
        return replay(args.replay, args.cap, args.interval)
    if args.instance is None:
        sys.exit("live mode needs --instance")
    if args.cli:
        vast = VastCLI()
    else:
        key = os.environ.get("VAST_API_KEY")
        if not key:
            sys.exit("live mode needs --cli, or VAST_API_KEY in the environment")
        vast = Vast(key)
    if args.confirm_stopped:
        return confirm_stopped(vast, args.instance)
    state = {"start_credit": args.start_credit} if args.start_credit is not None else {}
    if args.accrued is not None:
        state["accrued"] = args.accrued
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
