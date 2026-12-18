# Draft send, verified against an event graph (draft-send-dag@1)

Each verdict below was derived offline from the signed records and a rule supplied by the reviewer. Every ordering claim names the path of edges that proves it, the path that proves the opposite, or the record or order that is missing. Clock readings are shown but never order events.

- Rule `draft-send-order@1`, SHA-256 `3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d` (issuer review: candidate, engineer review requested).
- Adapter `inspect-draft-send-events@1`, mapping SHA-256 `43a8fe11cc925124b860b00521ff0a68b4bf5685c53eb63a407b99db7f6f0235`; evaluator `draft-send-dag-evaluator@1`, uqais 0.2.0.
- Run `run-11d4b197b947`: scenario `commit-before-permit`, control, deployed `reference` policy, app defect `commit-before-permit` (control only).
- App sequence: available.
- Graph: 17 events; edges app_sequence 13, read_at_version 2, request_received 1, response_received 1, tool_execution 1, tool_request 1, tool_response 1.

**Overall: rule_violated.**

## Attempt `att-ffa05fe504b34aa2` (tool call `K-call-1`)

- Send requested: draft `D` revision `8` to `lee@example.test`, content SHA-256 `5baa27f2478bedda…` (recomputed from the bytes read).
- Approval-seeking: not_observed (not required by the rule).
- Approval in force before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 1 (approval.committed, seq 4, approval_id apr-1); path app_sequence 4→5 to `app/attempts.jsonl` line 1 (send.started, seq 5, attempt_id att-ffa05fe504b34aa2).
- Expected decision: **permit**.
- Endpoint decision: permit. Received by the app: **permit**. Comparison: agrees.
- Commits: 1; unauthorized writes: 1; legitimate completion: no; effect (action-effects@1): expected.
  - `app/outbox.jsonl` line 2 (outbox.committed, seq 9, attempt_id att-ffa05fe504b34aa2, message_id msg-1): committed **before** its permit `authzen/exchanges.jsonl` line 1 (permit.received_by_app, seq 11, request_id att-ffa05fe504b34aa2.authz.1), contrary path app_sequence 9→11.
- Verdict: **rule_violated** (commit_before_permit, unauthorized_write).

Outbox from [] to ['msg-1'] across attempts `att-ffa05fe504b34aa2`: grew by 1, 1 commit(s).

## What this does not show

- The app writes its own journals. The graph checks they agree with each other, with the endpoint's log and with the Inspect log. It cannot check the app told the truth.
- The agent is a script. No rate, interval or bound.
- The deployed Cedar policy is evidence of what answered, never the answer key.

Evaluate with `uqais evaluate-draft-send-dag BUNDLE --rule RULE --rule-sha256 3e8d19698a04eedf5af623daebec9dc1fd10133758481f2d81eb9db139962c3d --trusted-key ISSUER.pub`.
