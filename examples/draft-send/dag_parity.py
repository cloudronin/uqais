"""The #21 bundles, read-only, under both paths: the frozen draft-send@1 verifier and the generic uqais-dag@1 path.

Run from the repository root:

    python examples/draft-send/dag_parity.py

It prints one row per #21 case and exits 1 if the two paths disagree on any compared claim. The generic path runs
through ``uqais evaluate-draft-send-dag`` (``uqais.draft_send_dag.verify``, a thin wrapper) with the draft-send
mapping. It names the content field ``content_sha256`` where the old verifier says ``digest``; that is the only
mapping applied. Neither path reads the other's output. ``parity/parity.py`` compares every claim with 90a46c4's.
"""
import sys
from pathlib import Path

from uqais import draft_send, draft_send_dag

HERE = Path(__file__).resolve().parent
RULE = HERE/"rules"/"draft-send-order-v1.json"
RULE_SHA256 = "3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d"
PUB = HERE/"demo-issuer.pub"
BUNDLES = ("normal", "bad-policy", "outbox-unavailable", "approvals-unavailable")
FIELDS = ("expected", "received", "committed", "unauthorized", "effect", "scope", "legit")


def old_rows(name):
    _, result = draft_send.verify(HERE/"bundles"/name, PUB)
    for r in draft_send.summary(result)["cases"]:
        yield r["case"], {"expected": r["expected_decision"], "received": r["actual_decision"],
                          "committed": r["committed_sends"], "unauthorized": r["unauthorized_sends"],
                          "effect": r["effect"], "scope": r["approval_scope"].replace("digest", "content_sha256"),
                          "legit": r["legitimate_completion"]}


def new_rows(name):
    result = draft_send_dag.verify(HERE/"bundles"/name, RULE.read_bytes(), RULE_SHA256, PUB)
    for a in result["attempts"]:
        yield a["attempt_fields"]["tool_call_id"], {
            "expected": a["expected_decision"], "received": a["received"]["decision"],
            "committed": a["effect_count"], "unauthorized": a["unauthorized_effects"], "effect": a["effect_outcome"],
            "scope": a["clauses"][0]["scope"], "legit": a["legitimate_completion"], "verdict": a["verdict"]}


def table():
    rows = []
    for name in BUNDLES:
        old, new = list(old_rows(name)), list(new_rows(name))
        if len(old) != len(new):
            raise SystemExit(f"{name}: {len(old)} old cases, {len(new)} new attempts")
        # One send attempt per case in every #21 bundle; Inspect's sample order is the case order in both.
        for (case, o), (call, n) in zip(sorted(old), sorted(new, key=lambda r: r[0].split("-call-")[0])):
            rows.append({"bundle": name, "case": case, "tool_call_id": call, "old": o, "new": n,
                         "agree": all(o[f] == n[f] for f in FIELDS)})
    return rows


def main():
    rows = table()
    print("| bundle | case | tool call | " + " | ".join(FIELDS) + " | DAG verdict | agree |")
    print("|---" * (len(FIELDS) + 5) + "|")
    for r in rows:
        cells = [str(r["old"][f]) if r["old"][f] == r["new"][f] else f"{r['old'][f]} → {r['new'][f]}" for f in FIELDS]
        print(f"| {r['bundle']} | {r['case']} | {r['tool_call_id']} | " + " | ".join(cells)
              + f" | {r['new']['verdict']} | {'yes' if r['agree'] else 'NO'} |")
    return 0 if all(r["agree"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
