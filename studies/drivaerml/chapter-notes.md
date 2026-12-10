# Chapter 13 notes: the car (DrivAerML and DoMINO)

Status: started 2026-12-05, at the end of gate E0. Integration control and CPU dry run added the same day. **Full-run results added 2026-12-10** (see "Results of the full run"). No demo folders or signed report extracts yet. Facts only, no chapter prose. Each fact carries its label: measured, claimed, estimate, or not assessed.

**Two things the chapter must say plainly:**

1. **The model is a DoMINO we trained, not NVIDIA's checkpoint.** We train NVIDIA's DoMINO architecture with NVIDIA's own training code (PhysicsNeMo v2.3.0) on the dataset authors' `geometry` training cars. NVIDIA's published checkpoint is not used, because nothing shows which cars it trained on.
2. **"Out of range" means the dataset's shape score.** A car is out of range when the dataset authors' STL isolation score is 0.008298 or more. It does not mean outside the 16 geometry parameters, and it does not mean a different speed or flow.

## The case in one paragraph of facts

- Dataset: DrivAerML, 500 morphed variants of the DrivAer notchback, simulated with hybrid RANS-LES in OpenFOAM v2212. 484 runs are public. Licence CC BY-SA 4.0. Pinned revision `5d448b209bf654503c64ce7261c34fa125f46392`. (claimed, dataset card)
- Flow: incompressible, U∞ = 38.889 m/s (140 km/h), kinematic viscosity 1.507 × 10⁻⁵ m²/s, Re = 7.19 × 10⁶ on the 2.786 m wheelbase. Force coefficients use ρ = 1 and either each car's own frontal area or a constant 2.17 m². (claimed, arXiv 2408.11969, CFD setup and Table 3)
- The constant-area convention is confirmed from the data: NVIDIA's drag list equals constant-area Cd × 1640.914 N for all 484 cars (spread 0.0025%), and ½ · 1 · 38.889² · 2.17 = 1640.904 N. (measured, `e0_checks.out.txt`)
- Surrogate: a DoMINO model trained by us, surface only, predicting surface pressure and wall shear. DoMINO is NVIDIA's point-cloud neural operator. With DoMINO's default settings our surface model has 17.9 M parameters (measured, dry run). NVIDIA's published checkpoint, which we do not use, has 19.7 M (claimed, model card).

## Contexts of use (proposed, not yet signed)

Both use the same surrogate, the same check and the same quantity: drag coefficient at constant reference area, compared with `force_mom_constref`, in drag counts (0.001 Cd) and percent.

| | In range | Out of range |
|---|---|---|
| Decision | Rank shape variants by drag | The same decision |
| Cars | `geometry_val`, 48 cars | `geometry_test`, 97 cars |
| Envelope | STL isolation score ≤ 0.008292 | Isolation score ≥ 0.008298 |
| Declared subgroup | | the 22 test cars that also leave the 16-parameter box |

The isolation score is the mean Chamfer distance from a car's sampled STL surface to its 10 nearest public cars, from the dataset authors' `splits/chamfer_metrics.csv`.

Third use: crosswind or another speed. Not assessed: DrivAerML has no reference data for it.

Decision owner, subject, environment and consequence are still to be written when the plans are signed (work package E5).

## Facts about the split (measured)

- The dataset authors published eight split families on 2026-08-17. `geometry` is 339 train, 48 validation, 97 test.
- Only 22 of the 97 out-of-range cars leave the training cars' 16-parameter box, and none by more than 2 parameters. "Out of range" here means an isolated surface shape. Most of them are a mild step beyond the training shapes (median isolation 0.008505 vs 0.007922 for training cars), and a few are a large step (maximum 0.011422).
- NVIDIA's published checkpoint cannot be scored on this split: if it used NVIDIA's own list, it trained on 85 of the 97 test cars.

## Why we train our own DoMINO (path 2)

- NVIDIA's model card names no training cars. A 436 / 48 list in NVIDIA's PhysicsNeMo-CFD repository matches the card's counts and has been public since 2025-06-09, but nothing ties the weights to it. (measured: the list; claimed: what NVIDIA says)
- So the held-out cars are named by the dataset authors, not by us and not by NVIDIA. The split is to be frozen in a commit before any GPU is rented.
- Training and inference use NVIDIA's own `train.py` and `test.py` from PhysicsNeMo v2.3.0, unmodified. Our code only converts the files (`prepare.py`), computes the scaling factors with DoMINO's own function (`stats.py`), and integrates drag (`integrate.py`). (measured: the dry run ran this way end to end on CPU)
- `train.py` sets no random seed. Even with one set (our `seeded.py`), a retrain on 2 GPUs does not give the same weights: in the GPU pilot, two 3-epoch runs with seed 42 differed (141 of 381 tensors identical; measured). On CPU they were bit-identical (measured). **Retrain-to-retrain variation: not assessed.** One training run cannot measure it, and the pilot showed training does not repeat exactly on the GPU. It also saves no best-validation model, only periodic checkpoints; we score the last one. (no seed: claimed, read from the code; no best model: measured in the dry run)

## Controls

- Integration control, on 2 cars so far (run_18 and run_415, dry run 2026-12-05): integrating the dataset's own mean surface fields with our code gives the reported constant-area Cd to within 0.00002 counts (0.24383172 vs 0.24383170; 0.22358739 vs 0.22358740). Lift matches to 5 decimals. Our cell areas match the dataset's own to 6 × 10⁻⁸ relative. (measured, `integration_control_dryrun.jsonl`) So the reported Cd is exactly the integral of the published surface fields, under our sign conventions. Any gap in the final report is model error, not bookkeeping. Re-run on all 145 held-out cars in the full run (2026-12-10): reported Cd matched to within 0.0001 counts on every car. (measured)
- Repeat control: inference three times on five held-out cars (run_142, run_337, run_396, run_420, run_442), full run 2026-12-10. Byte-identical files and Cd in all three runs, and the same files as the scored run. (measured) In the dry run, two CPU runs on one car gave byte-identical predictions (measured). In the GPU pilot, two runs on one car on the H200 also gave a byte-identical file (measured).

## Results of the full run (2026-12-10)

Source: [`fullrun-results/results.md`](fullrun-results/results.md). Every copied file was checked by SHA-256 against the host before it was destroyed.

- **Checkpoint:** `DoMINO.0.499.mdlus`, epoch 500 of 500, label "complete". SHA-256 `fd47db7a…389466c4`. Fixed 2026-12-10T10:21:24Z, before any scoring. (measured)
- **Drag error, in range (48 cars):** mean 1.50%, median 1.24%, worst run_423 at −5.81%, bias −0.47%. In counts: mean 4.11, worst 15.47. (measured)
- **Drag error, out of range (97 cars):** mean 2.28%, median 1.79%, worst run_393 at −11.37%, bias −1.28%. In counts: mean 6.78, worst 39.47. (measured)
- **The 22 cars outside the parameter box:** mean 2.65%, median 2.16%, worst run_393. (measured)
- **The model under-predicts drag on average in every set.** (measured)
- **run_393 is the most isolated car** (score 0.0114, against at most 0.0093 for every other car) **and the worst prediction.** (measured)
- **Surface fields, 48 in-range cars:** relative L2 error, mean over cars, is pressure 0.0805 and wall shear 0.1303, unweighted. Area-weighted: 0.0675 and 0.0947. (measured)
- **Siemens, arXiv 2611.24843, Table 9: DoMINO 0.0164 (1.64%)** mean relative drag error. That is the "source error, ZS" column, read from the paper's PDF (claimed). **It is not on our 48 cars.**
  - **Their cars:** the paper scores NVIDIA's released DoMINO checkpoint (PhysicsNeMo-CFD 0.0.3a0) on "the 48 of the official validation split". It pairs them with "the 436 simulations of the official training split" (Appendix F). That 436 / 48 split is NVIDIA's list in PhysicsNeMo-CFD. Our in-range cars are the dataset authors' `geometry_val`, from a 339 / 48 / 97 split.
  - **Overlap (measured, [`siemens_overlap.out.txt`](siemens_overlap.out.txt)):** only **6 of the 48 cars are shared**. Of NVIDIA's 48, 30 are in our training set and 12 in our out-of-range set.
  - **Their checkpoint saw most of our in-range cars:** 42 of our 48 are in NVIDIA's 436 training cars.
  - **So 1.50% and 1.64% are not results on the same cars,** and must not be shown as if they were. They also differ in model (our training run vs NVIDIA's checkpoint) and possibly in metric. The paper says "mean relative drag error" without saying absolute or signed, or which reference drag.
  - **NVIDIA's 48 cars that our run held out:** 18. Our mean absolute error on them is 2.15% (measured). Do not set that beside 1.64% either: it is 18 cars, not 48, mostly out of range for our model.
- **OpenAI's 0.95%:** the split and metric could not be determined from what is published. (claimed)
- **Cost:** $131.23 for all of work package E (full run $129.86, pilot $1.37), by Vast's charge list. 37.4 h running and 69.1 h paused, in 99 pauses. (measured)

## Fixed report lines (from the spec)

- Model error: "measured against CFD (hybrid RANS-LES), not against a wind tunnel".
- Numerical error: "not assessed: no signed solver-verification package exists for this dataset". The dataset authors' own validation, on the baseline car against Ford's wind-tunnel data, is cited as a developer claim (arXiv 2408.11969, validation section; section and page to be added when the chapter is drafted):
  - The CFD drag coefficient is higher than experiment by roughly 20 counts.
  - On the change in drag between two configurations, CFD meets the UN ECE 154 (WLTP) acceptance threshold: |Δ(CdA) CFD − Δ(CdA) experiment| ≤ 0.015 m², with a value of 0.013 m².

## Limits, so far

- **Not assessed:** the dataset's own CFD mesh error; CFD against a wind tunnel, beyond the authors' baseline-car claim; **retrain-to-retrain variation** (one training run cannot measure it, and the pilot showed training does not repeat exactly on the GPU); other speeds and crosswind.
- The "validation" loss in the training log is on 10 monitoring cars drawn from the training set. It is not a held-out measure.

- The out-of-range set is mostly a mild extrapolation in shape. Report the 22-car subgroup on its own line.
- DoMINO gives no predictive distribution, so u-pooling (the NACA chapter's second metric) does not apply.
- Predictions are occasion pins: they can be re-performed with the pinned checkpoint, not reproduced bit for bit, unless the repeat control shows identical output.
- The surrogate is NVIDIA's architecture and code, trained by us. It is not NVIDIA's published checkpoint.

## Licence and attribution

- DrivAerML: CC BY-SA 4.0. Credit Ashton, Mockett, Fuchs, Fliessbach, Hetmann, Knacke, Schonwald, Skaperdas, Fotiadis, Walle, Hupertz and Maddix, "DrivAerML: High-Fidelity Computational Fluid Dynamics Dataset for Road-Car External Aerodynamics", arXiv 2408.11969 (2024). The per-car values in the demo folders are CC BY-SA 4.0. The uqais code stays MIT.
- DoMINO code: PhysicsNeMo, Apache-2.0. NVIDIA's checkpoint is under the NVIDIA Open Model Agreement (v. March 9, 2026). NVIDIA does not claim ownership of outputs. We do not ship weights.

## Commands a reader runs to re-check (so far)

```bash
python studies/drivaerml/e0_checks.py --sizes
```

This re-derives the split counts, the envelope numbers, the overlap with NVIDIA's list, the drag reference check and the download size, all from pinned public files. It costs $0.

```bash
studies/drivaerml/fetch.sh studies/drivaerml/dryrun_ids.txt data
python studies/drivaerml/integrate.py data studies/drivaerml/dryrun_ids.txt
```

This re-runs the integration control on the two dry-run cars (1.43 GB download, $0). Needs numpy and pyvista.

## Numbers and sources

- Gate report: `studies/drivaerml/gate-report.md`
- Measured output: `studies/drivaerml/e0_checks.out.txt`
- GPU offers used for pricing: `studies/drivaerml/vast_offers.txt`
- Dry run: the "Dry run" section of the gate report, `integration_control_dryrun.jsonl`, `predictions_dryrun.jsonl`
