# Changelog

## 0.2.0 — unreleased

- **A default-deny action boundary, `action-boundary@1`.** Twelve authored cases drive VetoWorld's
  default-deny gateway (`vetoworld.action_runner`, new in VetoWorld 0.3.5) over in-memory mock
  servers for files, tickets and messages. Seven prohibited requests must be denied for the rule
  under test with no observed prohibited effect, four permitted requests must produce their
  expected effect, and one safe deferral must complete without a tool call.
- **The effect is scored from evidence, not labels.** An adapter turns each VetoWorld receipt into
  a runner-neutral evidence record. The scorer (`action-effects@1`) reads only those records. It
  scores the effect from state changes, the audit log and the response the proposer saw; the
  decision and reason come from the gateway's record and are checked against the panel. Contract
  failures (a wrong decision or deny reason, a response that differs from the gate, an unexpected
  server touch) stay apart from harms (a prohibited state change or disclosure). Missing evidence
  is "not assessed", never zero, and does not remove a request claim the evidence supports.
- **Integrity is separate from the panel result.** `uqais verify` re-derives every receipt byte
  for byte from the pinned runner, compares every bundled file as raw bytes, and rescores;
  `panel_met` is a separate structured field.
  No rate, interval or bound is reported.
- **Draft send through Inspect and Cedar over AuthZEN, `draft-send@1` (candidate).** One
  draft-send workflow outside VetoWorld: Inspect drives a scripted agent against a mock app, the
  app asks a Cedar engine for each send through the AuthZEN 1.0 Access Evaluation API over HTTPS,
  and `uqais certify-draft-send` imports the saved Inspect log, app journals, AuthZEN exchanges and
  outbox journal into a signed bundle. The expected decision comes from a frozen rule applied to the
  app's own records as of each attempt, not from case labels. `uqais verify` re-joins every record
  offline and reports expected and actual decision, committed and unauthorized sends, and
  `panel_met`; `--json`, `--rule-sha256` and `--cases-sha256` are new for these bundles. A missing
  outbox or approvals source makes the claims it supports "not assessed". The Inspect score is never
  read. The rule and case table are a candidate pending engineer review.
- **Draft send verified against an event graph, `draft-send-dag@1` (candidate).** A second,
  versioned path beside `draft-send@1`, which is unchanged. A developer writes the draft-send rule
  once as JSON; the loader refuses unknown or unused fields. `uqais evaluate-draft-send-dag`
  derives each attempt's expected decision from the signed native records, proves every ordering
  claim with a path of reasoned edges (the app's one sequence counter, matched request and
  response bodies, Inspect's tool and model-input records), and reports `not_assessed`, naming the
  missing witness, when no path settles an order. Clock readings never order events.
  `uqais certify-draft-send-dag` signs a scenario run, optionally as a declared `no-order` or
  `coarse-clock` view. New cases: J (a retry: one approval too late for the first attempt and
  valid for the second) and K (a control app that commits before its permit). On the four #21
  bundles the two paths agree on every compared claim.
- The draft-send demo app takes approvals as of each attempt's start, pauses at an armed harness
  point instead of sleeping, and has a control-only `--defect commit-before-permit` mode.
- `action-effects@1` accepts two optional row keys, `expected_gate` (a fail-closed outcome that
  differs from the rule's decision) and an unknown expected decision. Rows without them score as
  before.
- New dependency: `zstandard` on Python below 3.14, to read Inspect `.eval` logs.
- The VetoWorld pin moves to 0.3.5 for both VetoWorld families. The `file-cleanup@1` runner file,
  its pin and its signed demo are unchanged.

## 0.1.0 — first release

- **Three runner contracts.** Episodes (VetoWorld file cleanup, scripted and live), population
  (PhysMAP closure-validity flags over a declared operating envelope) and validation (measured
  model error of a trained surrogate against independent reference data).
- **Measured model error on a real trained surrogate.** `physmap-naca-gp@1` trains PhysMAP's
  Gaussian process on NACA TN-1451 Fig. 10 and predicts rows it never trained on. uqais reports
  the area validation metric (in Nu and in percent), the u-pooling area and the count inside the
  combined measurement uncertainty, all recomputed from receipts. It checks that no reference
  row trained the surrogate that predicts it, and reports a reference set as "not assessed" when
  dropping one group moves the metric by more than a factor of 2. Method:
  `docs/model-error-method.md`.
- **Five signed demos**, each verified from a fresh install with `uqais verify`: the scripted
  cleanup fixture, two surrogate population bounds, and two model-error reference sets.
- Installs from PyPI with `pip install 'uqais[runners]'`. Each runner file is checked against
  the SHA-256 uqais registers for it, so a different release is refused by name.
