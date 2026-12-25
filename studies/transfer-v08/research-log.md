# Research assistance record · 25 December 2026 UTC

This is a record for human ASME disclosure review. It is not a journal
submission or a claim that a particular disclosure rule has been met.

* OpenAI Codex in ChatGPT, GPT-6 family per session context. Exact model
  snapshot and provider build ID unavailable. Same build team as v0.7/v0.8.
  Python 3.12.14, python-flint 0.9.0, XFOIL 6.99. See pinned environment
  and receipts. Code versions a52f18e (registration), 7cb4e5e (decision
  lock) and the enclosing results commit.
* Prompt excerpts from the delegated research brief: “apply the v0.8
  uncertainty-envelope / reusable probability-bound calculator across ALL
  five UQAIS examples” and “Reproduce v0.8 in a clean checkout and challenge
  the proof numerics and assumptions first, including the exact mathematical
  versus finite-precision runtime distinction.” Additional instructions
  required prospective sample sizing, frozen calibration/audit separation,
  no sealed labels, matched historical comparisons, local CPU only,
  explicit gaps, CLI tests and no manuscript changes or final figures.
  These are excerpts and a summary, not a verbatim full interaction log.
* AI assistance covered choosing the conditional designs, drafting the
  protocol, implementing GP and reference enclosures, statistical planning,
  data filtering, local runs, tests, error diagnosis and writing technical
  result notes. Neither authorship nor independent validation is implied.
* Execution log: the first score invocation preceded completion of the audit
  CSV. On retry, the scorer treated pipe indices 10 and 11 as sphere grid
  keys, raising KeyError before producing scores. Restricted that check to
  sphere rows and recomputed scores from the untouched audit. Calibration,
  thresholds, sample sizes and locked decisions did not change. The v0.8
  replay and final T1 checks passed.
* Authors should inspect the complete interaction history, verify model
  identity and dates, independently derive and validate the numerics and
  sampling claims, check source provenance and reuse rights, decide the
  disclosure wording under current venue policy and approve any use.
