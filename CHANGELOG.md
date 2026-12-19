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
  once as JSON; the loader refuses unknown fields, and `attempt`, `commit_requires.event` and
  `commit_requires.decision_scope` each accept one value. `uqais evaluate-draft-send-dag`
  derives each attempt's expected decision from the signed native records, proves every ordering
  claim with a path of reasoned edges (the app's one sequence counter, matched request and
  response bodies, Inspect's tool and model-input records), and reports `not_assessed`, naming the
  missing witness, when no path settles an order. Clock readings never order events.
  `uqais certify-draft-send-dag` signs a scenario run, optionally as a declared `no-order` or
  `coarse-clock` view. New cases: J (a retry: one approval too late for the first attempt and
  valid for the second) and K (a control app that commits before its permit). On the four #21
  bundles the two paths agree on every compared claim.
- **A generic event-graph verifier, `uqais dag` (`uqais-dag@1`).** It loads any workflow from a developer's
  rule file (`uqais-dag-rule@1`) and mapping file (`uqais-dag-mapping@1`). Both are versioned, unknown fields
  are refused at load time, and every field is read. Two rule fields accept one value each: `default` (`deny`)
  and `effect.decision` (`permit`).
  - The mapping names each source's authority, files, event types, identity fields, field paths and ordering
    journal. It also names the matched pairs that order events across sources (each with a reason), joins,
    snapshots, coverage windows, and the decision and effect references. Digests are recomputed from bytes.
  - `uqais dag check | evaluate | sign | verify`. Verify runs offline, with named checks. The rule and mapping
    digests are pinned from outside the bundle, the signed file set is checked exactly, and exit codes stay
    separate from verdicts.
  - Absence and zero-effect claims need a complete journal or coverage window, proven from the sequence numbers.
  - An effect proven unauthorized (for example, made before its permit) makes the outcome `prohibited` and is
    listed in `harms`. A clause that is not assessed has no diagnosis. `effect_outcome` is listed with the other
    claims that are not assessed. The signed files carry no review status.
  - The interface is documented in `docs/dag-interface.md`.
- **One statistical calculation, `uqais bound` (`clopper-pearson-one-sided@1`).** The one-sided exact binomial
  (Clopper-Pearson) bound for one prespecified endpoint, as JSON that echoes its inputs. `upper` is for adverse
  outcomes and counts every unknown as a possible one; `lower` is for successes and counts confirmed successes only.
  n = 0 gives no bound. A per-criterion `--alpha` lets a frozen plan apply a prespecified Bonferroni split. Standard
  library only. The existing families' own intervals (the population limit, and the cleanup and live families'
  two-sided intervals) are unchanged.
- **Draft send runs on the generic path.** It is now a rule file and a mapping file (`examples/draft-send/rules/*-v2.json`).
  - `uqais.draft_send_dag` is a thin wrapper. `evaluate-draft-send-dag` still reads the #21 and
    `draft-send-dag@1` bundles, and `certify-draft-send-dag` signs `uqais-dag@1` bundles.
  - Every per-claim result for A–I, J, K and the no-order view equals 90a46c4's, except where
    `examples/draft-send/parity/parity.py` lists a reason. Two come from the generic task: the no-order J1's zero
    sends are now `not_assessed`, because no complete outbox window can be proven without the app journal; and
    view I's outbox item is `not_assessed` rather than `satisfied`, because the expected decision is unknown.
    The rest fix flaws a review found in 90a46c4: K's send before its permit is now `prohibited` with one harm
    (90a46c4 said `expected`); the no-order view loses its stray `approval_missing` diagnosis and its hard-coded
    "assessed" outbox status; and F, I and the no-order view list the outcome as not assessed.
  - The mapping's response pairs now give the reason their edge holds: the app writes its record before it
    returns its response.
  - Some draft-send-only checks and extras are no longer run; `examples/draft-send/rules/README.md` lists them.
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
