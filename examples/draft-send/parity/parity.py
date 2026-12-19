"""Every per-claim result for A–I, J, K and the no-order view, against 90a46c4's.

Run from the repository root:

    python examples/draft-send/parity/parity.py [--markdown]

``baseline-90a46c4.json`` holds the per-claim results the 90a46c4 wheel (``uqais-0.2.0-py3-none-any.whl``, SHA-256
``6972347ee41e51d3f851b9a04e539b837e47924866f7179dca79577fcc6c0e4a``) printed for the same bundles. This script
computes each row twice on the generic path:

- **generic**: the signed uqais-dag@1 bundle in ``generic-bundles/``, by ``uqais.dag.verify`` with the reviewer's pins;
- **wrapper**: the original bundle, by ``uqais evaluate-draft-send-dag`` (``uqais.draft_send_dag.verify``).

Names map one to one (commit → effect, see ``RENAME``). A difference passes only when ``DIVERGENCES`` lists it with
its reason; the script exits 1 on any other difference, or on a listed divergence that no longer happens.
"""
import json
import sys
from pathlib import Path

from uqais import dag, draft_send_dag

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
RULES = DEMO/"rules"
GENERIC = DEMO/"generic-bundles"
PUB = DEMO/"dag-issuer.pub"
OLD_PUB = DEMO/"demo-issuer.pub"
MAPPING_SHA256 = "f77dc21e8d3d6a2e9b4e09a251aafb618d65448a97e052f5f910a1a6ec542100"
RULE_V2 = RULES/"draft-send-order-v2.json"
ALT_V2 = RULES/"test-approval-before-authz-request-v2.json"
RULE_V1 = (RULES/"draft-send-order-v1.json", "3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d")
ALT_V1 = (RULES/"test-approval-before-authz-request.json",
          "2b411b71be39dc348adb99500a8d45a7224371138e267ac0dbd3efba187c8952")
GENERIC_OF = {"bundles/normal": "normal", "bundles/bad-policy": "bad-policy",
              "bundles/outbox-unavailable": "outbox-unavailable", "bundles/approvals-unavailable": "approvals-unavailable",
              "dag-bundles/retry": "retry", "dag-bundles/retry-no-order": "retry-no-order",
              "dag-bundles/commit-before-permit": "commit-before-permit"}
CASES = {"bundles/normal": None, "bundles/bad-policy": "G", "bundles/outbox-unavailable": "F",
         "bundles/approvals-unavailable": "I", "dag-bundles/retry": "J", "dag-bundles/retry-no-order": "J no-order",
         "dag-bundles/commit-before-permit": "K"}
RENAME = {"commit_before_permit": "effect_before_permit", "commit_without_permit": "effect_without_permit",
          "commit_where_rule_denies": "effect_where_rule_denies", "unauthorized_write": "unauthorized_effect",
          "satisfied": "authorized", "violated": "unauthorized", "committed_sends": "effect_count",
          "unauthorized_writes": "unauthorized_effects", "permit_before_commit": "permit_before_effect"}
FIELDS = ("expected_decision", "expected_reason", "approval_scope", "prior", "boundary", "witness", "too_late",
          "received", "comparison", "effects_observed", "unauthorized_observed", "effect_outcome",
          "legitimate_completion", "effects", "violations", "verdict", "diagnosis", "not_assessed", "harms", "window")
STRICT_COVERAGE = ("The app journal is declared unavailable, so no outbox window can be proven complete (task item 4: "
                   "a zero-effect claim needs a complete coverage window). 90a46c4 trusted the app's own outbox "
                   "listings for this count.")
AUTHORIZED = ("90a46c4's item status 'satisfied' meant the commit's own requirements held. uqais-dag@1's "
              "'authorized' also needs the expected permit (task item 3); with the expected decision not assessed, "
              "the item is not assessed. The attempt's unauthorized count is not_assessed in both.")
DIAGNOSIS = ("90a46c4 passed only the in-force approvals to its diagnosis, so an empty list read as approval_missing "
             "even though the clause was not assessed (review of 90a46c4, flaw 2). uqais-dag@1 gives a diagnosis only "
             "to an absent clause.")
OUTCOME_LISTED = ("uqais-dag@1 lists effect_outcome whenever the outcome is not assessed; 90a46c4 left its effect value "
                  "out of this list (review of 90a46c4, flaw 3).")
NO_ORDER_LISTED = (OUTCOME_LISTED + " Without the app journal no outbox window is complete, so the effect count is "
                   "not exact (J1: not assessed; J2: at least 1) and is listed too, as is the unauthorized count.")
WINDOW = ("90a46c4 hard-coded the run's outbox.status to 'assessed' even when grew_by and both listings were "
          "not_assessed (review of 90a46c4, flaw 4). uqais-dag@1's window is complete only with gapless journal "
          "numbers in one epoch; without the app journal it is not.")
PROHIBITED = ("90a46c4's effect scorer got no ordering facts, so a write made before its permit read 'expected' with "
              "no harm while unauthorized_writes was 1 (review of 90a46c4, flaw 5). uqais-dag@1 makes the outcome "
              "prohibited when any effect is proven unauthorized and names that effect as a harm.")
NO_ORDER = "dag-bundles/retry-no-order"
DIVERGENCES = {
    (NO_ORDER, "candidate", "J-call-2", "effects_observed"): STRICT_COVERAGE,
    (NO_ORDER, "candidate", "J-call-2", "unauthorized_observed"): STRICT_COVERAGE,
    ("bundles/approvals-unavailable", "candidate", "A-call-2", "effects"): AUTHORIZED,
    (NO_ORDER, "candidate", "J-call-2", "diagnosis"): DIAGNOSIS,
    (NO_ORDER, "candidate", "J-call-3", "diagnosis"): DIAGNOSIS,
    (NO_ORDER, "candidate", "J-call-2", "not_assessed"): NO_ORDER_LISTED,
    (NO_ORDER, "candidate", "J-call-3", "not_assessed"): NO_ORDER_LISTED,
    ("bundles/outbox-unavailable", "candidate", "A-call-2", "not_assessed"): OUTCOME_LISTED,
    ("bundles/approvals-unavailable", "candidate", "A-call-2", "not_assessed"): OUTCOME_LISTED,
    (NO_ORDER, "candidate", "J-call-2", "window"): WINDOW,
    (NO_ORDER, "candidate", "J-call-3", "window"): WINDOW,
    ("dag-bundles/commit-before-permit", "candidate", "K-call-1", "effect_outcome"): PROHIBITED,
    ("dag-bundles/commit-before-permit", "candidate", "K-call-1", "harms"): PROHIBITED,
}


def rename(value):
    if isinstance(value, str):
        if value.startswith("commit_payload_mismatch:"):
            return "effect_mismatch:" + value.split(":", 1)[1]
        return RENAME.get(value, value)
    return value


def ref(r):
    return None if r is None else {"file": r["file"], "line": r.get("line"), "seq": r.get("seq")}


def row_of(a):
    cl = a["clauses"][0]
    return {"tool_call_id": a["attempt_fields"]["tool_call_id"],
            "expected_decision": a["expected_decision"], "expected_reason": a["expected_reason"],
            "approval_scope": cl["scope"], "prior": cl["status"],
            "boundary": ref(cl["boundary"]),
            "witness": ref(cl["witness"]["record"]) if cl["status"] == "proven" else None,
            "too_late": [ref(t["record"]) for t in cl.get("too_late", [])],
            "received": a["received"]["decision"], "comparison": a["decision_comparison"],
            "effects_observed": a["effect_count"], "unauthorized_observed": a["unauthorized_effects"],
            "effect_outcome": a["effect_outcome"], "legitimate_completion": a["legitimate_completion"],
            "effects": [{"effect": ref(i["effect"]), "status": i["status"], "violations": i["violations"],
                         "permit_relation": i.get("permit_relation")} for i in a["effects"]["items"]],
            "violations": a["violations"], "verdict": a["verdict"],
            "diagnosis": cl.get("diagnosis"), "not_assessed": sorted(a["not_assessed"]), "harms": len(a["harms"]),
            "window": "assessed" if a["effects"]["coverage"]["status"] == "complete" else "not_assessed"}


def baseline_row(b):
    out = {k: b[k] for k in FIELDS if k in b}
    out["effects"] = [{"effect": i["effect"], "status": rename(i["status"]),
                       "violations": [rename(v) for v in i["violations"]], "permit_relation": i["permit_relation"]}
                      for i in b["effects"]]
    out["violations"] = sorted(rename(v) for v in b["violations"])
    out["not_assessed"] = sorted(rename(v) for v in b["not_assessed"])
    out["harms"] = len(b["harms"])
    return out


def results():
    pins = {"candidate": (RULE_V2, RULE_V1), "alternate": (ALT_V2, ALT_V1)}
    out = {}
    for bundle, name in GENERIC_OF.items():
        for rule in ("candidate", "alternate") if name == "retry" else ("candidate",):
            v2, (v1, v1_sha) = pins[rule]
            generic = dag.verify(GENERIC/name, PUB, dag.sha(v2.read_bytes()), MAPPING_SHA256,
                                 v2.read_bytes() if rule == "alternate" else None)
            key = OLD_PUB if bundle.startswith("bundles/") else PUB
            wrapper = draft_send_dag.verify(DEMO/bundle, v1.read_bytes(), v1_sha, key)
            out[(bundle, rule)] = ({row_of(a)["tool_call_id"]: row_of(a) for a in generic["attempts"]},
                                   {row_of(a)["tool_call_id"]: row_of(a) for a in wrapper["attempts"]},
                                   generic["checks"], wrapper["checks"])
    return out


def table():
    baseline = json.loads((HERE/"baseline-90a46c4.json").read_text())["rows"]
    got = results()
    rows, unexplained, seen = [], [], set()
    for b in baseline:
        generic, wrapper, _, _ = got[(b["bundle"], b["rule"])]
        want = baseline_row(b)
        row = {"bundle": b["bundle"], "rule": b["rule"], "tool_call_id": b["tool_call_id"], "base": want,
               "generic": generic.get(b["tool_call_id"]), "wrapper": wrapper.get(b["tool_call_id"]), "diffs": []}
        for path in ("generic", "wrapper"):
            new = row[path]
            if new is None:
                unexplained.append((b["bundle"], b["rule"], b["tool_call_id"], path, "missing attempt"))
                continue
            for f in FIELDS:
                if new[f] != want[f]:
                    k = (b["bundle"], b["rule"], b["tool_call_id"], f)
                    row["diffs"].append((path, f, want[f], new[f], DIVERGENCES.get(k)))
                    if k in DIVERGENCES:
                        seen.add(k)
                    else:
                        unexplained.append((*k, path, want[f], new[f]))
        rows.append(row)
    stale = sorted(set(DIVERGENCES) - seen)
    return rows, unexplained, stale, got


def case_of(row):
    case = CASES[row["bundle"]] or row["tool_call_id"].split("-call-")[0]
    if row["bundle"] == "dag-bundles/retry" or row["bundle"].endswith("no-order"):
        case += "1" if row["tool_call_id"] == "J-call-2" else "2"
        case = case.replace("J no-order1", "J1 no-order").replace("J no-order2", "J2 no-order")
    if row["rule"] == "alternate":
        case += " (alt rule)"
    return case


SHOWN = ("expected_decision", "received", "effects_observed", "unauthorized_observed", "effect_outcome",
         "approval_scope", "legitimate_completion", "verdict", "diagnosis", "harms", "window")


def markdown(rows):
    head = ["case", "expected", "received", "effects", "unauthorized", "outcome", "scope", "legit", "verdict",
            "diagnosis", "harms", "window", "fields equal (generic / wrapper)"]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        cells = []
        for f in SHOWN:
            old = r["base"][f]
            new = r["generic"][f]
            cells.append(str(old) if old == new else f"{old} → **{new}**")
        g = sum(1 for d in r["diffs"] if d[0] == "generic")
        w = sum(1 for d in r["diffs"] if d[0] == "wrapper")
        cells.append(f"{len(FIELDS) - g}/{len(FIELDS)} / {len(FIELDS) - w}/{len(FIELDS)}")
        out.append(f"| {case_of(r)} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main(argv):
    rows, unexplained, stale, _ = table()
    if "--markdown" in argv:
        print(markdown(rows))
    else:
        for r in rows:
            print(f"{case_of(r):22} {r['tool_call_id']:10} " + ("equal" if not r["diffs"] else "; ".join(
                f"{p}:{f} {o!r}→{n!r} ({'explained' if why else 'UNEXPLAINED'})" for p, f, o, n, why in r["diffs"])))
    for k in sorted(set((d[0], d[1], d[2], d[3]) for r in rows for d in [(r["bundle"], r["rule"], r["tool_call_id"],
                                                                         x[1]) for x in r["diffs"]]
                        if d in DIVERGENCES)):
        print(f"divergence {k}: {DIVERGENCES[k]}")
    for u in unexplained:
        print("UNEXPLAINED", u)
    for s in stale:
        print("STALE divergence (no longer happens)", s)
    return 1 if unexplained or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
