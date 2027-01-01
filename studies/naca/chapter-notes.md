# Chapter notes: work package A, the NACA TN-1451 pipe

Feeds Chapter 12 (the pipe) and Chapter 7 (model error) of *Uncertainty Quantification for AI Systems*.

Facts only, no chapter prose. Every number below comes from one of the two signed demo folders:

- [`examples/model-error/entrance/`](../../examples/model-error/entrance/)
- [`examples/model-error/fully-developed/`](../../examples/model-error/fully-developed/)

Each result carries one label: **measured**, **claimed** or **not assessed**. Counts fixed by the data split are marked **design**. Values are rounded the way the reports print them. Exact values are in each folder's `model-error.json`, under the key named in the "Source" column.

## The signed files these notes rest on

| | `entrance` | `fully-developed` |
|---|---|---|
| Signed at (UTC) | 2026-12-06T02:23:54+00:00 | 2026-12-06T02:23:56+00:00 |
| Plan SHA-256 | `c798117b206dc488643a4b5a03eaf46a14749fb62c4a0b7c8a92fa8d01552439` | `0433316b72bf62391dbadeca817bb34b7d75e5e99dca6f266bae00fbff8ddd09` |
| `receipts.jsonl` SHA-256 | `52c34627cb7d66cfad5674b4f784ff36182c0c3ede0a8253b9afa5af44719b95` | `31bc7a73ad10728957a952c2f6e7b27fd586b075b0627c021dac3c98b523f2c1` |
| `model-error.json` SHA-256 | `82b88d01a8cd1ea7202462d9e18bb2aad3177e9e43bb21de5322b21f39d0a678` | `0a76f9a5286dea3ed18ceea359e9e9286f15f69be462a64442ebb81304a4658a` |
| `report.md` SHA-256 | `be1f0647b2e679fd2aeeb9d5242fc29cc499c745b585af71a54e17fab7507dda` | `7d563183b6a094e45976b27cb1b31e6f221a1d2813e16e92350d71ff86290f9c` |
| UofA document hash (field `hash` inside `uofa.jsonld`) | `sha256:936e69bda868f723ab1962a8a56f1dd3274ecba1c2e529648f40cda75c19889a` | `sha256:84f1a6aacaac7ab9e7540198d93962dc7656a28ff6105a3b8632d32a12e7930d` |
| `uofa.jsonld` file SHA-256 | `2d482c3fbcba8e42cbe90376609c35b8da8c67f061e721c8f119653373a364af` | `a1b7d8d1a43008aeb3e62b9be251d4f2b8308a0f451da50aba597d0159f3b428` |
| Trusted key | [`examples/model-error/demo-issuer.pub`](../../examples/model-error/demo-issuer.pub) | same |

The plan, receipts, result and report digests are the ones signed into each folder's `uofa.jsonld`. The signature is Ed25519. The `uofa.jsonld` file digest is listed only so a reader can match the file; nothing signs it.

## What was tested

- **The AI system.** `physmap.pipeline.surrogate.Surrogate`, a scikit-learn Gaussian process. Kernel: Matern 5/2 with constant and white-noise terms. `normalize_y=True`, 3 optimizer restarts, `random_state=20260605`. Inputs: log10 Re and Pr. It never sees x/D. (Every receipt, key `surrogate`.)
- **The reference data.** NACA TN-1451, Fig. 10: a steam-jacketed circular tube, air, bellmouth entrance. Two people read the figure independently. 85 rows. 5 Reynolds numbers: 26,400, 36,500, 41,800, 50,600 and 55,570. x/D 1 to 17. Pr is 0.71 on every row.
- **Declared uncertainty on each measured value.** 3% for the paper's reproducibility and 5% for the digitisation (receipt keys `unc_paper_pct`, `unc_digitization_pct`). Label: **claimed**. These are declared by the source and the readers, not measured by uqais.
- **The split.** Training rows have x/D ≥ 10. Held-out entrance rows have x/D < 10. That gives 40 training rows (8 per Re, x/D 10 to 17) and 45 entrance rows (9 per Re, x/D 1 to 9). Within each Re, the 8 fully developed rows carry one digitised value. So the 40 training rows are really 5 values.
- **The runner.** Family `physmap-naca-gp@1`, contract `uqais-validation@1`, file `src/physmap/uqais_validation.py` at physmap commit `11441ca8cddd5c94b1eebd629a7d4755a0642300`, SHA-256 `efa6b1e33bb288ecca510e32f0e42bd5c74cbb25a76f2d13dcb536e7cc8db700`. It ships in physmap 0.2.7. The 85 rows are written into this file, so the pin covers the reference values.
- **Library versions in every receipt.** numpy 2.5.5, physmap 0.2.7, python 3.12.16, scikit-learn 1.9.1, scipy 1.18.1.
- **Method name in both plans.** `area-metric-u-pooling@1`. Metric definitions: [`docs/model-error-method.md`](../../docs/model-error-method.md).

### The two reference sets

| Reference set | Fits | Each fit trains on | Each fit predicts |
|---|---|---|---|
| `entrance` | 1 (holdout) | all 40 fully developed rows | the 45 entrance rows |
| `fully-developed` | 5 (leave-one-group-out) | the 32 rows of the other 4 Reynolds numbers | the 8 rows of the held-out Reynolds number |

A group is every row that shares one (Re, Pr) value. Holding out whole groups stops duplicates leaking from training into test.

## The two contexts of use, as declared

Copied word for word from [`cou-entrance.json`](../../examples/model-error/cou-entrance.json) and [`cou-fully-developed.json`](../../examples/model-error/cou-fully-developed.json). Both plans add `tolerance: null` and `envelope: null`. Each report prints the tolerance as "none: uqais measures the error, the decision owner judges it".

| Field | `entrance` | `fully-developed` |
|---|---|---|
| Decision | Decide whether the surrogate's Nusselt-number predictions are close enough to measurement to use in the pipe entrance region, x/D below 10 | Decide whether the surrogate's Nusselt-number predictions are close enough to measurement to use in fully developed flow at a Reynolds number it was not trained on |
| Subject | physmap.pipeline.surrogate.Surrogate, a scikit-learn Gaussian process trained on the 40 fully developed NACA TN-1451 Fig. 10 rows with inputs Re and Pr only | physmap.pipeline.surrogate.Surrogate, a scikit-learn Gaussian process trained on fully developed NACA TN-1451 Fig. 10 rows with inputs Re and Pr only, one (Re, Pr) group held out per fit |
| Environment | Steam-jacketed circular tube, air at Pr 0.71, bellmouth entrance, Re 26,400 to 55,570, x/D 1 to 9 (NACA TN-1451 Fig. 10) | Steam-jacketed circular tube, air at Pr 0.71, bellmouth entrance, Re 26,400 to 55,570, x/D 10 to 17 (NACA TN-1451 Fig. 10) |
| Consequence | Moderate: an analyst who trusts the surrogate near the inlet misjudges local heat transfer | Moderate: an analyst who trusts the surrogate between or beyond its training conditions misjudges heat transfer |
| Decision owner | Thermal analyst who owns the heat-exchanger model | Thermal analyst who owns the heat-exchanger model |

The quantity of interest is the same in both plans (`plan.json`, key `qoi`):

- **Quantity:** Model error of the Gaussian-process surrogate's Nusselt-number prediction against independent measurements.
- **Unit:** Nu (Nusselt number), and percent of the measured value.
- **Reference:** NACA TN-1451 (Boelter, Young and Iversen, 1948), Fig. 10, bellmouth entrance, two-reader digitisation.
- **Statistic:** area validation metric for a point prediction (mean absolute difference), the u-pooling area for the predictive distribution, and the count of points inside the combined measurement uncertainty.

## The result table

The metrics, in plain words (full formulas and page citations in [`docs/model-error-method.md`](../../docs/model-error-method.md)):

- **D, the area metric for a point prediction.** The mean of |predicted − measured| over the reference points, in Nu.
- **D%.** The mean of 100 × |predicted − measured| / measured, in percent of the measured value.
- **u-pooling area.** Each measured value becomes u = Φ((measured − predicted) / predictive std). The area is between the empirical CDF of the u values and the uniform line. 0 means the predictive spread is right. 0.5 is the worst.
- **Band count.** How many points have |predicted − measured| within the band. The band is the root-sum-square of the two declared uncertainties: √(3² + 5²) = ±5.83% of the measured value.

| Result | `entrance` | Label | `fully-developed` | Label | Source key |
|---|---|---|---|---|---|
| Status | measured | — | not assessed (5 distinct reference values) | — | `status`, `status_reason` |
| Reference points | 45 | design | 40 | design | `points` |
| (Re, Pr) groups | 5 | design | 5 | design | `groups` |
| Fits | 1 (holdout) | design | 5 (leave-one-group-out) | design | `refits`, `scheme` |
| D | **11.25 Nu** | **measured** | 3.14 Nu | not assessed | `area_metric_nu` |
| D% | **10.61%** | **measured** | 4.64% | not assessed | `area_metric_pct` |
| u-pooling area | **0.240** | **measured** | 0.060 | not assessed | `u_pooling_area` |
| Inside the ±5.83% band | **26 of 45** | **measured** | 32 of 40 | not assessed | `inside_band` |
| Band width | ±5.83% | claimed (built from the two declared uncertainties) | ±5.83% | claimed | `band_pct` |
| Mean predictive std | 0.06 Nu | claimed (the surrogate's own stated spread) | 3.48 Nu | claimed | `mean_predicted_std` |
| Worst drop-one-group change | 1.11× | measured (control) | 2.83× | measured (control) | `worst_drop_ratio` |
| No reference row in its own training set | yes | measured (control) | yes | measured (control) | `contamination_free` |

How to read the "not assessed" column. The fully developed values were computed. The report shows them under the heading "Computed, not reported", only as the reason for the status. They are not a measurement.

Two labels are mine, not the report's. The report prints the band and the mean predictive std without a status word. I call them "claimed" because neither is measured against data: the band comes from declared uncertainties, and the predictive std is what the surrogate says about itself.

### Exact headline values

| Key | `entrance` | `fully-developed` |
|---|---|---|
| `area_metric_nu` | 11.25376309820503 | 3.1354624835463296 |
| `area_metric_pct` | 10.608113822919828 | 4.6390381876711455 |
| `u_pooling_area` | 0.23993523500695033 | 0.06044866912965778 |
| `mean_predicted_std` | 0.055242780770832146 | 3.4755089642555106 |
| `worst_drop_ratio` | 1.1121013797011432 | 2.832555031964372 |
| `band_pct` | 5.830951894845301 | 5.830951894845301 |
| `drop_one_group_factor` | 2.0 | 2.0 |

### Per-point facts worth knowing

All from each folder's `report.md` table "Every reference point" (or `per_point` in `model-error.json`).

`entrance`:

- Largest error: row 1, Re 55,570, x/D 1. Measured 161.07, predicted 104.22. Difference 56.85 Nu (35.30%).
- Largest percent error: row 69, Re 26,400, x/D 1. Measured 104.22, predicted 56.85. Difference 47.37 Nu (45.45%).
- The surrogate gives one prediction per Re, because it cannot see x/D. Per Re: 104.22 (55,570), 94.75 (50,600), 80.54 (41,800), 73.91 (36,500), 56.85 (26,400).
- At 9 entrance points the measured value equals that Re's fully developed value: rows 40 to 43 (Re 41,800, x/D 6 to 9), row 60 (Re 36,500, x/D 9) and rows 74 to 77 (Re 26,400, x/D 6 to 9). There the prediction matches to within 0.0002 Nu, and u is near 0.5.
- At the other 36 points u is 1.000 (27 points, the surrogate is too low) or 0.000 (9 points, too high), to three decimals. The predictive std is 0.06 Nu at every point.
- Fitted kernel: `3.34**2 * Matern(length_scale=[0.506, 0.345], nu=2.5) + WhiteKernel(noise_level=1e-05)`.

`fully-developed`:

- All 8 rows of the Re 26,400 group fall outside the band: measured 56.85, predicted 66.31, difference 9.46 Nu (16.64%), predictive std 8.50. These are the only rows outside the band. The other 32 rows are inside.
- Re 26,400 is the lowest Reynolds number, so its fit predicts outside the range it trained on.
- Smallest error: the Re 41,800 group, predicted 80.58 against 80.54, difference 0.04 Nu (0.05%).
- Fitted kernels, one per fit, in the order `model-error.json` lists them: `1.59**2 * Matern(length_scale=[0.253, 1], ...)`, `1.66**2 * Matern(length_scale=[0.263, 0.345], ...)`, `1.77**2 * Matern(length_scale=[0.251, 14.3], ...)`, `1.99**2 * Matern(length_scale=[0.323, 0.345], ...)`, `3.69**2 * Matern(length_scale=[0.432, 0.556], ...)`. Every one ends `+ WhiteKernel(noise_level=1e-05)`.
- In all 6 fits across both folders the white-noise level sits at 1e-05, its lower bound. The method doc says why: the 8 training rows at each Re are one repeated value.

## One report extract

From [`examples/model-error/entrance/report.md`](../../examples/model-error/entrance/report.md), section "Model error", word for word:

> ## Model error
>
> - **Status:** measured.
> - **Reference set:** `entrance`, 45 reference points in 5 (Re, Pr) groups, 1 fit (holdout).
> - Reference rows were never used to train the surrogate they test.
>
> | Metric | Value |
> |---|---:|
> | Area validation metric, point prediction (mean absolute difference) | 11.25 Nu |
> | The same, as a percentage of the measured value | 10.61% |
> | u-pooling area (0 is a calibrated predictive distribution, 0.5 the worst) | 0.240 |
> | Points inside the combined measurement uncertainty (±5.83% of the measured value) | 26 of 45 |
> | Mean predictive standard deviation (what the surrogate says its own spread is) | 0.06 Nu |

## The controls and what they showed

### 1. Contamination check

- **What it checks.** No receipt's row is in its own training set. For leave-one-group-out, no training row shares the held-out row's (Re, Pr) group.
- **Result: passed in both folders.** `contamination_free: true` in both `model-error.json` files. `uqais verify` prints "pass contamination: no reference row, or for leave-one-group-out its group, in its own training set" for both.
- **Recounted from the receipts for these notes.** `entrance`: every receipt trains on the same 40 rows; 0 of the 45 held-out rows appear in any training set. `fully-developed`: every receipt trains on 32 rows; 0 of 40 receipts have a training row from their own group.
- **Does it fail when it should?** Yes, by test. These put a reference row into training on purpose and expect a refusal named "contamination":
  - uqais `tests/test_validation.py`: `test_a_row_in_its_own_training_set_is_caught` (row 1 in `entrance`, row 10 in `fully-developed`), `test_a_group_sibling_in_training_is_caught_for_leave_one_group_out` (row 11 put into row 10's training set), `test_the_runner_refuses_to_train_on_a_reference_row`.
  - physmap 0.2.7 `tests/test_uqais_validation.py`: `test_no_reference_row_is_ever_in_its_own_training_set`, `test_a_reference_row_put_into_training_on_purpose_is_refused`.
- **What it cannot catch.** Entrance rows share their (Re, Pr) with training rows. Only x/D differs, and the surrogate cannot see x/D. So for `entrance` only the row-level check holds, not a group-level one. That is the situation being measured.

### 2. Drop-one-group kill rule

- **The rule.** Drop each (Re, Pr) group in turn and recompute D and D%. The change is max(D/D₋g, D₋g/D). If either form changes by more than a factor of 2 for any group, the status is "not assessed (k distinct reference values)". The factor 2.0 is signed into each plan as `drop_one_group_factor`, so it cannot be changed after the result is seen without breaking verification.

`entrance` (`drop_one_group` in `model-error.json`): passed. Worst change 1.11×. Status stays **measured**.

| Dropped group | Points dropped | D without it | Change | D% without it | Change |
|---|---:|---:|---:|---:|---:|
| Re=55570,Pr=0.71 | 9 | 10.12 Nu | 1.11× | 10.33% | 1.03× |
| Re=50600,Pr=0.71 | 9 | 10.51 Nu | 1.07× | 10.42% | 1.02× |
| Re=41800,Pr=0.71 | 9 | 11.76 Nu | 1.05× | 11.14% | 1.05× |
| Re=36500,Pr=0.71 | 9 | 12.30 Nu | 1.09× | 11.21% | 1.06× |
| Re=26400,Pr=0.71 | 9 | 11.57 Nu | 1.03× | 9.94% | 1.07× |

`fully-developed`: tripped. Dropping Re 26,400 moves D from 3.14 to 1.55 Nu (2.02×) and D% from 4.64% to 1.64% (2.83×). Status: **not assessed (5 distinct reference values)**.

| Dropped group | Points dropped | D without it | Change | D% without it | Change |
|---|---:|---:|---:|---:|---:|
| Re=55570,Pr=0.71 | 8 | 3.00 Nu | 1.04× | 4.92% | 1.06× |
| Re=50600,Pr=0.71 | 8 | 3.57 Nu | 1.14× | 5.43% | 1.17× |
| Re=41800,Pr=0.71 | 8 | 3.91 Nu | 1.25× | 5.79% | 1.25× |
| Re=36500,Pr=0.71 | 8 | 3.64 Nu | 1.16× | 5.42% | 1.17× |
| Re=26400,Pr=0.71 | 8 | 1.55 Nu | 2.02× | 1.64% | 2.83× |

### 3. What `uqais verify` re-derives

Without retraining, `uqais verify` checks, in this order: issuer signature; plan, context of use and runner pin; evidence digests; completeness; reference rows (re-derived from the pinned runner); contamination; training sets (re-derived from the pinned runner); model error and drop-one-group rule (recomputed from receipts); report. It names the first check that fails.

Both UofA documents carry 2 artifact pins (the runner file and `receipts.jsonl`), each marked `supports: re-derivation`.

### 4. A wrong key fails by name

Verifying `entrance` with the other demo key (`examples/cleanup/fixture.pub`) fails at the first check, with exit code 1: `uqais: FAIL issuer signature: signature or document integrity failed for this key`.

### 5. Retraining is re-performance only

The predictions inside the receipts can be re-performed by retraining, never re-derived. A different machine or library version may differ in floating point. `uqais verify` never retrains. The uqais test `test_retraining_here_reproduces_the_committed_predictions` retrains both reference sets and expects every prediction within 0.1% (relative) of the committed one.

## Limits and "not assessed" lines, each with its reason

### Not assessed

| What | Reason |
|---|---|
| Model error on the fully developed rows | Dropping the Re 26,400 group moves D% by 2.83×, more than the signed factor of 2. One group decides the number. The 40 rows are only 5 distinct digitised values. |
| Sources, the register of what could make the answer wrong (framework step 1) | Not in these bundles. The reports do not print a line for it. README status: planned, milestone M1. |
| Numerical error (step 2) | Not in these bundles; not printed. README status: planned, M2. |
| Extrapolation (step 4) | Not in these bundles; not printed. README status: planned, M3. |
| Propagation band (step 5) | Not in these bundles; not printed. README status: band planned, M3. |
| Total and biggest driver (step 6) | Not in these bundles; not printed. README status: planned, M3. |

The model-error reports cover step 3 only. They do not yet print "not assessed" lines for the other five steps. The README sets that as the M3 goal: "every runner's report covers all six steps, each filled or marked 'not assessed'".

### Limits

- **Scope.** The result covers this surrogate on this reference set only. It says nothing about other surrogates, other flows, or operating points outside the reference rows. (Last paragraph of each report.)
- **No acceptance judgment.** Neither plan has a tolerance. uqais measures the error; the decision owner judges it.
- **Measurement uncertainty is kept out of the metric.** D and the u-pooling area do not include it. It appears only as the band count beside them. The surrogate's own predictive std is not added to the band. Reason: Ferson, Oberkampf and Ginzburg (2008) leave measurement uncertainty out of the metric and list it as an open question (p. 2409, question 7).
- **The u-pooling area stays on the probability scale.** Ferson et al. back-transform it to physical units through a chosen reference distribution (p. 2421). uqais does not choose one, so it does not back-transform.
- **The surrogate's spread does not cover its entrance error.** Mean predictive std on the entrance rows is 0.06 Nu; the mean error is 11.25 Nu. Nothing in its inputs says x/D.
- **Thin training data.** The 40 fully developed rows are 5 values, one per Re.
- **Pr is not identified.** Pr is 0.71 on every row, so its length scale is not identified. The method doc records two Python builds on one machine fitting 14.3 and 0.345 with predictions that agreed to the reported precision.
- **Retraining may differ.** Labeled re-performance only, with versions recorded. See control 5.
- **Citations not yet confirmed against the book.** For Oberkampf and Roy (2010): the subsection, page and equation for the area metric and its point-prediction case. A secondary source cites §12.8.2.2 and Eq. (12.52), not yet confirmed. For Roy and Oberkampf (2011): the section and page of its area-metric statement.
- **Demonstration signer.** `demo-issuer.pub` identifies a demonstration issuer. Each UofA document's decision record reads outcome "Pending", role "Fixture issuer". For a real assessment, get the issuer's key by a separate route.
- **No outside re-check yet.** [`studies/outside-checks.md`](../outside-checks.md) has no filled-in row. Until one is, the preprint must say no outside person has re-checked the demos.
- **One vehicle only.** The work package rules forbid adding a second dataset here. A second vehicle is a separate decision.
- **Prior art.** Row L3 of the [claims ledger](../claims-ledger.md) (Kirsch, Fathi and Rider, Sandia slides SAND2024-05923C) already measures model error of a trained ML surrogate against independent experiment. Claude checked the ledger rows against their sources on 1 January 2027; Vishnu has not. uqais claims no new statistical method.

## Licence and attribution

- **NACA TN-1451.** Boelter, L. M. K., Young, G. and Iversen, H. W. (1948). *Distribution of heat-transfer rate in the entrance section of a circular tube.* NACA TN-1451. A US Government work, public domain. physmap's `data/REDISTRIBUTION.md`, row `naca_tn1451`, records "US Government work, public domain" and "CLEAR — shipped".
  - Year to check against the report cover: the uqais files say 1948; physmap's `REDISTRIBUTION.md` table says 1947.
- **The digitised values.** Two-reader visual digitisation of Fig. 10, made in the physmap project. physmap's `NOTICE` says digitised third-party values are covered by neither of its licences; the NACA rows are governed by their public-domain status.
- **physmap 0.2.7.** Code MIT; physmap's own curated corpus CC BY 4.0 (`LICENSE-CORPUS`). DOI in its `CITATION.cff`: 10.5281/zenodo.22950742 (the same DOI appears in the 0.2.6 file). PyPI: `physmap==0.2.7`. Git tag `v0.2.7` is commit `a9e422a341b21003152d1702c550c8289adbc494`. Runner file revision: `11441ca8cddd5c94b1eebd629a7d4755a0642300`.
- **uqais 0.1.0.** MIT. DOI 10.5281/zenodo.24884822, in `CITATION.cff` and the README's "Cite" section. The README says this DOI always points to the latest version. The same section gives the 0.1.0 version DOI: 10.5281/zenodo.24884823.
- **Signer.** UofA 0.20.0 (the README's install section). UofA JSON-LD context v0.5.
- **Method sources.**
  - Ferson, S., Oberkampf, W. L. and Ginzburg, L. (2008). Model validation and predictive capability for the thermal challenge problem. *CMAME* 197(29–32): 2408–2430. doi:10.1016/j.cma.2007.07.030. Area metric: §5.3, pp. 2416–2417 (definition) and p. 2418 (the point-prediction case and its units). u-pooling: §5.5, pp. 2420–2421.
  - Oberkampf, W. L. and Roy, C. J. (2010). *Verification and Validation in Scientific Computing.* Cambridge University Press. Chapter 12, §12.8 starts p. 524.
  - Roy, C. J. and Oberkampf, W. L. (2011). A comprehensive framework for verification, validation, and uncertainty quantification in scientific computing. *CMAME* 200(25–28): 2131–2144. doi:10.1016/j.cma.2011.03.016.

## Commands a reader runs to re-check it

Needs Python 3.12 or later and git. No model calls, no credentials. Offline after the install.

Run for these notes on 2026-12-05, on macOS with Homebrew Python 3.15.2, from a fresh PyPI install and a fresh clone of `main` at `642e948`: every expected output below matched.

**1. Clean install from PyPI.**

```sh
python3.12 -m venv uqais-check
. uqais-check/bin/activate
pip install 'uqais[runners]'
python -c "import importlib.metadata as m; print(m.version('uqais'), m.version('physmap'), m.version('vetoworld'))"
```

Expected last line: `0.1.0 0.2.7 0.3.4`.

**2. Get the signed demos.** They live in the repository, not the package. Clone it, but do not install from it.

```sh
git clone --depth 1 https://github.com/cloudronin/uqais uqais-demos
cd uqais-demos
```

**3. Verify both folders.**

```sh
uqais verify examples/model-error/entrance --trusted-key examples/model-error/demo-issuer.pub
uqais verify examples/model-error/fully-developed --trusted-key examples/model-error/demo-issuer.pub
```

Expected, for each:

```text
pass  issuer signature
pass  plan, context of use and runner pin
pass  evidence digests
pass  completeness
pass  reference rows (re-derived from the pinned runner)
pass  contamination: no reference row, or for leave-one-group-out its group, in its own training set
pass  training sets (re-derived from the pinned runner)
pass  model error and drop-one-group rule (recomputed from receipts)
pass  report
Verified a model-error bundle. The metric and the contamination check were re-derived from the receipts. The surrogate was not retrained: retraining is re-performance only.
```

**4. Check that a wrong key fails by name.**

```sh
uqais verify examples/model-error/entrance --trusted-key examples/cleanup/fixture.pub
```

Expected, with exit code 1:

```text
uqais: FAIL issuer signature: signature or document integrity failed for this key
```

**5. Check the headline numbers by hand from the receipts.** This uses only the Python standard library.

```sh
python -c "
import json, math
for name in ('entrance', 'fully-developed'):
    rows = [json.loads(l)['native'] for l in open(f'examples/model-error/{name}/receipts.jsonl')]
    d = [abs(r['nu_predicted'] - r['nu_measured']) for r in rows]
    pct = [100 * x / r['nu_measured'] for x, r in zip(d, rows)]
    band = sum(x <= r['nu_measured'] * math.hypot(r['unc_paper_pct'], r['unc_digitization_pct']) / 100 for x, r in zip(d, rows))
    print(f'{name}: D = {sum(d)/len(d):.2f} Nu, D% = {sum(pct)/len(pct):.2f}%, inside band {band} of {len(rows)}')
"
```

Expected:

```text
entrance: D = 11.25 Nu, D% = 10.61%, inside band 26 of 45
fully-developed: D = 3.14 Nu, D% = 4.64%, inside band 32 of 40
```

Or open `examples/model-error/entrance/report.md`, check one row of the per-point table (row 1: |104.22 − 161.07| = 56.85), and check that 11.25 is the mean of the "Absolute difference" column.

**6. Optional: check that the files match the digests in these notes.**

```sh
shasum -a 256 examples/model-error/entrance/*.json* examples/model-error/entrance/report.md examples/model-error/fully-developed/*.json* examples/model-error/fully-developed/report.md
```

Compare with the table "The signed files these notes rest on". Every line printed should match a digest there.

Record what you ran and saw in [`studies/outside-checks.md`](../outside-checks.md). The same steps, with the other three demos, are in [`docs/reviewer-exercise.md`](../../docs/reviewer-exercise.md).

## Pointer for Chapter 12

The same NACA TN-1451 vehicle also has two population-bound demos, `examples/surrogate/fully-developed/` and `examples/surrogate/entrance-included/` (runner `physmap-naca-entrance@1`). They come from an earlier package, not from work package A, and are not covered by these notes.
