# Changelog

## Unreleased

- **`uqais route-cases`.** The bound cases one route needs under the route bound rule, with cases
  allowed over the bound, and what a case budget buys for the smallest route.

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
