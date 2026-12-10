# Domain check: is a new car's surface close to the training cars?

This is step 4 of the framework for E: extrapolation with stated bounds. The method, the zones and
the definition of a large drag error were fixed before any held-out result existed:
`domain-check-prereg.md` (2026-12-10).

Code: `domain_check.py` (score one STL), `build_domain_reference.py` (make the reference data and
reproduce the authors' scores), `domain_check_analysis.py` (the 145-car analysis: plot, bounds per
set, trend with margin, how the check fails). Tests: `tests/test_drivaerml_domain_check.py`,
`tests/test_drivaerml_domain_check_analysis.py`.

## What it reports

1. **Score.** The mean Chamfer distance from the car's surface to its 10 nearest of the 339
   training cars. Same recipe as the dataset authors' isolation score
   (`splits/compute_chamfer_splits.py` at the pinned revision): 10,000 area-weighted surface points,
   numpy seed 42 + run number, no recentering, one fixed scale (the median bounding-box diagonal of
   the 484 public cars), symmetric Chamfer RMS. The only change: the authors measure against all
   483 other public cars; we measure against the 339 training cars only. Status: measured, per car.
2. **Placement.** The share of training, in-range (48) and out-of-range (97) cars whose own score
   is at or below this one. A training car leaves itself out. Status: measured.
3. **Zone.** "inside the measured range" (score at or below the highest in-range car's),
   "beyond the measured range, inside the tested range" (up to the most isolated held-out car), or
   "not assessed" (past it). The edges come from the scores alone. Status: measured.
4. **Drag-error bound**, with `--analysis`: inside, the in-range order-statistic bound (measured,
   with coverage and confidence); beyond, the trend's jackknife+ upper line, or the out-of-range
   bound if the trend is flat (estimate, never in a decision line); past the tested edge, none.

## Open item: the 145-car analysis

Waits for `results/predictions.jsonl` from the E full run. Then:
`python studies/drivaerml/domain_check_analysis.py --predictions .../predictions.jsonl --out DIR`
(add `--reference DIR/domain_reference.npz` for the training-only score once it is built).
If the trend is flat, the report says so plainly.

## Reproduction against the authors' published scores

Status: **not assessed yet.** It needs all 484 cars sampled, because a car's 10 nearest cars can be
any of them, and the scale is the median over all 484. The test recomputes six published scores
(run 1, runs 18 and 415, the highest in-range car run 343, the lowest out-of-range car run 311,
and the most isolated car run 393) to a relative error under 1e-4. The two border cars sit 7e-4
apart, so 1e-4 is tight enough to keep them in order.

## Reference data: size and license

| what | size | status |
|---|---|---|
| STL download to build it (484 cars, one at a time, deleted after sampling) | 68.9 GB | measured (e0_checks.out.txt) |
| Local cache: 484 sampled clouds + 484 x 484 distance matrix | about 59 MB | claimed (484 x 10,000 x 3 float32 + 0.9 MB) |
| Reference file a user needs (339 training clouds + scores) | about 41 MB | claimed (339 x 10,000 x 3 float32) |

How to ship the reference file is Vishnu's call, after it is built and its real size is measured.

License: DrivAerML is CC BY-SA 4.0 (Ashton et al. 2024, arXiv 2408.11969). The sampled clouds and
the copied published scores are derived from it. Anything we ship from them must carry the same
license, credit the authors, link the license, and say it was changed (sampled and scaled). The
uqais code stays MIT; only the shipped data is CC BY-SA.
