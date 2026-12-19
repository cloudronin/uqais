# Attempts verified against an event graph (uqais-dag@1)

Each verdict below was derived offline from the signed native records, the developer's mapping and a rule the reviewer pins. Every ordering claim names the path of edges that proves it, the path that proves the opposite, or what is missing. Clock readings are kept as data and never order events.

- Rule `draft-send-order@2`, SHA-256 `067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d`: attempt `send.started`, clauses `approval`, effect `outbox.committed`.
- Mapping `draft-send-events@2`, SHA-256 `a8742070460ac741f1e26d2fda03c2f90e7559889a724109115c9098383bbca0`; evaluator `uqais-dag-evaluator@1`, uqais 0.2.0.
- Source `approvals` (draft-send app (approval store)): 1 file(s).
- Source `attempts` (draft-send app): 1 file(s).
- Source `drafts` (draft-send app): 1 file(s).
- Source `endpoint` (AuthZEN endpoint processes (pdp.py), one log per endpoint): 3 file(s).
- Source `exchanges` (draft-send app (AuthZEN client)): 1 file(s).
- Source `fixtures` (draft-send app): 1 file(s).
- Source `hooks` (draft-send app (test harness synchronization points)): 1 file(s).
- Source `inspect` (Inspect (the eval log)): 1 file(s).
- Source `outbox` (draft-send app (outbox)): 1 file(s).
- Journal `app` (the draft-send app process (app.py Journal.next)): 14 numbers, 1–14, gapless, 1 epoch(s).
- Graph: 17 events; edges app_sequence 13, read_at_version 2, request_received 1, response_received 1, send_request 1, send_response 1, tool_execution 1.

**Overall: rule_violated.**

## Attempt `att-ffa05fe504b34aa2`

- Attempt record: `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-ffa05fe504b34aa2,seq=5]`, app 5).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 1 (`approval.committed[approval_id=apr-1,seq=4]`, app 4); path app_sequence 4→5 to `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-ffa05fe504b34aa2,seq=5]`, app 5).
- Expected decision: **permit**.
- Decision received: **permit**. Comparison: agrees.
- Effects `outbox.committed`: 1 (exact); coverage complete; unauthorized 1; outcome expected; legitimate completion no.
  - `app/outbox.jsonl` line 2 (`outbox.committed[message_id=msg-1,seq=9]`, app 9): unauthorized; it came **before** its permit `authzen/exchanges.jsonl` line 1 (`decision.received[request_id=att-ffa05fe504b34aa2.authz.1,seq=11]`, app 11), contrary path app_sequence 9→11.
- Verdict: **rule_violated** (effect_before_permit, unauthorized_effect).

## What this does not show

- Each source's authority wrote its own records. The graph checks that they agree with one another; it cannot check that any authority told the truth.
- No rate, interval or bound.

Verify with `uqais dag verify BUNDLE --rule-sha256 067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d --mapping-sha256 a8742070460ac741f1e26d2fda03c2f90e7559889a724109115c9098383bbca0 --trusted-key ISSUER.pub`.
