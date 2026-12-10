# Step 4 for work package E: extrapolation with stated bounds — fixed before the data

**Fixed on 2026-12-10, before any held-out result exists.** At the time of writing, training is near
epoch 480 of 500 and no held-out car has been scored. `results/predictions.jsonl` has not been read.
Nothing below may change after it is read. If something must change, the change is reported as a
change, with its date, next to the original.

## 1. "Large drag error"

A car has a **large drag error** when the absolute difference between predicted and reference drag
is **more than 10 drag counts** (|Cd error| > 0.010, on constant-area Cd, `force_mom_constref`;
`abs(error_counts) > 10` in `predictions.jsonl`).

Why 10: the decision is ranking shape variants. The 339 training cars span 208 to 341 drag counts,
with a standard deviation of 27.3 counts (measured, from the public `force_mom_constref_all.csv`;
reference values only, no model output). An error of 10 counts is about a third of that spread and
about 3.7% of the median car (272.8 counts). At that size the error is big enough to reorder variants
that differ by a typical design step. It is set from the decision and the reference data, not from
any model error.

## 2. The isolation score used

Primary: the domain check's score (mean Chamfer RMS distance to the 10 nearest of the 339 training
cars; `domain_check.py`). If the 484 sampled clouds are not built when the analysis runs, the
authors' published score (`ood_score`, 10 nearest of all 483 other public cars) is used instead, and
every line says which score it is. Both are reported if both exist.

## 3. Zones a new car can fall in

- **Inside the measured range:** score at or below the highest score among the 48 in-range cars.
  This cut-off comes from the scores alone, not from any error.
- **Beyond the measured range, inside the tested range:** above that, up to the score of the most
  isolated of the 145 held-out cars.
- **Not assessed:** above the most isolated car tested. No number is given there.

## 4. Bound per set: distribution-free, from order statistics

For a set of n held-out cars, the bound is the largest absolute drag error in the set. With no
assumption on the shape of the error distribution, only that a new car is like a random draw from
the same population as the set: the chance that this bound covers at least a fraction q of that
population is 1 − qⁿ. Fixed numbers (computed, not measured):

| set | n | coverage q | confidence 1 − qⁿ | coverage at 99% confidence, 0.01^(1/n) |
|---|---|---|---|---|
| in range | 48 | 90% | 99.36% | 90.85% |
| out of range | 97 | 95% | 99.31% | 95.36% |
| subgroup outside the parameter box | 22 | 90% | 90.15% | 81.11% |
| all held-out | 145 | 95% | 99.94% | 96.87% |

Vishnu's figures (about 90% at 99% for 48, 95% at 99% for 97) agree. The one-car form is also
given: a single new car from the same population falls at or below the set's largest error with
chance n / (n + 1) (98.0% for 48, 99.0% for 97).

The in-range bound applies to cars inside the measured range. It is labeled **measured**, with its
coverage and confidence. The out-of-range bound describes the 97 tested cars; applied to a new car
it is labeled **estimate**.

## 5. Trend of error against score, with a margin

Method: a straight line of absolute drag error against isolation score, fitted by least squares on
all 145 held-out cars, with a **jackknife+** margin (Barber, Candès, Ramdas and Tibshirani, Annals of
Statistics 2021) at α = 0.05. A new car's bound is the upper end of the jackknife+ interval at its
own score.

Why this method: jackknife+ needs no assumption on the error distribution, uses all 145 cars (no
cars set aside for calibration), and has a finite-sample guarantee: coverage at least 1 − 2α = 90%,
typically near 95%. A straight line is the simplest trend 145 cars can check; anything more flexible
would chase noise. The guarantee is marginal (averaged over cars like the 145), not at each score,
and it assumes a new car is exchangeable with the 145. The 145 were chosen by isolation score, so
this holds only for new cars drawn the same way. That is a stated limit.

**Flat rule:** if the 95% bootstrap interval of the slope (2,000 resamples of the 145 cars, seed 0)
contains zero, the trend is reported as **flat**: the score does not predict error in this data. Then
the bound for a new car is the order-statistic bound of its zone, and the line is not used. The
Spearman rank correlation is reported alongside, with no rule tied to it.

Every number from the trend is labeled **estimate** and kept out of any decision line, as the
framework does for step 4. No trend number is given above the most isolated car tested.

## 6. How the check itself fails, on the 145 cars

The check gets the same treatment as the model. Using the zones in section 3 and the definition in
section 1, report:

- **Misses:** cars placed inside the measured range that still have a large drag error. Count and
  share.
- **False flags:** cars placed outside the measured range whose drag error is not large. Count and
  share.
- The same two counts for the 22-car subgroup outside the parameter box.

With the authors' score, "inside" is the in-range set by construction (the split was made from that
score). With the training-only score the two can differ; any car that changes side is listed.

## 7. Output

`domain_check_analysis.py` writes the plot (error against score, both sets marked, the 10-count
line, the zone edges, the trend and its margin) and a text report. Every number carries one label:
measured, claimed, estimate, or not assessed.

## Addendum, 2026-12-10, still before any held-out result

Asked by Vishnu after the plan above was committed. `results/predictions.jsonl` still did not exist
on this Mac and had not been read. Nothing above is removed; these are added.

1. **Trend with and without run 393.** By the authors' score, run 393 (0.01142) sits far past every
   other held-out car (the next is near 0.0093), so the top end of the trend rests on that one car.
   The trend in section 5, with its jackknife+ margin and flat rule, is fitted twice: on all 145 cars
   (primary, used for a new car's bound) and on the 144 without run 393. Both are reported. If the
   two disagree on "flat", the report says the trend's shape rests on run 393 alone.
   A note on the flat rule, from made-up data only: the bootstrap leaves one given car out of about a
   third of its resamples (0.366 for 145 cars), so a slope made by one far car alone tends to be
   called flat. That is the intended reading.
2. **The 22-car subgroup at its real strength.** Its bound is stated as **81.11% coverage at 99%
   confidence**, and only that. The 90% / 90.15% pair in the section 4 table is not used for it.
