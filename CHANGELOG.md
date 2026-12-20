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
