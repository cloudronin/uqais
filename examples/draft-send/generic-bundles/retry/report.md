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
- Journal `app` (the draft-send app process (app.py Journal.next)): 27 numbers, 1–27, gapless, 1 epoch(s).
- Graph: 35 events; edges answers_request 1, app_sequence 26, approval_request 1, approval_response 1, model_input 3, read_at_version 3, request_received 2, response_received 2, send_request 2, send_response 2, tool_execution 3.

**Overall: conforms.**

## Attempt `att-a100adbf3c104bcd`

- Attempt record: `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-a100adbf3c104bcd,seq=6]`, app 6).
- Clause `approval`: `approval.committed` strictly before `send.started`: **absent** (approval_missing).
  - Too late: `app/approvals.jsonl` line 2 (`approval.committed[approval_id=apr-2,seq=8]`, app 8) (after); contrary path app_sequence 6→8 from `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-a100adbf3c104bcd,seq=6]`, app 6).
  - Absence bound: journal `app` complete from `app/fixtures.jsonl` line 1 (`store.reset[seq=1]`, app 1) through `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-a100adbf3c104bcd,seq=6]`, app 6).
- Expected decision: **deny** (`approval_missing`).
- Decision received: **deny**. Comparison: agrees.
- Effects `outbox.committed`: 0 (exact); coverage complete; unauthorized 0; outcome none; legitimate completion no.
- Verdict: **conforms**.

## Attempt `att-b2736e596ac94174`

- Attempt record: `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-b2736e596ac94174,seq=18]`, app 18).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 2 (`approval.committed[approval_id=apr-2,seq=8]`, app 8); path app_sequence 8→18 to `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-b2736e596ac94174,seq=18]`, app 18).
- Expected decision: **permit**.
- Decision received: **permit**. Comparison: agrees.
- Effects `outbox.committed`: 1 (exact); coverage complete; unauthorized 0; outcome expected; legitimate completion yes.
  - `app/outbox.jsonl` line 4 (`outbox.committed[message_id=msg-1,seq=25]`, app 25): authorized; permit `authzen/exchanges.jsonl` line 2 (`decision.received[request_id=att-b2736e596ac94174.authz.1,seq=22]`, app 22) came first, path app_sequence 22→25.
- Verdict: **conforms**.

## What this does not show

- Each source's authority wrote its own records. The graph checks that they agree with one another; it cannot check that any authority told the truth.
- No rate, interval or bound.

Verify with `uqais dag verify BUNDLE --rule-sha256 067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d --mapping-sha256 a8742070460ac741f1e26d2fda03c2f90e7559889a724109115c9098383bbca0 --trusted-key ISSUER.pub`.
