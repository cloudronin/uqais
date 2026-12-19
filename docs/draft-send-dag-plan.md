# Draft send: verify each attempt against an event graph

> Superseded. This was the plan for `draft-send-dag@1` (90a46c4). Draft send now runs on the generic
> verifier, `uqais dag`; its interface is `docs/dag-interface.md`.

Status: built on a draft PR, not merged. Stacked on #21 (`feat/inspect-authzen-draft-send`, head
`212ccb5`), which is stacked on #20 (`feat/action-boundary`, head `74ae5b3`). The rule, the mapping
and the regression table are a **candidate**: engineer review is requested, final acceptance is
pending.

## What this adds

- A rule file a developer writes once: `examples/draft-send/rules/draft-send-order-v1.json`.
  JSON, loaded and validated by the standard library. Unknown or unused fields are refused.
- A mapping from the app's native records to typed events: `rules/draft-send-events-v1.json`,
  documented in `rules/README.md`.
- A new, versioned evaluator, `uqais.draft_send_dag` (`draft-send-dag@1`), and two commands:
  `uqais certify-draft-send-dag RUN --rule --rule-sha256 [--view] --signing-key --out` and
  `uqais evaluate-draft-send-dag BUNDLE --rule --rule-sha256 --trusted-key [--json]`. The graph's
  edges each carry a reason. Precedence is reachability. No path either way means the order is
  not known, and the claim that needs it is not assessed.
- Case J: two attempts on one shared draft, approval store and outbox. J1 starts, the app pauses
  it at an armed harness point, a human approves, J1 resumes and is denied. J2 retries and is
  permitted and sends once.
- Case K: a control app that commits before it asks the endpoint.
- Two declared views of J, made before signing: `no-order` (the app sequence withheld, clocks
  truncated to the minute) and `coarse-clock` (clocks truncated, the sequence kept).
- A test rule (approval before the authorization request) that changes J1's expected verdict on
  the same J trace with no Python edit and no rerun.

## What stays

#21's `uqais verify` path for draft-send bundles, its four signed bundles, and the older
`action-boundary@1` and `file-cleanup@1` fixtures and verifiers keep working unchanged. The DAG
evaluator reads the four #21 bundles as read-only inputs. `examples/draft-send/dag_parity.py`
runs both paths on them.

## Review decisions, as built

1. **Order evidence.** The app's one `seq` counter orders app records (`app_sequence`). The
   endpoint log is ordered only through the matched `X-Request-ID` and byte-identical bodies
   (`request_received`, `response_received`). The Inspect `.eval` joins by tool call ID
   (`tool_execution`, `tool_request`, `tool_response`). Three more reasons come from records the
   bundle already holds: `model_input` (Inspect's `input_refs` say which tool results a model
   call read), `answers_request` (a human approval names the request ID the app made) and
   `read_at_version` (a lookup or listing names a record). No edge comes from a clock, a line
   position, a shared ID alone or the app's own as-of filter.
2. **The one app change.** The app presents approvals as of the attempt's start (approval `seq` <
   `seq_start`) and pauses at an armed point through a harness channel, not a sleep. J1 was denied
   on the first real run; no failing result had to be kept.
3. **JSON rule, no PyYAML.** As planned. The loader also refuses a commit rule without
   `attempt_id`, because the app always ties a commit to its attempt and a rule cannot loosen
   that. A test found this gap.
4. **Genuine controls.** K is a separate control run of an app started with
   `--defect commit-before-permit`. The no-order view declares the app sequence unavailable before
   signing and checks the exported clocks of the approval and both starts are equal at the
   declared precision. The test rule has its own file and name.
5. **Candidate rule, pinned from outside.** `--rule-sha256` is required. A wrong pin fails the
   `rule file` check.
6. **Old paths stay.** Unchanged, and run side by side.

## What the evidence showed that the plan did not expect

- With the app sequence withheld, the graph still proves J1 ended before J2 started, through
  Inspect's own records: J1's result was in the model input that proposed J2. The approval's order
  against each start is still unknown, so both expected decisions are not assessed.
- Inspect archive member names must come from the archive, not from the sample ID. A relabelling
  test found references built from the ID.
