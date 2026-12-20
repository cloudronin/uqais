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

## The 145-car analysis

Done 2026-12-10, results in `domain-check-results/README.md`. To rerun:
`python studies/drivaerml/domain_check_analysis.py --predictions .../predictions.jsonl --out DIR`
(add `--reference DIR/domain_reference.npz` for the training-only score).

## Reproduction against the authors' published scores

Status: **measured, 2026-12-10.** All 484 cars, every published column, bit for bit (largest
relative error 0; `domain-check-results/reproduction.txt`). The six-car unit test passes.

## Reference data: size and license

| what | size | status |
|---|---|---|
| STL download to build it (484 cars, one at a time, deleted after sampling) | 68.9 GB | measured (e0_checks.out.txt) |
| Local cache: 484 sampled clouds + 484 x 484 distance matrix | 57 MB + 0.9 MB | measured |
| Reference file a user needs (339 training clouds + scores), `domain_reference.npz` | 38.0 MB | measured |

Shipped as a GitHub release asset, Vishnu's choice (2026-12-10), under the data tag
`drivaerml-domaincheck-ref-v1`, made by Vishnu. SHA-256
`745dde02deecd6be898c7cac42b56ff12c0570652789a03777aeb8ada5601ec2`, pinned as `REF_SHA256` in
`domain_check.py`. The code downloads it on first use into `~/.cache/uqais` (or `UQAIS_CACHE_DIR`)
and refuses it on a hash mismatch. A local file can be given with `--reference` or
`UQAIS_DRIVAERML_REF`. The .npz is not in git. The release carries LICENSE-DATA.md and SHA256SUMS.

License: DrivAerML is CC BY-SA 4.0 (Ashton et al. 2024, arXiv 2408.11969). The sampled clouds and
the copied published scores are derived from it. Anything we ship from them must carry the same
license, credit the authors, link the license, and say it was changed (sampled and scaled). The
uqais code stays MIT; only the shipped data is CC BY-SA.
