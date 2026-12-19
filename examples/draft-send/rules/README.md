# Draft send rule and event mapping (candidate)

A developer writes the draft-send rule once, here, as JSON. UQAIS reads it at evaluation time.
Changing the rule changes the expected verdicts on the same signed trace. No Python edit and no
rerun of the agent.

Draft send now runs on the generic verifier, `uqais dag` (`uqais-dag@1`). It runs as one rule file
plus one mapping file, like any other workflow. Their formats are in `docs/dag-interface.md`.

Status: **candidate**. Engineer review is requested. Final acceptance is pending.
`review-v2.json` holds the digests and their status.

| File | What it is | SHA-256 |
|---|---|---|
| `draft-send-order-v2.json` | The candidate rule, `draft-send-order@2` (`uqais-dag-rule@1`) | `067df0d6…3c68d` |
| `test-approval-before-authz-request-v2.json` | A developer-interface test rule. Never a candidate. | `0ae1d231…6d1` |
| `draft-send-mapping-v2.json` | The mapping, `draft-send-events@2` (`uqais-dag-mapping@1`). The draft-send wrappers ship the same bytes as `uqais/draft_send_dag_mapping.json`. | `f77dc21e…2100` |
| `review-v2.json` | Review status and the digests above, in full | — |

## The rule (v2)

```json
{
  "format": "uqais-dag-rule@1",
  "id": "draft-send-order@2",
  "attempt": "send.started",
  "default": "deny",
  "permit_when": {"all": [
    {"name": "approval", "exists": "approval.committed", "where": {"approver_kind": "human"},
     "match_attempt": ["draft_id", "revision", "content_sha256", "recipient"],
     "strictly_before": "send.started"}
  ]},
  "effect": {"event": "outbox.committed",
             "match_attempt": ["attempt_id", "draft_id", "revision", "content_sha256", "recipient"],
             "decision": "permit"}
}
```

It says what `draft-send-order@1` said, clause for clause. The test rule differs only in its `id`
and in `"strictly_before": "authz.request_sent"`.

## The mapping (v2), in short

- **One journal**, `app`: the app's single counter. `store.reset` opens each epoch.
- **Sources**:
  - `fixtures`, `hooks`, `drafts`, `approvals`, `attempts` and `outbox`: the app's journals, ordered by `seq`,
    `seq_start`, `seq_end` or `enforcement.seq`;
  - `exchanges`: the AuthZEN client's records (`seq_sent`, `seq_received`), with the decision read by the
    `authzen-evaluation@1` codec;
  - `endpoint`: `authzen/pdp-*.jsonl`, with no journal;
  - `inspect`: `inspect/*.eval`, with no journal.
- **Pairs** that order across sources:
  - `tool_execution`, `model_input`: inside Inspect;
  - `send_request`, `send_response`, `approval_request`, `approval_response`: between Inspect and the app;
  - `request_received`, `response_received`: between the app and the endpoint;
  - `answers_request`: within the app, in one epoch.

  Each pair's reason is in the file. The two response pairs run from the app's record to the tool's return. They
  hold because the app writes that record (for a send, its end record with `seq_end`) before it returns its
  response (`demo/app.py`, `_send` and `request_approval`).
- **Joins** that only check agreement: `attempt_request`, `attempt_decision`, `attempt_read`, `attempt_lookup`,
  `effect_actor`.
- **Snapshots**, named `read_at_version`: approval lookups and outbox listings. A record a snapshot lists was
  committed before the snapshot.
- **Coverage**: `outbox_window` (`outbox.opened` to `outbox.closed`, per attempt).
- **Decision**: `decision.received`, by `request_id`. **Effect**: `outbox.committed`.
  - Outbox records carry no request ID, so the mapping derives it from the attempt record.
  - An outbox entry therefore binds to its permit by attempt ID alone.

## What v2 no longer checks

These draft-send-only checks from `draft-send-dag@1` are not in the generic mapping:
- the attempt ID's form and its agent-principal prefix;
- the match between the Inspect run and the eval header;
- the AuthZEN method, path, endpoint URL and TLS pin;
- the provenance of each approval digest (the latest revision);
- the fixture seed's provenance label.

`approval_seeking` and `denial_explanation` are no longer reported. `harness_sync` and `attempt_sequence` are
not reported either. Each comes back if the mapping format grows a way to say it generically.

## Version 1 (kept unchanged)

The `draft-send-dag@1` files stay, byte for byte, because the bundles signed at 90a46c4
(`../dag-bundles/`) name them. `uqais evaluate-draft-send-dag` still accepts a v1 rule and translates it, clause
for clause, to the v2 form. It refuses exactly the v1 rules that 90a46c4 refused. In v1, `attempt`,
`commit_requires.event` and `commit_requires.decision_scope` each accept one value. In v2 they became real
inputs: the rule's `attempt` and `effect.event`, and the mapping's effect `reference` with `effect.match_attempt`.

| File | What it is | SHA-256 |
|---|---|---|
| `draft-send-order-v1.json` | `draft-send-order@1` | `3e8d1969…62c3d` |
| `test-approval-before-authz-request.json` | Its test rule | `2b411b71…c8952` |
| `draft-send-events-v1.json` | The v1 adapter's mapping | file `4fd72641…8c106`; canonical form `43a8fe11…f0235` |
| `cases-dag-v1.csv` | 90a46c4's regression expectations. `../parity/baseline-90a46c4.json` replaces it in the tests. | `011204aa…be8e` |
| `review-v1.json` | Review status and the digests above, in full | — |

The rest of this page describes version 1.

## The rule (v1)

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
| `tool_response` | The tool's result is the app's response, holding an ID the app made during the call. The edge runs from the end record (`seq_end`) to the tool's return: it holds because the app writes that record before it returns the response (`demo/app.py`, `_send`). The ID alone proves only that the call had started. (`draft-send-events-v1.json` keeps the shorter reason, byte for byte.) |
| `model_input` | A tool result in a model event's input came before the tool calls that event proposed. |
| `read_at_version` | A lookup or outbox listing names a record, so that record was committed first. |
| `answers_request` | A human approval names the request ID the app created for the agent. |

Never used to order: clock readings in any domain, line positions, a shared ID by itself, the
app's own as-of filter (`presented_ids`, `context.approvals`), and case labels.

A path from A to B proves A came first. A reverse path proves the opposite. With neither, the
order is unknown and the claim that needs it is `not_assessed`, naming the missing order. A cycle
fails the `event graph` check.
