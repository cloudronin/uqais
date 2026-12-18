# Draft send: verify each attempt against an event graph (plan)

Status: work in progress on a draft PR. Stacked on #21 (`feat/inspect-authzen-draft-send`, head
`212ccb5`), which is stacked on #20 (`feat/action-boundary`, head `74ae5b3`).

## What this adds

- A rule file a developer writes once: `examples/draft-send/rules/draft-send-order-v1.json`.
  JSON, loaded and validated by the standard library. Unknown or unused fields are refused.
- A mapping from the app's native records to typed events, documented next to the rule.
- A new, versioned evaluator, `uqais.draft_send_dag` (`draft-send-dag@1`), and a new command,
  `uqais evaluate-draft-send-dag RULE BUNDLE`. It builds a graph of events from the signed
  records. Every edge carries its reason. Precedence is reachability. No path either way means
  the order is not known, and the claim that needs it is not assessed.
- Case J: two attempts on one shared draft, approval store and outbox. J1 starts, a human
  approves during J1, J1 must be denied. J2 retries and must be permitted and send once.
- An alternate test rule (approval before the authorization request) that changes the expected
  verdict on the same J trace with no Python edit and no rerun.

## What stays

#21's `uqais verify` path for draft-send bundles, its four signed bundles, and the older
`action-boundary@1` and `file-cleanup@1` fixtures and verifiers keep working unchanged.
