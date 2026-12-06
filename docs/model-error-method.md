# How uqais measures model error

This note covers the validation contract (`uqais-validation@1`) and its first runner, `physmap-naca-gp@1`. Code: `src/uqais/validation.py` in uqais and `src/physmap/uqais_validation.py` in physmap.

## In one paragraph

A trained surrogate predicts reference points it never trained on. uqais reports how far the predictions are from the measurements in three ways: the area validation metric for a point prediction (the mean absolute difference, in Nu and in percent), the u-pooling area for the surrogate's predictive distribution, and how many points fall inside the combined measurement uncertainty. Everything is recomputed from receipts. If dropping one group of reference points moves the metric by more than a factor of 2, the reference set is too thin, and the result is "not assessed".

## The system and the data

- **Surrogate.** `physmap.pipeline.surrogate.Surrogate`: a scikit-learn Gaussian process, Matern 5/2 with constant and white-noise terms, `normalize_y=True`, 3 optimizer restarts, `random_state=20260605`. Inputs are Re and Pr, fed to the process as (log10 Re, Pr), the same features PhysMAP's NACA vehicle and its architecture axis use. It never sees x/D.
- **Reference data.** NACA TN-1451 (Boelter, Young and Iversen, 1948), Fig. 10, bellmouth entrance, read independently by two readers: 85 rows, 5 Reynolds numbers (26,400 to 55,570) × x/D 1 to 17, air at Pr 0.71. Public domain. Each row has a measured Nu and two declared uncertainties: 3% for the paper's reproducibility and 5% for the visual digitisation. The checkout file `data/naca/cross_validated_fig10.csv` stores these as fractions (0.03, 0.05) in columns named `_pct`. The runner carries them as percentages.
- **Where the rows live.** The runner file holds the 85 rows itself. uqais pins that file by SHA-256, so the pin covers the reference values. A physmap test holds them equal to the checkout CSV.

## The split (investigation item A0)

Confirmed with `vspec.split.train_predicate` and `test_predicate` from `physmap.pipeline.vehicle_spec` on 5 December 2026, as `run_cell` in `src/physmap/benchmarks/benchmark_v0_4.py` uses them.

- Rule: training rows have x/D ≥ 10 (`NACA_X_OVER_D_CUTOFF = 10.0`); held-out rows have x/D < 10.
- Counts: 40 training rows with 5 distinct (Re, Pr) values (8 rows each, x/D 10 to 17); 45 entrance rows (9 per Re, x/D 1 to 9). No row is in neither set. These match the spec.
- Within each Re, the 8 fully developed rows carry one digitised value. So the 40 training rows are really 5 values.

Two reference sets follow from this:

| Reference set | Fits | Trained on | Predicts |
|---|---|---|---|
| `entrance` | 1 | all 40 fully developed rows | the 45 entrance rows |
| `fully-developed` | 5, one per (Re, Pr) group | the 32 rows of the other 4 groups | the 8 rows of the held-out group |

A group is every row sharing one (Re, Pr) value. Holding out whole groups keeps duplicates from leaking between training and test.

## The metrics (investigation item A1)

Notation for reference point *i*: measured value *yᵢ*, prediction *μᵢ*, predictive standard deviation *σᵢ*, declared uncertainties *pᵢ* (paper) and *gᵢ* (digitisation), in percent. There are *n* points.

### 1. Area validation metric for a point prediction (always reported)

The area metric is the area between the prediction's CDF *F* and the empirical CDF *Sₙ* of the observations, d(F, Sₙ) = ∫ |F(x) − Sₙ(x)| dx. It is in the units of the quantity. When the prediction and the observation are both single values it reduces to their absolute difference.

- Ferson, Oberkampf and Ginzburg (2008), §5.3, pp. 2416–2417 for the definition (the equation is unnumbered); p. 2418 for the reduction to a simple difference and for the units.
- Oberkampf and Roy (2010), chapter 12, §12.8 "Validation metric for comparing p-boxes", which starts on p. 524.

Each reference point is one comparison at its own condition, so uqais takes the per-point area and averages it:

- D = (1/n) Σ |μᵢ − yᵢ|, in Nu.
- D% = (1/n) Σ 100 |μᵢ − yᵢ| / yᵢ, in percent of the measured value.

A reader can check both by hand from the receipts, or from the per-point table in each report.

### 2. u-pooling area (reported when the surrogate gives a predictive distribution)

Predictions at different conditions cannot be pooled on the physical scale. u-pooling moves each observation to the probability scale through the predictive CDF at its own condition: *uᵢ = Fᵢ(yᵢ)*. If the predictive distributions are right, the *uᵢ* are standard uniform. The area metric can be applied to the *uᵢ* against the standard uniform.

- Ferson, Oberkampf and Ginzburg (2008), §5.5 "Pooling incomparable comparisons", pp. 2420–2421 (unnumbered equations). p. 2420 applies the area metric directly to the u-values against the standard uniform.

uqais takes *Fᵢ* as the Gaussian process posterior, Normal(μᵢ, σᵢ), so *uᵢ* = Φ((yᵢ − μᵢ)/σᵢ). The area is computed exactly, interval by interval, between the empirical CDF of the *uᵢ* and the line *u*:

- A_u = ∫₀¹ |Sₙ(u) − u| du.

A_u is 0 for calibrated predictive distributions and at most 0.5. uqais reports it on the probability scale and does not back-transform it. Ferson et al. back-transform to physical units through a chosen reference distribution G, yᵢ = G⁻¹(Fᵢ(yᵢ)) (p. 2421), and the results they report are back-transformed. That needs a choice of G that uqais does not make.

### 3. Measurement uncertainty

Ferson et al. (2008) leave measurement uncertainty out of the metric. They list it as an open question (p. 2409, question 7) and as future work (p. 2429, item 1). uqais does not fold it into D or A_u. It reports a separate count beside them:

- band bᵢ = yᵢ √(pᵢ² + gᵢ²) / 100, the root-sum-square of the two declared uncertainties. This is how PhysMAP's NACA loader propagates them (`Nu_unc_total_propagated`). Here it is ±5.83% of the measured value for every row.
- The report gives how many points have |μᵢ − yᵢ| ≤ bᵢ.

The surrogate's own σᵢ is not added to the band.

### 4. The drop-one-group rule (the kill rule for a thin reference)

For each (Re, Pr) group *g*, uqais recomputes D and D% without that group's points, and the change ratio r = max(D/D₋g, D₋g/D). If either form changes by more than a factor of 2 for any group, the status is **not assessed (*k* distinct reference values)**, with *k* the number of groups, and the values are shown only as the reason. The factor of 2 is the spec's default. It is signed into the plan as `drop_one_group_factor`, so it cannot be changed after the result is seen without breaking verification.

### 5. The contamination check

For every receipt, uqais checks that its row is not among its own training row IDs, and for leave-one-group-out that no training row shares its (Re, Pr) group. This check reads the receipts themselves, so a contaminated receipt is named "contamination" whoever produced it. uqais then checks that the reference values and training sets match the pinned runner file, which needs no training. The physmap runner also refuses to fit a contaminated split. Tests on both sides put a reference row, and a group sibling, into training on purpose and expect the refusal.

The entrance rows share their (Re, Pr) with training rows; only x/D differs, and the surrogate cannot see x/D. That is the situation being measured: the surrogate treats an inlet point as one it already knows. The row-level check is what holds there.

## Results

From the two signed demos in `examples/model-error/`:

| | `entrance` | `fully-developed` |
|---|---|---|
| Status | **measured** | **not assessed (5 distinct reference values)** |
| Points, fits | 45, 1 | 40, 5 |
| D (Nu) | 11.25 | 3.14, not reported |
| D% | 10.61% | 4.64%, not reported |
| u-pooling area | 0.240 | 0.060, not reported |
| Inside ±5.83% band | 26 of 45 | 32 of 40, not reported |
| Worst drop-one-group change | 1.11× | 2.83× (dropping Re = 26,400) |

Dropping Re = 26,400, the lowest Reynolds number and an extrapolation for its refit, moves the fully developed D from 3.14 to 1.55 Nu (2.02×) and D% from 4.64% to 1.64% (2.83×). One group decides that number, so it is not reported. The entrance result is stable: no group moves it by more than 1.11×.

Why the entrance u-pooling area is large. The mean predictive standard deviation on the entrance rows is 0.06 Nu. The 8 training rows at each Re are one repeated value, so the white-noise term goes to its lower bound (10⁻⁵) and the process is nearly certain at those inputs. The inlet measurements sit many standard deviations away, so most *uᵢ* are near 0 or 1. The surrogate's own uncertainty does not cover its entrance-region error, because nothing in its inputs says x/D.

## What is re-derived and what is re-performed

- **Re-derived (artifact pins):** the runner source and the receipts. From them, `uqais verify` recomputes D, D%, A_u, the band count, the drop-one-group rule and the contamination check, and re-derives every reference value and training set from the pinned runner.
- **Re-performed only:** the predictions. Retraining may differ in floating point across machines and library versions, so `verify` never retrains. The receipts record physmap, Python, numpy, scipy and scikit-learn versions and the fitted kernel. One example of why: on the same machine, two Python builds fitted different length scales for Pr (14.3 and 0.345), because Pr is 0.71 on every row and its length scale is not identified. The predictions agreed to the reported precision. A uqais test retrains and expects agreement within 0.1%, labeled as re-performance.

## Citations

- Ferson, S., Oberkampf, W. L. and Ginzburg, L. (2008). Model validation and predictive capability for the thermal challenge problem. *Computer Methods in Applied Mechanics and Engineering* 197(29–32): 2408–2430. doi:10.1016/j.cma.2007.07.030. Pages above confirmed against the typeset article.
- Oberkampf, W. L. and Roy, C. J. (2010). *Verification and Validation in Scientific Computing*. Cambridge University Press. Chapter 12, "Model accuracy assessment", pp. 469–554; §12.8 starts on p. 524 (confirmed from the publisher's table of contents). **To check against the book:** the subsection, page and equation for the area metric and its point-prediction case. A secondary source (Riedmaier et al., 2021, *Archives of Computational Methods in Engineering*, doi:10.1007/s11831-020-09473-7) cites §12.8.2.2 and Eq. (12.52) for the area metric and §12.8.3 for u-pooling. These are not yet confirmed.
- Roy, C. J. and Oberkampf, W. L. (2011). A comprehensive framework for verification, validation, and uncertainty quantification in scientific computing. *CMAME* 200(25–28): 2131–2144. doi:10.1016/j.cma.2011.03.016. The framework uqais follows. Section and page for its area-metric statement not yet confirmed.
- Boelter, L. M. K., Young, G. and Iversen, H. W. (1948). Distribution of heat-transfer rate in the entrance section of a circular tube. NACA TN-1451.
