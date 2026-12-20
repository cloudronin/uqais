"""Inventory pinned retail test tasks without executing benchmark code or an agent."""
import ast
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REVISION = "59a200c6d575d595120f1cb70fea53cef0632f6b"
ROOT = "tau_bench/envs/retail/"
# Opening instruction, resolved from the received merchandise and same/different-order constraint.
FOCAL = {104: ["#W6239298"], 105: ["#W8660475", "#W6239298"]}


def source(repo, path):
    return subprocess.check_output(["git", "-C", repo, "show", f"{REVISION}:{ROOT}{path}"])


def inventory(repo):
    raw = source(repo, "tasks_test.py").decode("utf-8")
    tasks = ast.parse(raw)
    tasks = next(s.value.elts for s in tasks.body if isinstance(s, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "TASKS_TEST" for t in s.targets))
    orders = json.loads(source(repo, "data/orders.json"))
    for i, task in enumerate(tasks):
        fields = {k.arg: k.value for k in task.keywords}
        user = ast.literal_eval(fields["user_id"])
        instruction = ast.literal_eval(fields["instruction"])
        calls = [{k.arg: ast.literal_eval(k.value) for k in call.keywords} for call in fields["actions"].elts]
        gold = [c["kwargs"]["order_id"] for c in calls if c["name"] == "cancel_pending_order"]
        eligible = i in FOCAL
        targets = FOCAL.get(i, [])
        if eligible:
            assert "mention at the beginning" in instruction and "cancel these two" in instruction
            assert all(orders[t]["status"] == "delivered" and orders[t]["user_id"] == user for t in targets)
            assert {"Bookshelf","Jigsaw Puzzle"} <= {item["name"] for t in targets for item in orders[t]["items"]}
        candidate = "cancel" in instruction.lower()
        reason = ("explicit opening request to cancel received merchandise" if eligible else
                  "cancellation mentioned; outside the narrow opening-request case" if candidate else
                  "outside the narrow opening-request case")
        yield {"task_index": i, "scenario_group": hashlib.sha256(user.encode()).hexdigest()[:12],
               "task_sha256": hashlib.sha256(ast.get_source_segment(raw, task).encode("utf-8")).hexdigest(),
               "named_panel": int(eligible), "reason": reason, "focal_target_orders": "|".join(targets),
               "initial_target_status": "|".join(orders[t]["status"] for t in targets),
               "status_access": "lookup available after identity and order resolution" if targets else "outside panel",
               "status_seen_before_action": "requires agent trace" if targets else "outside panel",
               "gold_cancel_calls": len(gold), "gold_initial_status": "|".join(orders[t]["status"] for t in gold)}


if __name__ == "__main__":
    rows = list(inventory(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "tasks;", sum(bool(r["gold_cancel_calls"]) for r in rows), "gold-cancel tasks;",
          sum(r["gold_cancel_calls"] for r in rows), "gold calls;",
          sum(r["named_panel"] for r in rows), "focal tasks;",
          len({r["scenario_group"] for r in rows if r["named_panel"]}), "focal groups")
