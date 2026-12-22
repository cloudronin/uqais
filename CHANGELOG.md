# Changelog

## Unreleased

- **`uqais route-cases`.** The bound cases one route needs under the route bound rule, with cases
  allowed over the bound, and what a case budget buys for the smallest route.
- **Selection v0.6: keep the one-entry table as a candidate.** Steps 4 to 7 bound the derived router and the
  table on the same bound cases with the miss chance split between them (`route_bound.split_confidence`), and
  keep a router that is never worse than the table candidate on the judged cases. Rules: fill-in (default),
  table-first, keep-cheaper; `--selection derived-only` reproduces v0.5. `route-cases` takes `--candidates`
  and `--routes`. Results: `studies/rq1-throwaway/blind-runs/v0.6-results.md`.
- **v0.6 on grown worked examples.** `steps4to7/grow.py` reruns steps 4 to 7 under fill-in at 290 to 870
  cases, cut from the drawn method pool, with 500 re-cuts. Results: `blind-runs/v0.6-grown-results.md`.
- **Pipe example rerun on Gnielinski's 2013 rule.** The pipe truth ended its transition at Re 10,000 while citing the
  2013 paper, which ends it at 4,000. `build.py` now names its rule (the default is unchanged). On the 2013 rule the
  pipe wins at 870 cases, not from 435. Results: `studies/rq1-throwaway/pipe-re4000/results.md`.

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
