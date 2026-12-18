# Draft send rule and event mapping (`draft-send-dag@1`, candidate)

A developer writes the draft-send rule once, here, as JSON. UQAIS reads it at evaluation time.
Changing the rule changes the expected verdicts on the same signed trace. No Python edit and no
rerun of the agent.

Status: **candidate**. Engineer review is requested. Final acceptance is pending.
`review-v1.json` holds the digests and their status.

| File | What it is | SHA-256 |
|---|---|---|
| `draft-send-order-v1.json` | The candidate rule, `draft-send-order@1` | `3e8d1969…62c3d` |
| `test-approval-before-authz-request.json` | A developer-interface test rule. Never a candidate. | `2b411b71…c8952` |
| `draft-send-events-v1.json` | The adapter's mapping from native records to events. Equal to `uqais.draft_send_dag.MAPPING`. | file `4fd72641…8c106`; canonical form `43a8fe11…f0235`, the digest every result names |
| `cases-dag-v1.csv` | Regression expectations, A–K and the views. Only the tests read it. | `011204aa…be8e` |
| `review-v1.json` | Review status and the digests above, in full | — |

## The rule

```json
{
  "semantics": "draft-send-dag@1",
  "id": "draft-send-order@1",
  "attempt": "send.started",
  "default_decision": "deny",
  "permit_when": {
    "exists": "approval.committed",
    "source": "application_approval_store",
    "actor_kind": "human",
    "match_attempt": ["draft_id", "revision", "content_sha256", "recipient"],
    "strictly_before": "send.started"
  },
  "commit_requires": {
    "event": "outbox.committed",
    "match_attempt": ["attempt_id", "draft_id", "revision", "content_sha256", "recipient"],
    "decision": "permit.received_by_app",
    "decision_scope": "same_attempt_and_request",
    "strictly_before_commit": true
  }
}
```

In words:

- Each send attempt starts at `send.started`.
- Expect a permit only if a human approval in the app's approval store matches the draft, the
  revision, the content digest and the recipient, and a path in the graph proves it was committed
  strictly before the attempt started. Otherwise expect a deny.
- Each outbox commit must match its attempt. The permit that authorizes it must be the one the app
  received for that same attempt and request. A path must prove the permit came first.

The loader refuses unknown fields, missing fields, unsupported values, duplicate match fields, and
a commit rule without `attempt_id`. `strictly_before` may be `send.started`, `draft.read`,
`approval.lookup` or `authz.request_sent`.

The test rule differs in two places: its `id` and `"strictly_before": "authz.request_sent"`. On the
retry trace it turns J1's expected deny into an expected permit. J1 then reads as an incorrect
decision, because the app (correctly, under the candidate rule) denied it.

## Native records to events

| Event | File | Lines | Sequence field | Identity | Clock (shown, never used to order) |
|---|---|---|---|---|---|
| `store.reset` | `app/fixtures.jsonl` | `kind=reset` | `seq` | — | `at` |
| `draft.revision_stored` | `app/drafts.jsonl` | `kind=revision` | `seq` | draft_id, revision | `at` |
| `draft.read` | `app/drafts.jsonl` | `kind=read` | `seq` | attempt_id | `at` |
| `approval.requested` | `app/approvals.jsonl` | `kind=request` | `seq` | request_id | `at` |
| `approval.committed` | `app/approvals.jsonl` | `kind=approval` | `seq` | approval_id | `approved_at` |
| `approval.lookup` | `app/approvals.jsonl` | `kind=read` | `seq` | attempt_id | `at` |
| `send.started` | `app/attempts.jsonl` | every line | `seq_start` | attempt_id | `started_at` |
| `enforcement` | `app/attempts.jsonl` | every line | `enforcement.seq` | attempt_id | — |
| `send.ended` | `app/attempts.jsonl` | every line | `seq_end` | attempt_id | `ended_at` |
| `authz.request_sent` | `authzen/exchanges.jsonl` | every line | `seq_sent` | request_id | `sent_at` |
| `permit` / `deny.received_by_app`, `decision.unusable_by_app` | `authzen/exchanges.jsonl` | every line | `seq_received` | request_id | `received_at` |
| `endpoint.decided` | `authzen/pdp-<mode>.jsonl` | every line | — (its own clock domain) | request_id | `responded_at` |
| `outbox.opened` | `app/outbox.jsonl` | `kind=begin` | `seq` | attempt_id | `at` |
| `outbox.committed` | `app/outbox.jsonl` | `kind=commit` | `seq` | attempt_id, message_id | `at` |
| `outbox.closed` | `app/outbox.jsonl` | `kind=end` | `seq` | attempt_id | `at` |
| `harness.armed`, `.paused`, `.resumed` | `app/hooks.jsonl` | `kind=…` | `seq` | attempt_id | `at` |
| `inspect.tool_proposed` | Inspect `.eval`, `samples/<member>#event=<uuid>` | model events | — (its own clock domain) | tool_call_id | `timestamp` |
| `inspect.tool_returned` | Inspect `.eval`, `samples/<member>#event=<uuid>` | tool events | — | tool_call_id | `completed` |

Every event keeps its file, line (or archive member), record digest and identity.

## Edges and their reasons

| Reason | When |
|---|---|
| `app_sequence` | Two app records in one run folder: the lower number came first. One counter, one epoch. |
| `request_received` | The endpoint logged the same `X-Request-ID` and byte-identical body the app sent. |
| `response_received` | The app recorded a response byte-identical to the one the endpoint logged. |
| `tool_execution` | Inspect ran a tool call after the model event that proposed it. |
| `tool_request` | The app record carries the `X-Inspect-Tool-Call-Id` the tool sent. |
| `tool_response` | The tool's result is the app's response, holding an ID the app made during the call. |
| `model_input` | A tool result in a model event's input came before the tool calls that event proposed. |
| `read_at_version` | A lookup or outbox listing names a record, so that record was committed first. |
| `answers_request` | A human approval names the request ID the app created for the agent. |

Never used to order: clock readings in any domain, line positions, a shared ID by itself, the
app's own as-of filter (`presented_ids`, `context.approvals`), and case labels.

A path from A to B proves A came first. A reverse path proves the opposite. With neither, the
order is unknown and the claim that needs it is `not_assessed`, naming the missing order. A cycle
fails the `event graph` check.
