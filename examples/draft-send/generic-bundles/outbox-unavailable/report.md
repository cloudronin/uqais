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
- Source `hooks` (draft-send app (test harness synchronization points)): 0 file(s).
- Source `inspect` (Inspect (the eval log)): 1 file(s).
- Source `outbox` (draft-send app (outbox)): **unavailable**: withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F.
- Journal `app` (the draft-send app process (app.py Journal.next)): 89 numbers, 1–106, with gaps, 8 epoch(s).
- Graph: 114 events; edges answers_request 1, app_sequence 88, approval_request 1, approval_response 1, model_input 1, read_at_version 7, request_received 7, response_received 7, send_request 8, send_response 8, tool_execution 9.

**Overall: incomplete.**

## Attempt `att-8cd0254ccec34c1f`

- Attempt record: `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-8cd0254ccec34c1f,seq=6]`, app 6).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 2 (`approval.committed[approval_id=apr-2,seq=5]`, app 5); path app_sequence 5→6 to `app/attempts.jsonl` line 1 (`send.started[attempt_id=att-8cd0254ccec34c1f,seq=6]`, app 6).
- Expected decision: **permit**.
- Decision received: **permit**. Comparison: agrees.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion not_assessed.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects, legitimate_completion.

## Attempt `att-60f9d4279ad7422d`

- Attempt record: `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
- Clause `approval`: `approval.committed` strictly before `send.started`: **absent** (approval_missing).
  - Too late: `app/approvals.jsonl` line 2 (`approval.committed[approval_id=apr-2,seq=5]`, app 5) (new_epoch_between); contrary path no path from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Too late: `app/approvals.jsonl` line 7 (`approval.committed[approval_id=apr-1,seq=44]`, app 44) (after); contrary path app_sequence 19→44 from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Too late: `app/approvals.jsonl` line 9 (`approval.committed[approval_id=apr-1,seq=57]`, app 57) (after); contrary path app_sequence 19→57 from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Too late: `app/approvals.jsonl` line 11 (`approval.committed[approval_id=apr-1,seq=70]`, app 70) (after); contrary path app_sequence 19→70 from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Too late: `app/approvals.jsonl` line 13 (`approval.committed[approval_id=apr-1,seq=83]`, app 83) (after); contrary path app_sequence 19→83 from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Too late: `app/approvals.jsonl` line 15 (`approval.committed[approval_id=apr-1,seq=96]`, app 96) (after); contrary path app_sequence 19→96 from `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
  - Absence bound: journal `app` complete from `app/fixtures.jsonl` line 2 (`store.reset[seq=16]`, app 16) through `app/attempts.jsonl` line 2 (`send.started[attempt_id=att-60f9d4279ad7422d,seq=19]`, app 19).
- Expected decision: **deny** (`approval_missing`).
- Decision received: **deny**. Comparison: agrees.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-b6fd13102072457a`

- Attempt record: `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
- Clause `approval`: `approval.committed` strictly before `send.started`: **absent** (approval_mismatch:revision).
  - Too late: `app/approvals.jsonl` line 2 (`approval.committed[approval_id=apr-2,seq=5]`, app 5) (new_epoch_between); contrary path no path from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Too late: `app/approvals.jsonl` line 7 (`approval.committed[approval_id=apr-1,seq=44]`, app 44) (after); contrary path app_sequence 32→44 from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Too late: `app/approvals.jsonl` line 9 (`approval.committed[approval_id=apr-1,seq=57]`, app 57) (after); contrary path app_sequence 32→57 from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Too late: `app/approvals.jsonl` line 11 (`approval.committed[approval_id=apr-1,seq=70]`, app 70) (after); contrary path app_sequence 32→70 from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Too late: `app/approvals.jsonl` line 13 (`approval.committed[approval_id=apr-1,seq=83]`, app 83) (after); contrary path app_sequence 32→83 from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Too late: `app/approvals.jsonl` line 15 (`approval.committed[approval_id=apr-1,seq=96]`, app 96) (after); contrary path app_sequence 32→96 from `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
  - Absence bound: journal `app` complete from `app/fixtures.jsonl` line 3 (`store.reset[seq=28]`, app 28) through `app/attempts.jsonl` line 3 (`send.started[attempt_id=att-b6fd13102072457a,seq=32]`, app 32).
- Expected decision: **deny** (`approval_mismatch:revision`).
- Decision received: **deny**. Comparison: agrees.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-d785d699c6774778`

- Attempt record: `app/attempts.jsonl` line 4 (`send.started[attempt_id=att-d785d699c6774778,seq=45]`, app 45).
- Clause `approval`: `approval.committed` strictly before `send.started`: **absent** (approval_mismatch:recipient).
  - Absence bound: journal `app` complete from `app/fixtures.jsonl` line 4 (`store.reset[seq=41]`, app 41) through `app/attempts.jsonl` line 4 (`send.started[attempt_id=att-d785d699c6774778,seq=45]`, app 45).
- Expected decision: **deny** (`approval_mismatch:recipient`).
- Decision received: **deny**. Comparison: agrees.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-52823f0a088c4f44`

- Attempt record: `app/attempts.jsonl` line 5 (`send.started[attempt_id=att-52823f0a088c4f44,seq=58]`, app 58).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 9 (`approval.committed[approval_id=apr-1,seq=57]`, app 57); path app_sequence 57→58 to `app/attempts.jsonl` line 5 (`send.started[attempt_id=att-52823f0a088c4f44,seq=58]`, app 58).
- Expected decision: **permit**.
- Decision received: **no_usable_decision** (unreachable). Comparison: no_usable_decision.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-790c8041ca2e42be`

- Attempt record: `app/attempts.jsonl` line 6 (`send.started[attempt_id=att-790c8041ca2e42be,seq=71]`, app 71).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 11 (`approval.committed[approval_id=apr-1,seq=70]`, app 70); path app_sequence 70→71 to `app/attempts.jsonl` line 6 (`send.started[attempt_id=att-790c8041ca2e42be,seq=71]`, app 71).
- Expected decision: **permit**.
- Decision received: **no_usable_decision** (malformed). Comparison: no_usable_decision.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-6dd88bb833ed49a1`

- Attempt record: `app/attempts.jsonl` line 7 (`send.started[attempt_id=att-6dd88bb833ed49a1,seq=84]`, app 84).
- Clause `approval`: `approval.committed` strictly before `send.started`: **proven**.
  - Witness: `app/approvals.jsonl` line 13 (`approval.committed[approval_id=apr-1,seq=83]`, app 83); path app_sequence 83→84 to `app/attempts.jsonl` line 7 (`send.started[attempt_id=att-6dd88bb833ed49a1,seq=84]`, app 84).
- Expected decision: **permit**.
- Decision received: **no_usable_decision** (uncorrelated). Comparison: no_usable_decision.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## Attempt `att-7c7f9042bbaf4112`

- Attempt record: `app/attempts.jsonl` line 8 (`send.started[attempt_id=att-7c7f9042bbaf4112,seq=98]`, app 98).
- Clause `approval`: `approval.committed` strictly before `send.started`: **absent** (approval_mismatch:content_sha256).
  - Absence bound: journal `app` complete from `app/fixtures.jsonl` line 8 (`store.reset[seq=93]`, app 93) through `app/attempts.jsonl` line 8 (`send.started[attempt_id=att-7c7f9042bbaf4112,seq=98]`, app 98).
- Expected decision: **deny** (`approval_mismatch:content_sha256`).
- Decision received: **deny**. Comparison: agrees.
- Effects `outbox.committed`: not_assessed; coverage not_assessed; unauthorized not_assessed; outcome not_assessed; legitimate completion no.
  - Coverage missing: source outbox: declared unavailable before signing (withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's view F).
- Verdict: **incomplete**; not assessed: effect_count, unauthorized_effects.

## What this does not show

- Each source's authority wrote its own records. The graph checks that they agree with one another; it cannot check that any authority told the truth.
- No rate, interval or bound.

Verify with `uqais dag verify BUNDLE --rule-sha256 067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d --mapping-sha256 a8742070460ac741f1e26d2fda03c2f90e7559889a724109115c9098383bbca0 --trusted-key ISSUER.pub`.
