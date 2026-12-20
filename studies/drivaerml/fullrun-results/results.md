# DrivAerML, work package E: full-run results

One DoMINO surface model was trained on the 339 training cars for all 500 planned epochs. It was then scored on
145 held-out cars that it never saw: 48 in range and 97 out of range. The checkpoint was fixed before any car was
scored.

Every number carries a label:
- **measured**: computed here from the run's own files;
- **claimed**: someone else's published number, not re-derived;
- **estimate**: worked out from measured inputs, not measured itself;
- **not assessed**, or **not measured**: no number exists.

The files beside this one are made by `studies/drivaerml/fullrun_results.py`, from the copy of the run
(`~/uqais-e-fullrun`, every file checked by SHA-256 against the host before it was destroyed).

## A. Headline numbers

**Metric, in one line.** For each car, relative drag error = (Cd predicted − Cd reference) / Cd reference.
- Cd predicted comes from integrating the model's predicted surface pressure and wall shear over the car.
- Both use the same constant reference area: A = 2.17 m², ρ = 1, U = 38.889 m/s.
- Cd reference is the dataset's own `force_mom_constref` value.
- "Mean" and "median" are taken over the absolute errors. "Bias" is the mean of the signed errors.
- One drag count is 0.001 Cd.

### Drag error per set (measured)

| Set | Cars | Mean abs. error | Median abs. error | Worst car | Bias | Mean abs., counts | Median abs., counts | Worst, counts | Bias, counts |
|---|---|---|---|---|---|---|---|---|---|
| In range | 48 | 1.50% | 1.24% | run_423, −5.81% | −0.47% | 4.11 | 3.59 | −15.47 | −1.23 |
| Out of range | 97 | 2.28% | 1.79% | run_393, −11.37% | −1.28% | 6.78 | 4.86 | −39.47 | −4.02 |
| Outside the parameter box (subset of out of range) | 22 | 2.65% | 2.16% | run_393, −11.37% | −1.06% | 8.02 | 6.41 | −39.47 | −3.52 |

- **Bias:** every set under-predicts drag on average.
- **Out of range:** the error grows. The mean is 1.5 times the in-range mean, and the worst car is about twice as bad.
- **The worst car, run_393,** is also the most isolated car by a wide margin (isolation score 0.0114; the next is
  0.0093).

### Published figures to compare with (claimed)
- **Siemens, arXiv 2611.24843, Table 9: DoMINO 0.0164 (1.64%)** mean relative drag error. That is the "source error, ZS" column, read from the paper's PDF (claimed). **It is not on our 48 cars.**
  - **Their cars:** the paper scores NVIDIA's released DoMINO checkpoint (PhysicsNeMo-CFD 0.0.3a0) on "the 48 of the official validation split". It pairs them with "the 436 simulations of the official training split" (Appendix F). That 436 / 48 split is NVIDIA's list in PhysicsNeMo-CFD. Our in-range cars are the dataset authors' `geometry_val`, from a 339 / 48 / 97 split.
  - **Overlap (measured, [`siemens_overlap.out.txt`](../siemens_overlap.out.txt)):** only **6 of the 48 cars are shared**. Of NVIDIA's 48, 30 are in our training set and 12 in our out-of-range set.
  - **Their checkpoint saw most of our in-range cars:** 42 of our 48 are in NVIDIA's 436 training cars.
  - **So 1.50% and 1.64% are not results on the same cars,** and must not be shown as if they were. They also differ in model (our training run vs NVIDIA's checkpoint) and possibly in metric. The paper says "mean relative drag error" without saying absolute or signed, or which reference drag.
  - **NVIDIA's 48 cars that our run held out:** 18. Our mean absolute error on them is 2.15% (measured). Do not set that beside 1.64% either: it is 18 cars, not 48, mostly out of range for our model.
- **OpenAI: 0.95%.** Which cars, which split and which metric could not be determined from what is published. It
  is not comparable as it stands.

### Surface fields, 48 in-range cars (measured)
Relative L2 error, per car, over all surface cells: sqrt(Σ(pred − true)²) / sqrt(Σ true²). Wall shear uses all
three components. The table gives the mean over the 48 cars, with the median and worst car after it.

| Field | Unweighted (common form) | Area-weighted |
|---|---|---|
| Surface pressure | 0.0805 (median 0.0774; worst run_343, 0.1117) | 0.0675 (median 0.0658) |
| Wall shear, 3 components | 0.1303 (median 0.1274; worst run_220, 0.1722) | 0.0947 (median 0.0916) |
| Wall shear, x only (drag direction) | 0.1137 (median 0.1109) | 0.0740 (median 0.0720) |

The Siemens paper's pressure and wall-shear L2 numbers are on NVIDIA's 48 cars, not ours (only 6 shared), so they are not compared here.

### Per-car table and figure
- `per_car.csv`: every held-out car, sorted by isolation score. Columns: run, set, outside_parameter_box,
  isolation_score, cd_reference, cd_predicted, error_pct, error_counts. The isolation score is the dataset
  authors' `ood_score` (mean Chamfer distance to the 10 nearest public cars). Its source file's SHA-256 matches
  the one frozen in split.json.
- `fig_error_vs_isolation.png`: |drag error| against isolation score for all 145 cars. In-range cars, the
  out-of-range cars inside the parameter box, and the 22 outside it each have their own marker.
- What the figure shows, looked at, not tested: past the in-range edge the errors spread wider, but within the
  out-of-range set they do not climb steadily with the score. The one big outlier, run_393, sits far to the right.
  The formal trend and bounds belong to the domain-check analysis, done in a separate session.

## B. What makes it believable

### The scored checkpoint (measured)
- **File:** `DoMINO.0.499.mdlus`, the save after epoch 500 of 500.
- **SHA-256:** `fd47db7af6eea7ce54d62ac63fd2e2fd737e11b35b37cdc11d28f79f389466c4`.
- **Label: complete.** Training was not stopped by the budget.
- **Fixed at:** 2026-12-10T10:21:24Z, before any held-out car was scored. Every one of the 145 prediction rows
  records this same hash.
- **Seed:** 42.

### Integration control, all 145 held-out cars (measured)
- Integrating the dataset's own surface fields with our code gives the dataset's reported Cd to within
  **0.0001 drag counts** on every car. At the reported precision, that's 0.0 counts in the integration-control file.
- Our cell areas match the dataset's to a relative difference of at most 6 × 10⁻⁸.
- So every gap between predicted and reference drag is model error, not bookkeeping.

### Repeat control, 3 runs on 5 held-out cars (measured)
- All three runs gave byte-identical prediction files and identical Cd, on each of run_142, run_337, run_396,
  run_420 and run_442.
- Those files are also identical to the ones the scored result used.
- Inference repeats exactly. Training does not: see part D.

## C. The cost story

### Final spend (measured, from Vast's charge list)
The charge list covers the full-run instance from 2026-12-06 to 2026-12-10, through the destroy at 18:52Z.

| Item | Amount | Vast's line |
|---|---|---|
| GPU | $105.44 | 36.358 h at $2.900/h |
| Disk | $23.32 | 106.332 h at $0.219/h |
| Download | $1.04 | 403.2 GB at $0.003/GB |
| Upload | $0.07 | 17.3 GB at $0.004/GB |
| **Full run** | **$129.86** | |
| Pilot (three instances) | $1.37 | |
| **Work package E total** | **$131.23** | against the $175 cap |

- **Paused time:** the 69.06 paused hours billed disk only, about **$15.12** (69.06 h × $0.219/h, an estimate
  from measured hours). That is inside the disk line above. The other $8.20 of disk was billed while running.
- **The guard read high:** the budget guard's credit-based figure reached $141.80 just before the destroy. Vast's
  charges are lower. The guard counts conservatively, from credit drops and its own rate, and this table uses
  Vast's charges.
- **Billing stopped (measured):** the 10-minute check after the destroy saw the credit fall $0.24, as the instance's last minutes posted. It was flat after that ($68.8187 at 19:02Z and 19:03Z), with no instances or volumes left on the account. This table is the charge list pulled after that.

### Time (measured, from the guard's 2-minute polls and the host log)
- **Wall clock, launch to scored:** 2026-12-06 08:23Z (first poll) to FULLRUN DONE at 2026-12-10 16:33Z:
  **104.2 h**. The surface-error step finished at 18:46Z, after one more bump.
- **Running:** 37.4 h by the guard's polls; Vast billed 36.4 GPU-hours. Of that:
  - setup: environment 1 min, download of 484 cars' surface files (396 GB) 13 min, prep 9 min;
  - training: 500 epochs at a median of about 165 s each;
  - scoring: 29 chunks, mean 418 s per 5 cars, two at a time.
- **Paused: 69.1 h, in 99 pauses.** The longest was **11.0 h**, from 2026-12-07 23:50Z to 2026-12-08 10:51Z.
- **The host script started 128 times.** Each Vast restart is one start; a few starts were by hand.

### Interruptions and lost work (measured)
- **99 pauses** while the instance was rented. Each was Vast stopping the instance (a bump), not a fault in the run.
- **132 finished epochs were run again,** after bumps that came between a finished epoch and its save: 632 epoch
  records for 500 epochs. Epochs cut off partway are not counted. That cost is in the GPU hours but can't be
  split out by epoch.
- **Scoring:** 4 tries with 12-car chunks were each bumped before any chunk finished. A 5th was stopped by hand to
  switch to 5-car chunks (see below). After the switch, 2 chunks were cut short once and rerun.

### Cost per epoch
- **All-in: $0.26 per epoch** ($129.86 / 500), including setup, scoring, pauses and redone work (measured spend
  over a planned count).
- **GPU time per epoch with no waste: about $0.13** (165 s at $2.90/h). An estimate from the measured epoch time.
- Pauses and redone epochs about doubled the cost per useful epoch.

### Changes during the run, with dates (every one approved by Vishnu before it went live)
| When (UTC) | Change |
|---|---|
| 2026-12-06 10:11 | Guard fix: a paused instance is charged its disk rate, not the full rate. |
| 2026-12-06 13:44 | Save every 5 epochs instead of 10. |
| 2026-12-07 ~00:25 | Stop line $108 → $115. |
| 2026-12-07 ~12:20 | Stop line $115 → $120, plus a money stop for training at guard spend $106.60. |
| 2026-12-08 ~20:25 | Hard cap $120 → $150. Money stop unchanged. |
| 2026-12-08 ~20:35 | Train to all 500 epochs. Money stop moved to $136.60. Host time limit set to 36 h (was 107,820 s). |
| 2026-12-09 23:03 | Save every epoch instead of every 5. |
| 2026-12-10 ~02:28 | Hard cap $150 → $175. Money stop off (it never fired). Host time limit raised to 40 h. |
| 2026-12-10 ~13:50 | Scoring in 5-car chunks instead of 12 (commit 08e187b). |
| 2026-12-10 ~17:50 | After a bump during the surface-error step: wait up to 48 h. The host came back at 18:37Z. |

Neither the money stop nor the time limit ever ended training. The frozen scoring rule never changed.

### Figures and files
- `fig_epoch_vs_time.png`: epochs finished against hours since launch, with paused spans shaded.
- `epoch_time.csv`: when each epoch finished.
- `loss_history.csv`: training and validation loss per epoch, the last run of each. The "validation" loss is
  on 10 monitoring cars that are training cars, so it is not a held-out measure.

## D. What stays unchecked

Each of these is **not assessed**:
- **The dataset's own CFD mesh error.** DrivAerML gives one CFD answer per car. This work did no mesh study, so the
  numerical error inside the "reference" Cd is unknown. All the errors above are against the CFD, not the truth.
- **CFD against a wind tunnel.** The reference is simulation only. How close the CFD is to measured drag was not
  checked here.
- **Retrain-to-retrain variation.** One training run cannot measure it. The pilot showed 2-GPU training does not
  repeat exactly (two runs with seed 42 differed in 240 of 381 weight tensors, max difference 8.4 × 10⁻⁵).
  Another training run could land on a different error.
- **Other speeds and crosswind.** Every case is one speed (38.889 m/s, 140 km/h) at zero yaw.

## E. Question only, no action: scoring NVIDIA's published checkpoint on the same 145 cars

**Estimate: about $7 to $20. Nothing was run.**
- **Inference:** about 1.7 h on 2× H200, based on our measured 418 s per 5 cars, two at a time.
- **Setup:** about 20 minutes. Environment, download of the 145 cars' surface files (about 119 GB, under 5 min at
  the measured rate), fetching the checkpoint.
- **Copy-off:** about 10 minutes.
- That's about 2.2 h at $3.12/h, about $7, with no bumps. Bumps tripled our scoring time, so with them the cost
  could reach about $20.
- **Untested:** whether NVIDIA's checkpoint loads into our pinned code and config with no changes. If it needs
  their config or scaling factors, setup takes longer.
- **Label for any such result:** "cannot rule out that it trained on these cars". Whether NVIDIA's training used
  any of the 145 cars could not be determined from what is published.

## Licence of shipped data
`per_car.csv` and the prediction files hold values taken from DrivAerML (the reference Cd and the authors'
isolation score). DrivAerML is licensed CC BY-SA 4.0, so files carrying its values are shared under the same
terms, with attribution to the dataset authors.
