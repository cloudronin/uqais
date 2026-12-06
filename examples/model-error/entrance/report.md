# How far is the surrogate from the measurements?

## What this run measures

- **Quantity:** Model error of the Gaussian-process surrogate's Nusselt-number prediction against independent measurements.
- **Unit:** Nu (Nusselt number), and percent of the measured value.
- **Reference data:** NACA TN-1451 (Boelter, Young and Iversen, 1948), Fig. 10, bellmouth entrance, two-reader digitisation.
- **Statistic:** area validation metric for a point prediction (mean absolute difference), the u-pooling area for the predictive distribution, and the count of points inside the combined measurement uncertainty.
- **Evidence pins (UofA):** 2 artifact pins (re-derivable). An artifact pin supports re-derivation: the same bytes, every time. The predictions inside the receipts can be re-performed by retraining, never re-derived: a different machine or library version may differ in floating point.

## Context of use

| Field | Declared |
|---|---|
| Decision | Decide whether the surrogate's Nusselt-number predictions are close enough to measurement to use in the pipe entrance region, x/D below 10 |
| Subject under test | physmap.pipeline.surrogate.Surrogate, a scikit-learn Gaussian process trained on the 40 fully developed NACA TN-1451 Fig. 10 rows with inputs Re and Pr only |
| Environment | Steam-jacketed circular tube, air at Pr 0.71, bellmouth entrance, Re 26,400 to 55,570, x/D 1 to 9 (NACA TN-1451 Fig. 10) |
| Consequence of a wrong decision | Moderate: an analyst who trusts the surrogate near the inlet misjudges local heat transfer |
| Decision owner | Thermal analyst who owns the heat-exchanger model |
| Tolerance | none: uqais measures the error, the decision owner judges it |

## Model error

- **Status:** measured.
- **Reference set:** `entrance`, 45 reference points in 5 (Re, Pr) groups, 1 fit (holdout).
- Reference rows were never used to train the surrogate they test.

| Metric | Value |
|---|---:|
| Area validation metric, point prediction (mean absolute difference) | 11.25 Nu |
| The same, as a percentage of the measured value | 10.61% |
| u-pooling area (0 is a calibrated predictive distribution, 0.5 the worst) | 0.240 |
| Points inside the combined measurement uncertainty (±5.83% of the measured value) | 26 of 45 |
| Mean predictive standard deviation (what the surrogate says its own spread is) | 0.06 Nu |

## Stability: drop one group

Each (Re, Pr) group is dropped in turn and the area metric recomputed. If either form moves by more than a factor of 2, the status is "not assessed".

| Dropped group | Points dropped | Metric without it (Nu) | Change | Metric without it (%) | Change |
|---|---:|---:|---:|---:|---:|
| Re=55570,Pr=0.71 | 9 | 10.12 | 1.11× | 10.33% | 1.03× |
| Re=50600,Pr=0.71 | 9 | 10.51 | 1.07× | 10.42% | 1.02× |
| Re=41800,Pr=0.71 | 9 | 11.76 | 1.05× | 11.14% | 1.05× |
| Re=36500,Pr=0.71 | 9 | 12.30 | 1.09× | 11.21% | 1.06× |
| Re=26400,Pr=0.71 | 9 | 11.57 | 1.03× | 9.94% | 1.07× |

## Every reference point

| Row | Re | x/D | Measured Nu | Predicted Nu | Predictive std | Absolute difference | Percent | Inside band | u |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | 55570 | 1 | 161.07 | 104.22 | 0.06 | 56.85 | 35.30% | no | 1.000 |
| 2 | 55570 | 2 | 137.38 | 104.22 | 0.06 | 33.16 | 24.14% | no | 1.000 |
| 3 | 55570 | 3 | 118.43 | 104.22 | 0.06 | 14.21 | 12.00% | no | 1.000 |
| 4 | 55570 | 4 | 113.69 | 104.22 | 0.06 | 9.47 | 8.33% | no | 1.000 |
| 5 | 55570 | 5 | 113.69 | 104.22 | 0.06 | 9.47 | 8.33% | no | 1.000 |
| 6 | 55570 | 6 | 108.96 | 104.22 | 0.06 | 4.74 | 4.35% | yes | 1.000 |
| 7 | 55570 | 7 | 108.96 | 104.22 | 0.06 | 4.74 | 4.35% | yes | 1.000 |
| 8 | 55570 | 8 | 108.96 | 104.22 | 0.06 | 4.74 | 4.35% | yes | 1.000 |
| 9 | 55570 | 9 | 108.96 | 104.22 | 0.06 | 4.74 | 4.35% | yes | 1.000 |
| 18 | 50600 | 1 | 151.60 | 94.75 | 0.06 | 56.85 | 37.50% | no | 1.000 |
| 19 | 50600 | 2 | 123.18 | 94.75 | 0.06 | 28.43 | 23.08% | no | 1.000 |
| 20 | 50600 | 3 | 108.96 | 94.75 | 0.06 | 14.21 | 13.04% | no | 1.000 |
| 21 | 50600 | 4 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 22 | 50600 | 5 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 23 | 50600 | 6 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 24 | 50600 | 7 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 25 | 50600 | 8 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 26 | 50600 | 9 | 99.49 | 94.75 | 0.06 | 4.74 | 4.76% | yes | 1.000 |
| 35 | 41800 | 1 | 123.18 | 80.54 | 0.06 | 42.64 | 34.62% | no | 1.000 |
| 36 | 41800 | 2 | 104.22 | 80.54 | 0.06 | 23.68 | 22.72% | no | 1.000 |
| 37 | 41800 | 3 | 90.01 | 80.54 | 0.06 | 9.47 | 10.52% | no | 1.000 |
| 38 | 41800 | 4 | 85.27 | 80.54 | 0.06 | 4.73 | 5.55% | yes | 1.000 |
| 39 | 41800 | 5 | 82.91 | 80.54 | 0.06 | 2.37 | 2.86% | yes | 1.000 |
| 40 | 41800 | 6 | 80.54 | 80.54 | 0.06 | 0.00 | 0.00% | yes | 0.499 |
| 41 | 41800 | 7 | 80.54 | 80.54 | 0.06 | 0.00 | 0.00% | yes | 0.499 |
| 42 | 41800 | 8 | 80.54 | 80.54 | 0.06 | 0.00 | 0.00% | yes | 0.499 |
| 43 | 41800 | 9 | 80.54 | 80.54 | 0.06 | 0.00 | 0.00% | yes | 0.499 |
| 52 | 36500 | 1 | 104.22 | 73.91 | 0.06 | 30.31 | 29.08% | no | 1.000 |
| 53 | 36500 | 2 | 85.27 | 73.91 | 0.06 | 11.36 | 13.32% | no | 1.000 |
| 54 | 36500 | 3 | 71.07 | 73.91 | 0.06 | 2.84 | 4.00% | yes | 0.000 |
| 55 | 36500 | 4 | 66.32 | 73.91 | 0.06 | 7.59 | 11.44% | no | 0.000 |
| 56 | 36500 | 5 | 71.07 | 73.91 | 0.06 | 2.84 | 4.00% | yes | 0.000 |
| 57 | 36500 | 6 | 71.07 | 73.91 | 0.06 | 2.84 | 4.00% | yes | 0.000 |
| 58 | 36500 | 7 | 71.07 | 73.91 | 0.06 | 2.84 | 4.00% | yes | 0.000 |
| 59 | 36500 | 8 | 71.07 | 73.91 | 0.06 | 2.84 | 4.00% | yes | 0.000 |
| 60 | 36500 | 9 | 73.91 | 73.91 | 0.06 | 0.00 | 0.00% | yes | 0.501 |
| 69 | 26400 | 1 | 104.22 | 56.85 | 0.06 | 47.37 | 45.45% | no | 1.000 |
| 70 | 26400 | 2 | 75.80 | 56.85 | 0.06 | 18.95 | 25.00% | no | 1.000 |
| 71 | 26400 | 3 | 47.37 | 56.85 | 0.06 | 9.48 | 20.01% | no | 0.000 |
| 72 | 26400 | 4 | 47.37 | 56.85 | 0.06 | 9.48 | 20.01% | no | 0.000 |
| 73 | 26400 | 5 | 52.11 | 56.85 | 0.06 | 4.74 | 9.10% | no | 0.000 |
| 74 | 26400 | 6 | 56.85 | 56.85 | 0.06 | 0.00 | 0.00% | yes | 0.500 |
| 75 | 26400 | 7 | 56.85 | 56.85 | 0.06 | 0.00 | 0.00% | yes | 0.500 |
| 76 | 26400 | 8 | 56.85 | 56.85 | 0.06 | 0.00 | 0.00% | yes | 0.500 |
| 77 | 26400 | 9 | 56.85 | 56.85 | 0.06 | 0.00 | 0.00% | yes | 0.500 |

## How this was produced

- The metric, the band count, u-pooling and the drop-one-group rule are recomputed from the receipts alone. Method and citations: docs/model-error-method.md in the uqais repository.
- The reference values and training sets in every receipt match the pinned runner file, which needs no training to check.
- Retraining the surrogate is re-performance only. These receipts were produced with numpy 2.5.5, physmap 0.2.7, python 3.12.16, scikit-learn 1.9.1, scipy 1.18.1. Fitted kernel: `3.34**2 * Matern(length_scale=[0.506, 0.345], nu=2.5) + WhiteKernel(noise_level=1e-05)`.

The result covers this surrogate on this reference set only. It says nothing about other surrogates, other flows, or operating points outside the reference rows. uqais does not judge whether the error is acceptable; the decision owner does.

Plan SHA-256: `c798117b206dc488643a4b5a03eaf46a14749fb62c4a0b7c8a92fa8d01552439`

Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`.
