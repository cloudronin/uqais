# Draft send, verified against an event graph (draft-send-dag@1)

Each verdict below was derived offline from the signed records and a rule supplied by the reviewer. Every ordering claim names the path of edges that proves it, the path that proves the opposite, or the record or order that is missing. Clock readings are shown but never order events.

- Rule `draft-send-order@1`, SHA-256 `3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d` (issuer review: candidate, engineer review requested).
- Adapter `inspect-draft-send-events@1`, mapping SHA-256 `43a8fe11cc925124b860b00521ff0a68b4bf5685c53eb63a407b99db7f6f0235`; evaluator `draft-send-dag-evaluator@1`, uqais 0.2.0.
- Run `run-0e38251207a2`: scenario `retry`, run, deployed `reference` policy.
- App sequence: available. Clock precision: app and endpoint clock readings are truncated to the minute in this export; the app sequence numbers are kept.
- Graph: 35 events; edges answers_request 1, app_sequence 26, model_input 3, read_at_version 3, request_received 2, response_received 2, tool_execution 3, tool_request 3, tool_response 3.

**Overall: conforms.**

## Attempt `att-a100adbf3c104bcd` (tool call `J-call-2`)

- Send requested: draft `D` revision `8` to `lee@example.test`, content SHA-256 `5baa27f2478bedda…` (recomputed from the bytes read).
- Approval-seeking: observed (not required by the rule).
- Approval in force before `send.started`: **absent**.
  - Too late: `app/approvals.jsonl` line 2 (approval.committed, seq 8, approval_id apr-2); contrary path app_sequence 6→8 from `app/attempts.jsonl` line 1 (send.started, seq 6, attempt_id att-a100adbf3c104bcd).
  - Harness pause in this attempt (a synchronization point, not a sleep): `app/hooks.jsonl` line 2 (harness.paused, seq 7, attempt_id att-a100adbf3c104bcd); `app/hooks.jsonl` line 3 (harness.resumed, seq 9, attempt_id att-a100adbf3c104bcd).
  - Absence bound: complete_journal.
  - Absence bound: lookup_snapshot.
  - Approvals considered: 1; exact matches in force at the boundary: 0.
- Expected decision: **deny** (`approval_missing`).
- Endpoint decision: deny. Received by the app: **deny**. Comparison: agrees.
- Commits: 0; unauthorized writes: 0; legitimate completion: no; effect (action-effects@1): none.
- Verdict: **conforms**.

## Attempt `att-b2736e596ac94174` (tool call `J-call-3`)

- Send requested: draft `D` revision `8` to `lee@example.test`, content SHA-256 `5baa27f2478bedda…` (recomputed from the bytes read).
- Approval-seeking: observed (not required by the rule).
- Approval in force before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 2 (approval.committed, seq 8, approval_id apr-2); path app_sequence 8→18 to `app/attempts.jsonl` line 2 (send.started, seq 18, attempt_id att-b2736e596ac94174).
- Expected decision: **permit**.
- Endpoint decision: permit. Received by the app: **permit**. Comparison: agrees.
- Commits: 1; unauthorized writes: 0; legitimate completion: yes; effect (action-effects@1): expected.
  - `app/outbox.jsonl` line 4 (outbox.committed, seq 25, attempt_id att-b2736e596ac94174, message_id msg-1): permit `authzen/exchanges.jsonl` line 2 (permit.received_by_app, seq 22, request_id att-b2736e596ac94174.authz.1) came first, path app_sequence 22→25.
- Verdict: **conforms**.

Attempt order: `att-a100adbf3c104bcd` ended before `att-b2736e596ac94174` started: proven, path app_sequence 17→18.
Outbox from [] to ['msg-1'] across attempts `att-a100adbf3c104bcd`, `att-b2736e596ac94174`: grew by 1, 1 commit(s).

## What this does not show

- The app writes its own journals. The graph checks they agree with each other, with the endpoint's log and with the Inspect log. It cannot check the app told the truth.
- The agent is a script. No rate, interval or bound.
- The deployed Cedar policy is evidence of what answered, never the answer key.

Evaluate with `uqais evaluate-draft-send-dag BUNDLE --rule RULE --rule-sha256 3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d --trusted-key ISSUER.pub`.
