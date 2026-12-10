# Domain check: is a new car's surface close to the training cars?

Code: `domain_check.py` (score one STL), `build_domain_reference.py` (make the reference data and
reproduce the authors' scores). Tests: `tests/test_drivaerml_domain_check.py`.

## What it reports

1. **Score.** The mean Chamfer distance from the car's surface to its 10 nearest of the 339
   training cars. Same recipe as the dataset authors' isolation score
   (`splits/compute_chamfer_splits.py` at the pinned revision): 10,000 area-weighted surface points,
   numpy seed 42 + run number, no recentering, one fixed scale (the median bounding-box diagonal of
   the 484 public cars), symmetric Chamfer RMS. The only change: the authors measure against all
   483 other public cars; we measure against the 339 training cars only. Status: measured, per car.
2. **Placement.** The share of training, in-range (48) and out-of-range (97) cars whose own score
   is at or below this one. A training car leaves itself out. Status: measured.
3. **Label.** "inside the measured range" or "not assessed". Status of the threshold: **open**.

## Open item: the threshold

`THRESHOLD = None` in `domain_check.py`. Until it is set, every car is "not assessed".
It is set only after the E full run scores the 145 held-out cars, from their error plotted
against this score. If the score does not predict error, we say so plainly and leave the label at
"not assessed" for every car. No threshold is picked before that data is in.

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
