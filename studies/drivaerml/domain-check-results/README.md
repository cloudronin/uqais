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

## With the training-only score

Pending: needs the 484 sampled clouds (download started 2026-12-10 18:50Z), then the reproduction
test against the authors' published scores. Not assessed yet.

## License

The isolation scores come from DrivAerML (Ashton et al. 2024), CC BY-SA 4.0. Files here built from
them carry the same license.
