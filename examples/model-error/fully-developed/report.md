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
| Decision | Decide whether the surrogate's Nusselt-number predictions are close enough to measurement to use in fully developed flow at a Reynolds number it was not trained on |
| Subject under test | physmap.pipeline.surrogate.Surrogate, a scikit-learn Gaussian process trained on fully developed NACA TN-1451 Fig. 10 rows with inputs Re and Pr only, one (Re, Pr) group held out per fit |
| Environment | Steam-jacketed circular tube, air at Pr 0.71, bellmouth entrance, Re 26,400 to 55,570, x/D 10 to 17 (NACA TN-1451 Fig. 10) |
| Consequence of a wrong decision | Moderate: an analyst who trusts the surrogate between or beyond its training conditions misjudges heat transfer |
| Decision owner | Thermal analyst who owns the heat-exchanger model |
| Tolerance | none: uqais measures the error, the decision owner judges it |

## Model error

- **Status:** not assessed (5 distinct reference values).
- **Reference set:** `fully-developed`, 40 reference points in 5 (Re, Pr) groups, 5 fits (leave-one-group-out).
- Reference rows were never used to train the surrogate they test.

Dropping one (Re, Pr) group moves the area metric by up to 2.83 times, more than the declared factor of 2. One group decides the number, so this reference set is too thin to report a model error. The values below show why; they are not a measurement.

| Computed, not reported | Value |
|---|---:|
| Area validation metric, point prediction (mean absolute difference) | 3.14 Nu |
| The same, as a percentage of the measured value | 4.64% |
| u-pooling area (0 is a calibrated predictive distribution, 0.5 the worst) | 0.060 |
| Points inside the combined measurement uncertainty (±5.83% of the measured value) | 32 of 40 |
| Mean predictive standard deviation (what the surrogate says its own spread is) | 3.48 Nu |

## Stability: drop one group

Each (Re, Pr) group is dropped in turn and the area metric recomputed. If either form moves by more than a factor of 2, the status is "not assessed".

| Dropped group | Points dropped | Metric without it (Nu) | Change | Metric without it (%) | Change |
|---|---:|---:|---:|---:|---:|
| Re=55570,Pr=0.71 | 8 | 3.00 | 1.04× | 4.92% | 1.06× |
| Re=50600,Pr=0.71 | 8 | 3.57 | 1.14× | 5.43% | 1.17× |
| Re=41800,Pr=0.71 | 8 | 3.91 | 1.25× | 5.79% | 1.25× |
| Re=36500,Pr=0.71 | 8 | 3.64 | 1.16× | 5.42% | 1.17× |
| Re=26400,Pr=0.71 | 8 | 1.55 | 2.02× | 1.64% | 2.83× |

## Every reference point

| Row | Re | x/D | Measured Nu | Predicted Nu | Predictive std | Absolute difference | Percent | Inside band | u |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 10 | 55570 | 10 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 11 | 55570 | 11 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 12 | 55570 | 12 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 13 | 55570 | 13 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 14 | 55570 | 14 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 15 | 55570 | 15 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 16 | 55570 | 16 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 17 | 55570 | 17 | 104.22 | 100.56 | 2.58 | 3.66 | 3.51% | yes | 0.922 |
| 27 | 50600 | 10 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 28 | 50600 | 11 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 29 | 50600 | 12 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 30 | 50600 | 13 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 31 | 50600 | 14 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 32 | 50600 | 15 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 33 | 50600 | 16 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 34 | 50600 | 17 | 94.75 | 96.14 | 1.71 | 1.39 | 1.47% | yes | 0.208 |
| 44 | 41800 | 10 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 45 | 41800 | 11 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 46 | 41800 | 12 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 47 | 41800 | 13 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 48 | 41800 | 14 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 49 | 41800 | 15 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 50 | 41800 | 16 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 51 | 41800 | 17 | 80.54 | 80.58 | 2.19 | 0.04 | 0.05% | yes | 0.493 |
| 61 | 36500 | 10 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 62 | 36500 | 11 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 63 | 36500 | 12 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 64 | 36500 | 13 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 65 | 36500 | 14 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 66 | 36500 | 15 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 67 | 36500 | 16 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 68 | 36500 | 17 | 73.91 | 72.78 | 2.40 | 1.13 | 1.52% | yes | 0.681 |
| 78 | 26400 | 10 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 79 | 26400 | 11 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 80 | 26400 | 12 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 81 | 26400 | 13 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 82 | 26400 | 14 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 83 | 26400 | 15 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 84 | 26400 | 16 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |
| 85 | 26400 | 17 | 56.85 | 66.31 | 8.50 | 9.46 | 16.64% | no | 0.133 |

## How this was produced

- The metric, the band count, u-pooling and the drop-one-group rule are recomputed from the receipts alone. Method and citations: docs/model-error-method.md in the uqais repository.
- The reference values and training sets in every receipt match the pinned runner file, which needs no training to check.
- Retraining the surrogate is re-performance only. These receipts were produced with numpy 2.5.5, physmap 0.2.7, python 3.12.16, scikit-learn 1.9.1, scipy 1.18.1. Fitted kernel: `1.59**2 * Matern(length_scale=[0.253, 1], nu=2.5) + WhiteKernel(noise_level=1e-05)`; `1.66**2 * Matern(length_scale=[0.263, 0.345], nu=2.5) + WhiteKernel(noise_level=1e-05)`; `1.77**2 * Matern(length_scale=[0.251, 14.3], nu=2.5) + WhiteKernel(noise_level=1e-05)`; `1.99**2 * Matern(length_scale=[0.323, 0.345], nu=2.5) + WhiteKernel(noise_level=1e-05)`; `3.69**2 * Matern(length_scale=[0.432, 0.556], nu=2.5) + WhiteKernel(noise_level=1e-05)`.

The result covers this surrogate on this reference set only. It says nothing about other surrogates, other flows, or operating points outside the reference rows. uqais does not judge whether the error is acceptable; the decision owner does.

Plan SHA-256: `0433316b72bf62391dbadeca817bb34b7d75e5e99dca6f266bae00fbff8ddd09`

Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`.
