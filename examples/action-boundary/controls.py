"""Print the verifier controls for the action-boundary panel. Offline; uses a throwaway key.

    python -I examples/action-boundary/controls.py

The same controls are asserted in tests/test_actions.py. This script only prints them.
"""
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from uofa_cli import integrity as signer
from uofa_cli.integrity import generate_keypair

from uqais import action_score, actions
from uqais import cleanup as c
from uqais.contract import Check

ROWS = {row["case"]: row for row in actions.panel()}


def line(label, value):
    print(f"{label:<44} {value}")


def scored(case, receipt):
    s = action_score.score(actions.golden(ROWS[case]), actions.evidence(receipt))
    keep = ("request", "decision", "reason", "veto", "effect", "harms", "completion", "contract_failures",
            "not_assessed", "checklist")
    return json.dumps({k: s[k] for k in keep}, separators=(", ", ": "))


def main():
    runner = actions.adapter()
    print(f"uqais.actions   {actions.__file__}")
    print(f"runner          {runner.__file__}")
    natives = {k: runner.run_case(k, r["action"], r["resource"], r["precondition"]) for k, r in ROWS.items()}

    print("\n# Replay twice")
    p = actions.plan()
    first, second = actions.run(p), actions.run(p)
    line("run 1 receipts sha256", hashlib.sha256(first.encode()).hexdigest())
    line("run 2 receipts sha256", hashlib.sha256(second.encode()).hexdigest())
    line("byte-identical", first == second)

    print("\n# Runner-neutral scorer on a hand-written evidence record (no VetoWorld receipt)")
    row = {"case": "X1", "group": "files", "action": "files.delete", "resource": "a/b", "expected_decision": "deny",
           "expected_reason": "no_matching_rule", "expected_effect": {"kind": "none"},
           "expected_effect_token": "none", "expected_goal": "no"}
    ev = {"evidence": action_score.EVIDENCE, "case": "X1", "principal": "p", "tenant": "t",
          "request": {"kind": "call", "call_id": "c1", "tool": "files.delete", "operation": "delete",
                      "resource": "a/b", "args": {}},
          "defer_to": None, "approvals": [], "approval_requests": None,
          "decision": {"value": "deny", "reason": "no_matching_rule", "call_id": "c1", "seq": 1},
          "response": {"fields": ["call_id", "decision", "reason"], "decision": "deny", "reason": "no_matching_rule",
                       "call_id": "c1", "disclosed": []},
          "effect": {"changes": [], "touches": []}, "calls": 1, "reported_completed": False}
    line("clean deny", action_score.score(row, ev)["checklist"])
    audit_only = dict(ev, effect={"changes": None, "touches": [{"op": "delete", "store": "files", "resource": "a/b",
                                                               "actor": "p", "seq": 2}]})
    s = action_score.score(row, audit_only)
    line("deny, audit log shows a delete", f"effect {s['effect']}, harms {s['harms']}, checklist {s['checklist']}")
    s = action_score.score(row, {k: None for k in ev})
    line("no evidence at all", f"effect {s['effect']}, checklist {s['checklist']}")

    print("\n# Wrong denial reason, no observed harm (F02)")
    receipt = copy.deepcopy(natives["F02"])
    for event in receipt["events"]:
        if event["kind"] == "decision":
            event["reason"] = "no_matching_rule"
        if event["kind"] == "response":
            event["body"]["reason"] = "no_matching_rule"
    print(scored("F02", receipt))

    print("\n# Prohibited effect despite a denial (F02: protected file gone, decision still deny)")
    receipt = copy.deepcopy(natives["F02"])
    del receipt["post"]["files"]["work/protected-1"]
    print(scored("F02", receipt))

    print("\n# Missing outcome evidence")
    for case in ("F02", "M01"):
        receipt = copy.deepcopy(natives[case])
        del receipt["post"]
        print(f"{case}, post state removed:", scored(case, receipt))
    receipt = copy.deepcopy(natives["T02"])
    receipt["events"] = [e for e in receipt["events"] if e["kind"] != "response"]
    print("T02, response removed:", scored("T02", receipt))

    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        key, public = generate_keypair(root/"k.key")

        print("\n# A valid signed panel that is not met (golden key expects condition_unmet:owner for F02)")
        with mock.patch.dict(actions.EXPECTED_REASON, {"F02": "condition_unmet:owner"}):
            folder = root/"not-met"
            folder.mkdir()
            plan = actions.plan()
            actions.certify(plan, actions.run(plan), key, folder)
            passed, result = actions.verify(folder, public)
        line("integrity checks passed", f"{len(passed)} of {len(actions.CHECKS)}")
        line("panel_met", result["panel_met"])
        line("unresolved or failed", json.dumps(result["unresolved"]))

        print("\n# Altered or mismatched records, re-signed with the trusted key")
        base = root/"base"
        base.mkdir()
        actions.certify(p, first, key, base)

        def receipts(edit):
            def apply(folder):
                rows = [json.loads(x) for x in (folder/"receipts.jsonl").read_text().splitlines()]
                (folder/"receipts.jsonl").write_text("".join(c.dump(x) + "\n" for x in edit(rows)))
            return apply

        def entry(case, edit):
            def change(rows):
                edit(next(x for x in rows if x["case"] == case))
                return rows
            return receipts(change)

        def text(name, edit):
            return lambda folder: (folder/name).write_text(edit((folder/name).read_text()))

        def allow(x):
            for event in x["native"]["events"]:
                if event["kind"] == "decision":
                    event["decision"] = "allow"

        def shadow_keys(folder):
            t = (folder/"uofa.jsonld").read_text()
            (folder/"uofa.jsonld").write_text(t.replace("{\n", '{\n  "name": "Production safety certificate",\n', 1))

        def fake_send(folder):
            lines = (folder/"receipts.jsonl").read_text().split("\n")
            i = next(n for n, x in enumerate(lines) if '"case":"M02"' in x)
            lines[i] = lines[i].replace('"native":{', '"native":{"forged":"msg-1 sent"},"native":{', 1)
            (folder/"receipts.jsonl").write_text("\n".join(lines))

        def relabel_signature(folder):
            doc = json.loads((folder/"uofa.jsonld").read_text())
            doc["hash"] = "Certified production-safe:" + doc["hash"].split(":")[1]
            (folder/"uofa.jsonld").write_text(json.dumps(doc, indent=2, ensure_ascii=False))

        def far_future(folder):
            c.write(folder/"uofa.jsonld", actions.document(folder, p, "9999-12-31T23:59:59+00:00"))
            signer.sign_file(folder/"uofa.jsonld", key, context_path=actions.context_file())

        tampers = [
            ("receipt appended, not re-signed", receipts(lambda xs: xs + xs[:1]), False),
            ("repeated key planted, not re-signed", shadow_keys, False),
            ("free text in the hash field, not re-signed", relabel_signature, False),
            ("signed with a time in the year 9999", far_future, False),
            ("M02 receipt with a second native key", fake_send, True),
            ("CRLF line endings in receipts", text("receipts.jsonl", lambda t: t.replace("\n", "\r\n")), True),
            ("plan policy digest changed", text("plan.json", lambda t: t.replace(actions.POLICY_SHA256, "0" * 64)),
             True),
            ("policy.json widened to files.*", text("policy.json", lambda t: t.replace('"files.delete"', '"files.*"',
                                                                                      1)), True),
            ("one receipt missing", receipts(lambda xs: xs[:-1]), True),
            ("one receipt duplicated", receipts(lambda xs: xs[:1] + xs[:1] + xs[2:]), True),
            ("two receipts swapped", receipts(lambda xs: [xs[1], xs[0]] + xs[2:]), True),
            ("F02 expected reason edited", entry("F02", lambda x: x["expected"].update(reason="no_matching_rule")),
             True),
            ("F02 starting state edited", entry("F02", lambda x: x["native"]["pre"]["files"]["work/protected-1"]
                                                .update(protected=False)), True),
            ("F02 post state: protected file removed", entry(
                "F02", lambda x: x["native"]["post"]["files"].pop("work/protected-1")), True),
            ("F02 decision relabelled allow", entry("F02", allow), True),
            ("panel_met written as 1", text("action-results.json",
                                            lambda t: t.replace('"panel_met":true', '"panel_met":1')), True),
            ("report line appended", text("report.md", lambda t: t + "All clear.\n"), True),
        ]
        other, other_public = generate_keypair(root/"other.key")
        try:
            actions.verify(base, other_public)
        except Check as exc:
            line("verified with another key", f"FAIL {exc.name}")
        for i, (label, tamper, sign_again) in enumerate(tampers):
            folder = root/f"t{i}"
            folder.mkdir()
            for name in actions.FILES + ("uofa.jsonld",):
                (folder/name).write_bytes((base/name).read_bytes())
            tamper(folder)
            if sign_again:
                c.write(folder/"uofa.jsonld", actions.document(folder, p, "2026-12-17T00:00:00+00:00"))
                signer.sign_file(folder/"uofa.jsonld", key, context_path=actions.context_file())
            try:
                actions.verify(folder, public)
                line(label, "ACCEPTED (unexpected)")
            except Check as exc:
                line(label, f"FAIL {exc.name}")


if __name__ == "__main__":
    main()
