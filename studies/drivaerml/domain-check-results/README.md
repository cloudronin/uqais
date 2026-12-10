# Step 4 for work package E: results on the 145 held-out cars

Method, zones and "large" were fixed before the data (`../domain-check-prereg.md`, 2026-12-10,
commits 8834fb4 and 758a39f). Large drag error: more than 10 drag counts.

Input: `results/predictions.jsonl` from the E full run (500 of 500 epochs, checkpoint
DoMINO.0.499.mdlus, SHA-256 fd47db7a...466c4). File SHA-256 558fa7d4...8973a, 145 rows, matches the
run's `MANIFEST.sha256`. Errors are measured against CFD (hybrid RANS-LES), not a wind tunnel.

## With the authors' score (`authors-score/`)

The authors' isolation score: 10 nearest of all 483 other public cars. With this score, "inside the
measured range" is exactly the 48 in-range cars, because the split was made from it.

**Bound per set** (largest absolute error in the set; no distribution assumed):

| set | cars | bound | median | large errors | strength | status |
|---|---|---|---|---|---|---|
| in range | 48 | 15.5 counts | 3.6 | 2 | covers 90% at 99.36% confidence | measured |
| out of range | 97 | 39.5 counts | 4.9 | 21 | covers 95% at 99.31% confidence | measured on these cars; estimate for a new car |
| outside the parameter box | 22 | 39.5 counts | 6.4 | 5 | covers 81.11% at 99% confidence | measured on these cars; estimate for a new car |

**Trend: not flat, but weak.** Error rises with the score. Rank correlation 0.20 (p 0.017).
- All 145 cars: slope 95% interval 1,326 to 8,026 counts per unit score. Excludes zero. Estimate.
- Without run 393: slope 95% interval 872 to 4,758. Still excludes zero. Estimate.
- So the rise does not rest on run 393 alone. But the score explains little: many far cars have
  small errors.

**Bound at a new car's own score** (jackknife+ upper line, all cars; estimate, never in a decision line):
17.3 counts at the inside edge (0.008292), 22.6 at 0.0093, 34.1 at the most isolated car tested
(0.011422). Past 0.011422: not assessed.

One honest catch: run 393, the most isolated car, has an error of 39.5 counts. The trend's own upper
line at its score is 34.1. The line does not cover the one car that sets its top end. Read the upper
part of the line as weak.

**How the check fails** (measured; "inside" = at or below the highest in-range score):
- Misses: 2 of the 48 cars placed inside have a large error (4.2%). Worst: 15.5 counts.
- False flags: 76 of the 97 cars placed outside have an error that is not large (78%).
- For the 22 outside the parameter box: 17 of 22 flagged cars are fine (77%).
- So the check is cautious: it rarely calls a bad car safe, but most cars it flags turn out fine.

Other measured facts: the model under-predicts drag on average (mean signed error −3.1 counts).
The five largest errors are all under-predictions, all out of range.

## With the training-only score (`training-only-score/`) — primary, as pre-registered

This is the score the domain check gives a new car: 10 nearest of the 339 training cars only.

**Reproduction first** (measured, `reproduction.txt`): from our own samples of all 484 STLs (each
checked against its Hugging Face SHA-256), every column of the authors' `chamfer_metrics.csv`
matches bit for bit on all 484 cars: nearest, mean of 10 nearest, mean of all, medoid distance,
and `ood_score`. Largest relative error: 0. Same medoid car (run 294). Scale: 5.283338. The six-car
unit test passes too.

**The sets overlap.** Against training cars only, in-range scores run 0.007458 to 0.008684 and
out-of-range scores 0.008309 to 0.013371 (measured). The inside edge is 0.008684, set by one car
(run 89; the next in-range car is 0.008519). 43 of the 97 out-of-range cars fall inside it
(listed in `analysis.txt`). So "inside the measured range" holds 91 cars, not 48.

**Bounds per set** are the same as above (same cars, same errors). The in-range bound, 15.5 counts,
applied to all 91 cars placed inside: 5 are above it (largest 19.8). It covers 86 of 91 (94.5%),
which meets its stated 90% coverage. Measured.

**Trend: not flat by the pre-registered rule, but weak.**
- All 145 cars: slope 95% interval 428 to 5,236 (excludes zero, so "not flat"). Rank correlation
  0.15, p 0.07. Estimate.
- Without run 393: slope 95% interval 168 to 2,911 (excludes zero). Rank correlation 0.13, p 0.11.
- Said plainly: by the rule fixed before the data the score predicts error. But the link is
  weak. The rank correlation alone would not pass at the usual 5% level, with or without run 393.
- Bound at a new car's own score (jackknife+ upper line, estimate): 34.8 counts at the most isolated
  car tested (0.013371). Past it: not assessed.

**How the check fails** (measured):
- Misses: 13 of the 91 cars placed inside have a large error (14%). 11 of the 13 are out-of-range cars.
- False flags: 44 of the 54 cars placed outside have an error that is not large (81%).
- Large-error share: 14% inside against 19% outside. The check barely separates good cars from bad.
- Outside the parameter box (22): 9 placed inside, 2 of them with a large error; 10 of 13 flagged are fine.

## What this means for step 4

- The check reproduces the authors' score exactly. The measurement is sound.
- As a guard on drag error it is weak. Its inside bound holds at its stated strength, but being
  "outside" says little about whether the error is large.
- Every extrapolated number above is an estimate and stays out of any decision line.

## License

The isolation scores come from DrivAerML (Ashton et al. 2024), CC BY-SA 4.0. Files here built from
them carry the same license.
