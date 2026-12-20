# Spec: make a uqais preprint, and the NWC27 talk, stand on real evidence

Status: ready for a build session · Written 2026-12-05 · Owner: Vishnu Vettrivel

## Why this exists

Today every uqais result is synthetic. The PhysMAP "surrogate" is the Gnielinski correlation used as an emulator. The VetoWorld agent is a scripted fixture. A preprint built on that describes a tool, not a result.

This spec closes four gaps:

| Work package | Gap it closes |
|---|---|
| A. Measured model error on a real trained surrogate | No real AI system, and model error is "not assessed" everywhere |
| B. Claims ledger | Novelty has not been checked against the closest prior work |
| C. Release uqais 0.1.0 | uqais cannot be installed from PyPI or cited (no tag, no DOI) |
| D. One outside re-check | No one outside the project has re-run a demo |
| E. DrivAerML and DoMINO (added 2026-12-05) | The NWC27 talk needs a case the NAFEMS room knows, on a surrogate we did not build |
| F. SHIFT-Wing (stretch, added 2026-12-05; superseded 2026-12-19) | An aerospace case, so the talk shows one method across a pipe, a car and a wing |
| G. Patient blood-flow surrogate (added 2026-12-05; superseded 2026-12-19) | A medical case, where one model shows claimed, measured and not assessed side by side |

The preprint these support claims only this: uqais declares a quantity of interest and context of use, bounds a task population, measures model error for one real trained surrogate against independent measurements, and leaves signed evidence anyone can re-derive. It does not need the full six steps (M1 to M3).

Two facts the plan rests on:

- **The PhysMAP flag never looks at the prediction.** Swapping in a trained surrogate gives the same population bound. What a real model adds is measured model error. That is why gap 1 and gap 2 are one work package.
- **The NACA TN-1451 data is public domain and already ships** in physmap (`data/REDISTRIBUTION.md`, row `naca_tn1451`). There is no licence blocker.

## Priority (decided 2026-12-05)

**Work package A goes first, and it is pulled ahead of the post-expo rule.** It must be released, registered in uqais and verified from a PyPI install before **January 23, 2027**. That is the session where Vishnu finishes the NWC27 extended abstract (deadline January 31), and A is the only new measured result that abstract can show.

- Start A as soon as the build session's current work is done.
- A needs one physmap tag pushed by Vishnu. Hand him the tag command as soon as the physmap release PR is merged, so the wait is his and not the session's.
- E comes after A, because it reuses A's validation contract. It is due before the talk upload on April 2, 2027, and it is the only package that spends money. See its spend cap.
- F is a stretch. It comes after E, reuses E's pipeline, and is the first package dropped. It has its own cap, set by Vishnu.
- G comes after F in order. It needs A3 and E5 only, so it can run even if F is dropped. It has no outside deadline.
- B, C and D keep their place after the WA State Gaming Expo (February 19 to 21, 2027), unless Vishnu says otherwise.
- If A cannot land by January 23, say so as early as you know, with what is done and what is left. The abstract then uses the existing paired demo only.

## Rules for the build session

- Spend stays at $0. No paid API calls. The exceptions are work packages E, F and G. Each has its own cap and needs Vishnu's explicit approval before anything is rented.
- Never commit `*.key` files.
- One branch and one PR per repository. End commit messages with the attribution lines your session gives you.
- You cannot push git tags (the proxy refuses with 403). Stop at a merged release PR and hand Vishnu the exact tag commands.
- Do not change the existing demos under `examples/` or the existing pins in `src/uqais/contract.py`, except through the runner release chain below.
- Where this spec says **Investigation item**, confirm it first and record what you found in the PR description before building on it.

### Chapter notes: every package feeds a book chapter

The book, *Uncertainty Quantification for AI Systems*, gives each case its own chapter. Vishnu writes each chapter in one 2-hour session, so the notes have to be ready before he sits down. Every work package ends by banking a notes file in its PR:

| Work package | Notes file | Feeds |
|---|---|---|
| A | `studies/naca/chapter-notes.md` | Chapter 12 (the pipe) and Chapter 7 (model error) |
| E | `studies/drivaerml/chapter-notes.md` | Chapter 13 (the car) |
| F | `studies/shiftwing/chapter-notes.md` | Chapter 14 (the wing) |
| G | `studies/bloodflow/chapter-notes.md` | Chapter 15 (the patient) |

Each notes file holds, in plain words: the two contexts of use as declared; the result table with every number traced to a demo folder; one report extract; the controls and what they showed; each limit and each "not assessed" line with its reason; licence and attribution; and the commands a reader runs to re-check it. Facts only, no chapter prose. A package is not done until its notes file is merged.

### The runner release chain

uqais trusts a runner by the SHA-256 of its file, not by its version. Any new or changed runner file goes through these steps in order:

1. Merge the runner into physmap `main`.
2. Bump physmap's version (`pyproject.toml`, `src/physmap/__init__.py`, `CITATION.cff`, `CHANGELOG.md`).
3. Build the wheel. Check that the runner file in the wheel hashes to the value you will register.
4. Hand Vishnu the tag command (`git tag -a v0.2.7 -m "..." <sha> && git push origin v0.2.7`). The tag publishes to PyPI and mints a Zenodo DOI.
5. Once the release is on PyPI, update uqais: add the revision, SHA-256 and release to `src/uqais/contract.py`, and bump the `runners` extra in `pyproject.toml`. `tests/test_runner_pins.py` keeps the two in step.
6. Verify from a clean virtual environment installed from PyPI, not from a local wheel.

## Work package A: measured model error on a real trained surrogate

**System under test.** `physmap.pipeline.surrogate.Surrogate` is a scikit-learn Gaussian process (Matern 5/2, `normalize_y=True`, 3 optimizer restarts, `random_state=20260605`). It is trained on the NACA TN-1451 vehicle's training split with inputs (Re, Pr). It never sees x/D.

**Reference data.** The vehicle's rows come from `data/naca/cross_validated_fig10.csv`: two-reader digitisation of Fig. 10, with `Nu_meas`, `Nu_unc_paper_pct` and `Nu_unc_digitization_pct`.

**Investigation item A0.** Confirm how the vehicle splits rows. Use `vspec.split.train_predicate` and `test_predicate` (see `run_cell` in `src/physmap/benchmarks/benchmark_v0_4.py`). Expected: 40 fully developed training rows with 5 distinct (Re, Pr) values, and 45 entrance rows held out. Record the actual counts and the split rule. If they differ, stop and report.

### A1. Choose the validation metric

**Investigation item.** Pick the area validation metric form and cite the page.

- Candidate 1: u-pooling (Ferson, Oberkampf and Ginzburg, 2008). Each reference point gets u = F(measured), where F is the surrogate's predictive CDF at that input. The GP posterior gives F. The metric is the area between the empirical CDF of the u values and the uniform CDF. This handles predictions at varied conditions.
- Candidate 2: the deterministic-prediction area metric in Oberkampf and Roy, chapter 12. With a point prediction this reduces to the mean absolute difference.

Report Candidate 2 always, in Nu and in percent, because readers can check it by hand. Report Candidate 1 as well if A1 confirms it applies. State how measurement uncertainty enters. At minimum, report how many points fall inside the combined uncertainty band (paper plus digitisation).

Done when: `docs/model-error-method.md` names the metric or metrics, gives the formula, the citation with page, and how measurement uncertainty is carried.

### A2. physmap validation runner

New file `src/physmap/uqais_validation.py`. Family `physmap-naca-gp@1`, contract `uqais-validation@1`. Deterministic and needs no checkout data.

It must provide:

- `CONTRACT`, `FAMILY`, `QOI` (quantity: model error of the surrogate's Nu prediction; unit: Nu and percent; reference: NACA TN-1451 Fig. 10).
- `contexts()`: the two reference sets.
  - `entrance`: train on all training rows, predict every held-out entrance row.
  - `fully-developed`: leave-one-group-out over the training rows. A group is all rows sharing one distinct (Re, Pr) value, so duplicates never leak between train and test. That gives 5 refits.
- `run(context)`: returns one receipt per reference point. Each receipt holds: `row_id`, `Re`, `Pr`, `x_over_D`, `nu_measured`, `unc_paper_pct`, `unc_digitization_pct`, `nu_predicted`, `nu_predicted_std`, `train_row_ids` (or a digest of them), and the scikit-learn and numpy versions.
- `train_ids(context)`: the training row IDs for each refit, so uqais can check for contamination.

Tests in physmap:

- Receipts regenerate byte for byte on the same machine.
- **No reference row is ever in its own training set.** For `entrance`: no held-out row in training. For `fully-developed`: no row's (Re, Pr) group in its refit's training set. This is the test that makes the number believable. It must fail loudly.
- The runner reads only shipped package data.

### A3. uqais validation contract

New file `src/uqais/validation.py`. Register `physmap-naca-gp@1` in `REGISTRY` with contract `uqais-validation@1`. Wire `plan`, `run`, `certify` and `verify` to dispatch on the contract, the same way population plans dispatch today.

- `plan`: freezes the family, the context and the declared context of use. Refuse unknown fields, the same as today.
- `run`: calls the runner and writes `receipts.jsonl`.
- `certify`: recomputes the metric from receipts alone. Checks that no receipt's row is in its own training IDs. Signs with UofA pins: the runner source and the receipts are artifact pins.
- `verify`: re-derives the metric and the contamination check from receipts and names the first check that fails.
- Report: a "Model error" section with status **measured**, the metric values, the count inside the uncertainty band, the reference set and its size, and the line "Reference rows were never used to train the surrogate they test."

**Retraining.** The signed result is re-derivable from receipts on any machine (artifact pin). Retraining the GP may differ in floating point across machines or library versions. So label retraining as re-performance only and record the versions. Do not make `verify` retrain.

### A4. Two signed demos

- `examples/model-error/entrance/`
- `examples/model-error/fully-developed/`

Both verify from a clean clone with `uqais verify <folder> --trusted-key examples/cleanup/fixture.pub`. Add both to the README's demo list and to `docs/reviewer-exercise.md`.

### Kill rule and fallback for A

- **Thin reference.** The fully developed side has 5 distinct reference values. If dropping any one group changes its metric by more than a factor of 2, report that context as "not assessed (5 distinct reference values)" and keep the entrance result. The factor of 2 is a default. Change it only with a stated reason in the PR.
- **No other dataset.** Do not add a second vehicle in this package. If the entrance result alone is too thin to report, stop and say so. A second vehicle is a separate decision.

### A is done when

- physmap release with `uqais_validation.py` is on PyPI, through the release chain.
- uqais registers `physmap-naca-gp@1`. Both demos verify from a PyPI install in a clean virtual environment.
- The contamination tests pass and fail loudly when a reference row is put into training on purpose. Add a test that does this.
- All existing uqais tests still pass and the existing three demos still verify.

## Work package B: claims ledger

New file `studies/claims-ledger.md`.

Sources:

| ID | Source |
|---|---|
| L1 | Multi-task RL guarantee, arXiv 2602.02098 |
| L2 | Wang et al., "How Catastrophic is Your LLM? Certifying Risk in Conversation" (C³LLM), arXiv 2510.03969 |
| L3 | Kirsch, Fathi and Rider, "Credibility Assessment of Machine Learning-based Surrogate Model Prediction on NACA 0012 Airfoil Flow", Sandia SAND2024-05923C, https://www.osti.gov/servlets/purl/2565140 |
| L4 | Dakota mixed aleatory-epistemic UQ (Dakota theory and user manuals) |
| L5 | pyuncertainnumber (documentation and paper, if one exists) |

For each source, one table row:

| Column | Content |
|---|---|
| What it does | One or two sentences |
| Overlap with uqais | Which of these it already covers: framework steps on AI systems; task-level population bound; chance and not-knowing kept apart; numerical error inherited from signed packages; "not assessed" as a value; signed re-checkable evidence |
| Where | Section, page or equation for every overlap claim |
| What is left open | What uqais adds beyond it |
| Checked by Vishnu | Empty until Vishnu has read the source against the row |

Then rewrite the novelty paragraph to only what the ledger leaves open. Put it at the end of the ledger, under "Novelty statement for the preprint".

Rules:

- Use your web tools to read the sources. The shell usually cannot reach arXiv or OSTI.
- Every row starts as "unverified". The build session drafts. Vishnu checks. Do not mark any row checked.
- **Pivot rule.** If one source already does the whole combination, say so in the first line of the ledger. The preprint then becomes a tool-and-evidence paper, not a method paper.

Done when: the ledger is merged with every overlap cited, and the novelty statement is drafted.

## Work package C: release uqais 0.1.0

- `CITATION.cff` at the repository root, matching physmap's format.
- `.github/workflows/publish.yml`, modelled on physmap's `.github/workflows/workflow.yml`. On a `v*` tag: run the test suite; build the sdist and wheel; `twine check --strict`; check the tag matches `pyproject.toml`'s version; publish with PyPI trusted publishing (environment `pypi`, `id-token: write`); create a GitHub release so Zenodo archives it.
- Check the built wheel in a clean virtual environment: `pip install dist/*.whl 'uqais[runners]'`, then verify all demos.
- README: change the install line to `pip install 'uqais[runners]'`. Keep the clone-and-install route for people who want the examples.

The name `uqais` was free on PyPI as of 2026-12-05. Confirm it again before releasing.

Manual steps for Vishnu (list these in the PR):

1. On PyPI, add a pending trusted publisher: project `uqais`, owner `cloudronin`, repo `uqais`, workflow `publish.yml`, environment `pypi`.
2. On Zenodo, switch on the GitHub integration for `cloudronin/uqais`.
3. Push the tag: `git tag -a v0.1.0 -m "uqais 0.1.0" <sha> && git push origin v0.1.0`.

Done when: `pip install uqais` works from PyPI, all demos verify from that install, and Zenodo shows a DOI. Add the DOI to the README and `CITATION.cff` in a follow-up PR.

If A lands after C, release it as 0.2.0 through the same workflow.

## Work package D: one outside re-check

- Update `docs/reviewer-exercise.md`: add a first section, "Install and verify from PyPI", covering a clean virtual environment, `pip install 'uqais[runners]'`, the model-error demos if A has landed, and the expected output of each command.
- New file `studies/outside-checks.md`, a template: reviewer name, affiliation, date, operating system, Python version, uqais version, the commands run, the full output, and whether every verify passed.

The build session prepares these. Vishnu finds the person and records the result. Do not fill in a check yourself.

**Fallback.** If no outside person runs it, the preprint says plainly that no outside person has re-checked the demos.

Done when: one row in `studies/outside-checks.md` is filled in by someone outside the project.

## Work package E: DrivAerML and DoMINO, the NWC27 talk case

**Why.** NACA is a pipe. The NAFEMS room knows road-car aerodynamics. DrivAerML with NVIDIA's DoMINO surrogate is the case the accepted NWC27 abstract named, and it was not in the 2026 Detroit talk, so it needs no reuse approval.

**What it produces.** Measured error of a DoMINO surrogate's drag coefficient against the dataset's CFD, for cars the surrogate never trained on, under two contexts of use: inside the training range and outside it. Signed and re-checkable, like the NACA demos.

**Depends on.** A3, the uqais validation contract. E extends it. E does not depend on B, C, D or on M1 to M3.

**Due.** Before the talk upload on April 2, 2027. When it starts is Vishnu's call.

### What is known (checked 2026-12-05, corrected by gate E0 the same day)

The gate report is [`studies/drivaerml/gate-report.md`](../studies/drivaerml/gate-report.md). Sizes, split facts and the drag convention below are measured there.

| Fact | Source |
|---|---|
| DrivAerML: 500 morphed variants of the DrivAer notchback, hybrid RANS-LES, 484 runs public, CC BY-SA 4.0 | https://huggingface.co/datasets/neashton/drivaerml |
| Per run: `drivaer_i.stl` (about 140 MB), `boundary_i.vtp` (about 640 MB), `volume_i.vtu` (about 49 GB, in two parts), `force_mom_i.csv`, `force_mom_constref_i.csv`, `geo_ref_i.csv`. Combined: `force_mom_all.csv`, `force_mom_constref_all.csv`, `geo_parameters_all.csv`. Pinned revision `5d448b209bf654503c64ce7261c34fa125f46392` | same |
| The dataset ships official splits in `splits/manifest.json`, documented in `splits/README.md`, added 2026-08-17. Eight families: `full`, `medium`, `scarce`, `super_scarce`, `geometry`, `high_drag`, `low_drag`, `rear_separation`. `geometry` is 339 train, 48 validation, 97 test. Its test set is the 20% most isolated cars by STL-surface Chamfer distance, not by the geometry parameters: only 22 of the 97 leave the training cars' 16-parameter box | same; measured in the gate report |
| NVIDIA publishes a pretrained DoMINO checkpoint (revision `35b1bf1`, 2026-04-29) under the NVIDIA Open Model Agreement. Its model card trains on 436 cars and holds out 48, about a fifth of them the lowest and highest drag cases, and does not list the run IDs. A 436 / 48 list in PhysicsNeMo-CFD (`workflows/benchmarking/drivaer_ml_files/`, public since 2025-06-09) matches those counts, but nothing ties the weights to it | https://huggingface.co/nvidia/domino_drivaerml; https://github.com/NVIDIA/physicsnemo-cfd |
| DoMINO training reads a training directory and a validation directory (`data.input_dir`, `data.input_dir_val`). Point sampling is random. Multi-GPU runs through `torchrun`. The README says training takes "just over 4 hours, with eight H100 GPUs", without saying how many epochs or which model. The checkpoint's card says up to 500 epochs on one GB200 node. Training tracks the best validation loss and resumes from the latest checkpoint. (In v2.3.0 it saves only periodic checkpoints, never a `best_model`: measured in the dry run.) | https://docs.nvidia.com/physicsnemo/26.05/physicsnemo/examples/cfd/external_aerodynamics/domino/README.html |
| Surface data only is 379.7 GB for all 484 runs (68.9 GB stl plus 310.8 GB boundary files). The volume files, 23.1 TB, are not needed for drag | measured from the file listings, gate report |
| Flow conditions for both force files: U∞ = 38.889 m/s, ρ = 1, kinematic pressure. `force_mom_constref` uses A = 2.17 m² for every car; `force_mom` uses each car's own area. NVIDIA's drag list equals constant-area Cd × 1640.9 N for every car | arXiv 2408.11969, Table 3; measured in the gate report |

### E0. Gate: confirm before anything is rented (investigation items)

| # | Question | Why it matters | Where to look |
|---|---|---|---|
| E0.1 | What do the split families hold out, exactly? Read `splits/README.md` and `splits/manifest.json`. Does the `geometry` family have a training set, an in-range held-out set and an out-of-range held-out set? | Decides the two contexts of use | The dataset repo |
| E0.2 | Can NVIDIA's checkpoint be tied to a named list of held-out run IDs (training config, PhysicsNeMo-CFD benchmark files, or the manifest's `full` family)? | Decides path 1 or path 2 below | PhysicsNeMo and PhysicsNeMo-CFD repos; the model card |
| E0.3 | How is drag computed from predicted surface pressure and wall shear, and which reference file does it compare to (`force_mom` or `force_mom_constref`)? Which reference area and velocity? | The number must mean what the dataset's number means | PhysicsNeMo-CFD; arXiv 2408.11969 |
| E0.4 | Is surface-only training and inference supported in the current release, and which config keys select it? | Keeps the data at 320 GB and not 31 TB | DoMINO `conf/config.yaml` |
| E0.5 | Can inference be seeded? Is it repeatable on the same GPU? | Decides how predictions are labeled | DoMINO `test.py` |
| E0.6 | Do CC BY-SA 4.0 and the NVIDIA Open Model Agreement allow publishing per-car reference and predicted drag values in a public repo, and what notice is needed? | The demo folder ships those values | The two licence texts. Record what they say. This is not legal advice; flag anything unclear to Vishnu |

Record every answer in the PR description. If E0.1 or E0.3 cannot be answered, stop and report.

**Answered 2026-12-05** in [`studies/drivaerml/gate-report.md`](../studies/drivaerml/gate-report.md), at $0:

- E0.1: pass. `geometry` has 339 / 48 / 97, but its out-of-range set is defined by surface isolation (see E2).
- E0.2: could not determine. No file ties the weights to a list of cars. Path 2 is the default.
- E0.3: pass. Compare with `force_mom_constref` (A = 2.17 m², ρ = 1, U = 38.889 m/s). The DoMINO and PhysicsNeMo-CFD code compares predicted fields with CFD fields, never with the force file, so the integration control is required.
- E0.4: pass. `model.model_type: surface`. Curator `main` reads the volume files for DrivAerML, and the dry run found PhysicsNeMo v2.3.0's raw VTK reader is a stub; see `prepare.sh` in E3.
- E0.5: inference can be seeded. On the H200, two inference runs on one car were byte-identical (GPU cost pilot, 2026-12-06); training on 2 GPUs is not repeatable even with a seed. On CPU, two runs were byte-identical (dry run). Predictions stay occasion pins until the repeat control shows otherwise on the GPU.
- E0.6: pass, with a `NOTICE.md` in each demo folder (CC BY-SA 4.0 for the data files; NVIDIA's outputs clause for path 1). Three points are flagged to Vishnu in the gate report.

### E1. Choose the path

- **Path 1, use NVIDIA's checkpoint.** Only if E0.2 gives a named held-out list. Inference only. About 2 to 4 GPU hours. Its held-out set would be NVIDIA's 48, not an official family: if the checkpoint used NVIDIA's list, it trained on 85 of the 97 `geometry` test cars. Its out-of-range cars (about 10) are chosen by drag, which selects on the answer.
- **Path 2, train DoMINO ourselves.** Default if E0.2 fails. Train surface-only on the training set of one official split family, so the held-out cars are named by the dataset authors and not by us. Planning estimate: 35 to 50 GPU hours (earlier drafts said both; neither is measured). The first paid hour is a pilot that times the epochs and projects the total before training commits.

For path 2, default to the `geometry` family, because it holds out by shape, which is an input a user can check before running the model. Use `high_drag` or `low_drag` only if `geometry` does not give an in-range and an out-of-range held-out set. Holding out by drag selects on the answer, so say that plainly in the report if it is used.

**Freeze the split first.** Commit the list of training, in-range and out-of-range run IDs, with the dataset revision hash, before any GPU is rented. The commit date is the evidence that the split was not chosen after seeing results. The same commit fixes the 10 training cars used to monitor loss, the 20 pilot cars, and the subgroup declared in E2. It fixes the epoch count by a rule; the number itself goes in a second commit after the cost pilot and before the full run, because only the pilot's timing can say what the cap allows. The pilot reports no accuracy, so it cannot steer the number. Done 2026-12-05 in commit `94bce32` (`studies/drivaerml/split.json`, re-derived by `freeze_split.py --check`).

**The in-range cars never pick the checkpoint.** The dataset README allows the validation set to be used for model selection, and DoMINO tracks the best validation loss. (In v2.3.0 it only logs it: its `best_model` folder stays empty and it saves periodic checkpoints, measured in the dry run.) Here `geometry_val` is the in-range test set. So train for the fixed number of epochs, use the final checkpoint, and point `input_dir_val` at the 10 fixed training cars.

### E2. The two contexts of use

Same surrogate, same check, two declared uses:

- **In range:** rank shape variants inside the shape range the surrogate was trained on.
- **Out of range:** the same decision for shapes outside that range.

Each context of use declares the decision, subject, environment, consequence and decision owner, the same as every uqais plan. For the `geometry` family the envelope is the dataset authors' STL isolation score: the mean Chamfer distance from a car's sampled surface to its 10 nearest public cars (`splits/chamfer_metrics.csv`). In range is 0.008292 or less, out of range is 0.008298 or more. A user can compute it from a new car's STL before running the model. Only 22 of the 97 out-of-range cars leave the 16-parameter box, so the report gives that 22-car subgroup on its own line. The subgroup is declared in the frozen split, not after the run.

A third use, crosswind or a different speed, has no reference data in DrivAerML. Its report line reads "not assessed". Do not estimate it.

### E3. The GPU run

All scripts live in `studies/drivaerml/`. They are not a uqais runner and are not installed with uqais.

- `fetch.sh`: downloads only the stl, boundary and force files for the runs in the frozen split, at the pinned dataset revision. Records a SHA-256 for every reference force file.
- `prepare.sh`: surface-only preprocessing, by the route the dry run picked: `fetch.sh`, then `prepare.py` writes one `.npz` per training and validation car with the eight arrays DoMINO v2.3.0 reads for a surface model (the same arrays and scaling as Curator's surface-only recipe at tag `PNM-25.11-Compatible`), then `stats.py` computes the scaling factors from the training cars only. Why not the routes this spec first named: PhysicsNeMo v2.3.0's raw VTK reader is a stub that cannot read a VTP, and DoMINO's own `compute_statistics.py` always asks for volume fields (both measured in the dry run). The Curator tag was not tried. Not Curator `main`: its DrivAerML recipe builds a domain mesh from the 49 GB volume files.
- `train.sh` (path 2 only): NVIDIA's `train.py`, unmodified, surface-only, with checkpoints saved often enough that a paused instance loses under 30 minutes. Resumes from the latest checkpoint. Copies each checkpoint and the scaling factors off the instance every minute, so a destroyed instance also loses under 30 minutes. Each save is about 113 MB (40 MB weights plus 73 MB optimizer state) and all are kept. `train.py` sets no random seed.
- `predict.py`: runs NVIDIA's `test.py`, unmodified, with the training run's own config, on every held-out car. Integrates drag with ρ = 1, U = 38.889 m/s and A = 2.17 m², compares it with `force_mom_constref`, and writes `predictions.jsonl`: run ID, predicted drag, reference drag, checkpoint SHA-256, PhysicsNeMo version, GPU model, seed if one exists. DoMINO's `inlet_velocity: 30` and `air_density: 1.205` are training scaling constants, not DrivAerML's flow conditions.
- `budget_guard.py`: destroys the instance when spend reaches the cap. Spend is read from the account's credit balance, so disk and download count too. Alerts if the instance is paused, because a paused instance still bills storage. After 2 hours paused, Vishnu chooses: raise the bid within the cap, or destroy the instance and restart on another host from the copied checkpoint.
- `cpu_shim.py` (dry run only): lets NVIDIA's unmodified scripts start on a machine with no NVIDIA GPU, by standing in for the GPU memory monitor (NVML), the profiler ranges, and a `cupy` import that `test.py` never calls. It touches nothing in the model, data or loss. The GPU run does not use it.

Two controls, both required:

- **Integration control.** Integrate the dataset's own surface fields with the same code and compare to the dataset's reported drag. Report the gap per car. If the median gap is larger than the model error, the drag comparison is not usable; stop and report.
- **Repeat control.** Run inference three times on five held-out cars. Report the spread. This is the chance term for a model that samples points at random.

Dry run before renting: every script must run end to end on CPU with two cars and a one-epoch training, in the build session's own workspace. Its first step is the integration control on those two cars (about 1.6 GB of downloads), which is the cheapest early read on whether the drag comparison is usable.

**Dry run done 2026-12-05, passed, $0** (details in the gate report). Two `geometry` training cars, 1.43 GB. Integration gap under 0.0001 counts on both. One CPU epoch: 10.5 s. CPU inference on one car: 988 s, 12.2 GB.

### E4. Renting on Vast.ai

- **Spend cap: $120 for this package, approved by Vishnu on 2026-12-05.** It replaces the $100 proposal. It covers E only; F and G stay at $0 until their own caps are set. Everything counts against it: GPU, disk, download, upload and paused days.
- **Host: the 2× H200 host in Canada** (Vast machine 156634, host 539016; listed 2026-12-06 05:44 UTC at a $2.632 minimum bid, disk $0.197 per GB per month, download $0.0026 per GB). It is verified but not a datacenter host. Vishnu accepts that: the cheaper pause matters more to him than the filter. **If that host is not listed on the day, stop and ask Vishnu. Never fall back to the H100 host, or any other host, without his approval.**
- The instance runs on Vishnu's Vast account. The build session never sees, holds or commits the API key, and never holds payment details.
- **Order, no step skipped:** (1) the $0 two-car dry run (done); (2) the split committed before renting (done: `studies/drivaerml/split.json`); (3) cap and host recorded here and in the gate report; (4) the GPU cost pilot below; (5) a new price from the pilot's measured numbers, and Vishnu confirms or changes the cap; (6) the full run: a fixed number of epochs, last checkpoint scored.
- **GPU cost pilot, before the full download.** Same host. The 20 pilot cars in `split.json` (training cars only); never the full dataset. Measure: seconds per training step at the planned settings, and steps per epoch at full scale; prep time per car; peak GPU memory at the planned batch size; download speed on that host; whether two runs with the same seed give the same result; inference time per car. Then destroy the instance and confirm charges have stopped. **Pilot limit: $10, inside the $120.** Stop at $10 even if a measurement is missing, and say which. The pilot reports cost and timing only, labeled measured in the gate report, and no accuracy number. Do not start the full run after it: report the new price, with the arithmetic and which inputs are measured or still estimates, and wait for Vishnu.
- **Pilot tools** (in `studies/drivaerml/`, tested at $0): `pilot_launch.sh` rents host 156634 only, and only at a minimum bid of $2.90/h or less, else rents nothing; `pilot.sh` runs every measurement unattended and prints no loss or drag; `budget_guard.py --cli --cap 10` stops the pilot before $10, counting the larger of the credit drop and rate × time, and `--confirm-stopped` checks the charges stopped. The environment (`pilot_env.sh`) must install NVIDIA's `cuml` 26.2 or later: DoMINO's GPU neighbour search needs it and its requirements list leaves it out. Without it the search falls back to brute force and cannot fit in GPU memory.
- **Planned training settings:** PhysicsNeMo v2.3.0 defaults plus the three ways NVIDIA's published surface checkpoint config differs: `model.model_type: surface`, `model.surface_points_sample: 256000`, `model.geometry_rep.geo_processor.surface_sdf_scaling_factor: [0.04]`. Batch size 1 per GPU, 2 GPUs.
- **Money rules during the full run:** report spend to date in every report to Vishnu. If the instance is paused for more than one day, tell Vishnu; do not let it sit. The first hour of full training re-checks the projection; stop if it projects over 90% of the cap ($108), and report the projection either way. At $108 spent, stop and report, even if the run is not finished. No rerun without a new approval. When the run is done and the checkpoints are copied off, destroy the instance and confirm the charges have stopped.
- Original offer filter (no longer the rule for E, kept for the record): verified datacenter host, H100 SXM, reliability 99% or better, at least 1 TB disk available (allocate 800 GB; disk is billed per allocated GB), at least 1 Gbps download, maximum duration of 7 days or more. Check the bandwidth and storage rates on the offer before bidding.
- Interruptible is fine. On 2026-12-05 a verified Czechia datacenter listed 1 H100 at $0.715 an hour and 2 H100s at $1.415 an hour on the same machine. Prefer 2 GPUs: about the same cost and about half the wall time.
- **Storage and bandwidth, checked 2026-12-06 04:29 UTC.** The filter matched only that host. It charges $0.664 per GB per month for disk ($0.73 an hour for 800 GB, billed paused or not) and $0.0378 per GB of download ($15 for 400 GB). The cheapest offer with more memory, 2× H200 in Canada at a $2.632 minimum bid, charges $0.216 an hour for 800 GB and about $1 for the download, but it is not a datacenter host. Prices are in `studies/drivaerml/vast_offers.txt`.
- **GPU cost pilot done 2026-12-06, $1.37 spent.** All measurements taken (gate report). New price from them: 1.027 s per step × 170 steps + 4.3 s validation = 179 s per epoch; 500 epochs = 24.8 h; with download, prep, inference and gaps (4.4 h) at $3.116/h plus $1.04 download, **about $92 for the full run, about $94 for E with the pilot**, under the $108 stop line. The full run waits for Vishnu's answer on the cap.
- **Full run approved by Vishnu on 2026-12-06** at about $92, under the $120 cap; stop line $108 counting the pilot. Guard at $106.63, seen polling before training. First hour of training is the timing check: over $108 projected → stop, destroy, report; never cut epochs or raise the bid. Report every bump with spend; minimum bid above $2.90 → stop and ask; pause over 2 hours → tell Vishnu. `split.json` fixes 500 epochs, a save every 10, seed 42, and the budget-stop rule (last saved checkpoint scored, labeled "stopped by budget", fixed before any inference). The run resumes after a bump (`fullrun.sh`, rehearsed at $0). Retrain-to-retrain variation is not assessed. No rerun without a new approval.
- Earlier planning estimate, replaced by the pilot price: path 2 is about 31.5 instance hours (25 of them training on 2 GPUs), about $80 to $86 clean and about $141 with one rerun, once disk and download are counted. Path 1 is about $5. The earlier figure ($35 clean, $70 with a rerun) left out disk and download. The approved $120 covers one clean run on the H200 host (about $84) with room for the pilot, not a full rerun. The pilot's measured numbers replace this estimate.
- Destroy the instance as soon as `predictions.jsonl`, the logs and the final checkpoint digest are copied off. Stopping it is not enough; storage keeps billing.

### E5. uqais side

Extend `uqais-validation@1` with a recorded-predictions family, `drivaerml-domino@1`.

- The runner is pure Python with no torch. It pairs `predictions.jsonl` with the reference values, declares the two contexts, and returns the training run IDs.
- **Design choice, default given:** ship this runner inside uqais (`src/uqais/runners/drivaerml.py`), registered with its own file SHA-256. It has no natural home in physmap or vetoworld, and a third package would add a release chain for one file. Change this only if Vishnu says so.
- Pins: the reference force files are artifact pins (dataset revision plus file digest; anyone can re-fetch and match). The predictions are occasion pins: they can be re-performed with the pinned checkpoint, not reproduced bit for bit, unless E0.5 shows inference is repeatable.
- `certify` and `verify` recompute the metric from receipts and check that no held-out run ID is in the training list.
- Metric: mean absolute drag difference in drag counts and in percent, per context, on constant-area Cd (`force_mom_constref`). One drag count is 0.001 in Cd. DoMINO gives no predictive distribution, so the u-pooling form from A1 does not apply here.

Report wording, fixed:

- Model error: "**measured against CFD** (hybrid RANS-LES), not against a wind tunnel".
- Numerical error: "not assessed: no signed solver-verification package exists for this dataset". The dataset authors' own validation is cited as a developer claim with its source.
- The integration gap and the repeat spread each get their own line.

### E6. Demos

- `examples/model-error/drivaerml-in-range/`
- `examples/model-error/drivaerml-out-of-range/`

Each verifies from a clean install with `uqais verify`. Each folder carries the attribution and licence notice E0.6 calls for.

### Kill rules and fallbacks for E

- **Cap reached** before a full result: stop, destroy the instance, report what exists. Do not ask for more in the same session.
- **Integration control fails:** no drag claim. Fall back to surface-pressure error at the dataset's own cell centres, or report the case as not usable.
- **No usable in-range and out-of-range pair** from the official splits: report one context only and say so. Do not invent a split after training.
- **Cannot finish before April 2, 2027:** the talk uses the NACA result from A (one Gaussian process surrogate) plus the two-ends result from M1. Running boosted trees and a DeepONet on NACA as well is not in this spec.
- **$0 fallback, only if Vishnu asks for it:** a small model trained on `geo_parameters_all.csv` and `force_mom_all.csv` on a laptop. Same data, but it is our model and not NVIDIA's.

### E is done when

- The split was committed before the GPU run, and the commit predates the first training log line.
- Both demos verify from a clean install. All earlier demos still verify.
- The contamination test passes, and fails loudly when a held-out run ID is added to the training list on purpose.
- The report shows the fixed wording above, the integration gap and the repeat spread.
- Total spend is recorded in the PR description and is at or under the cap.

## Work package F: SHIFT-Wing, the aerospace case (stretch)

**Superseded (2026-12-19).** The surrogate-track spec (`docs/shared-split-spec.md`) puts the bound claim on the race car holdout and the case studies on the cold plate, SuperWing, CarBench, DrivAerML and the pipe. This package is kept for the record and is not built.

**Why.** It rounds the talk out to one method across a pipe, a car and a wing. Everyone in aerospace CFD knows the NASA Common Research Model. Unlike DrivAerML, this dataset varies flight conditions as well as shape, so "outside the trained flight conditions" is a context of use an engineer would recognize.

**What it produces.** The same result as E, on a wing: measured error of a DoMINO-type surrogate's force coefficient against the dataset's CFD, on cases it never trained on, in range and out of range.

**Depends on.** E finished. F reuses E's scripts, E's uqais code and E's report wording. If F needs new uqais code beyond a second family entry, stop and report, because that means E was built too narrowly.

**Due.** Before the talk upload on April 2, 2027. F is the first thing dropped if time or money runs short. The talk loses nothing it already had.

### What is known (checked 2026-12-05)

| Fact | Source |
|---|---|
| SHIFT-Wing is built on parametric variants of the NASA Common Research Model wing-body, simulated by Luminary Cloud. Sources disagree on the count: "hundreds", "several thousand" and "over 4,000" | https://huggingface.co/datasets/luminary-shift/Wing ; arXiv 2601.18707 ; press coverage |
| Shape, Mach number and angle of attack all vary | arXiv 2601.18707, appendix F.4 |
| Licence is CC BY-NC 4.0. Access is gated: the user must log in and agree to share contact details | https://huggingface.co/datasets/luminary-shift/Wing |
| A sample of about 100 cases with no volume data is at `luminary-shift/Wing-sample` | https://huggingface.co/datasets/luminary-shift/Wing-sample |
| Luminary's released model was trained with NVIDIA PhysicsNeMo using DoMINO, and is offered for non-commercial use | the dataset README; press coverage |

### F0. Gate: confirm before anything is downloaded or rented (investigation items)

| # | Question | Why it matters |
|---|---|---|
| F0.1 | What does CC BY-NC 4.0 allow here? Can per-case reference and predicted values be published in the uqais repo, and under what notice? Does the non-commercial term conflict with how the repo is licensed or with Vishnu's commercial work (Proofwright, consulting)? | This can stop F outright. Record what the licence says. This is not legal advice. Put the question to Vishnu and wait for his answer before publishing any SHIFT-Wing value |
| F0.2 | Vishnu must accept the dataset's access terms himself. The build session does not accept terms or share contact details on his behalf | Access is gated |
| F0.3 | How many cases, how large is the surface data, and what are the Mach and angle-of-attack ranges? | Sizes the disk, the run and the cap |
| F0.4 | Does the dataset give force coefficients per case (lift, drag), and by what convention? | Sets the quantity of interest |
| F0.5 | Is there an official split? Does Luminary name which cases its released model never saw? | Decides path 1 or path 2, as in E |
| F0.6 | Does E's pipeline run on the 100-case sample without code changes beyond config? | Proves the reuse claim before money is spent |

Do F0.6 on the sample at $0 before any rental.

### F1. Path and split

Same two paths as E. Use Luminary's released model only if its held-out cases are named. Otherwise train with E's scripts.

If we train, hold out by flight condition, not by result: one band of Mach number or angle of attack is kept out of training entirely. Choose the band from the ranges found in F0.3 and write down the reason. **Freeze and commit the split, with the dataset revision, before any GPU is rented.**

### F2. Contexts of use

- **In range:** predict the force coefficient for shapes and flight conditions inside the trained ranges.
- **Out of range:** the same decision at flight conditions outside the trained band.

Anything the dataset does not cover, for example high-lift configurations or a wind-tunnel comparison, reads "not assessed".

### F3. Run, uqais side and demos

Exactly as E3, E5 and E6, with these differences only:

- Family name `shiftwing-domino@1`.
- Both controls from E are required: the integration control and the repeat control.
- Demos: `examples/model-error/shiftwing-in-range/` and `examples/model-error/shiftwing-out-of-range/`, each with the attribution F0.1 calls for (NASA for the CRM, Luminary Cloud for the dataset).

### F4. Spend

- **$0 until Vishnu sets a cap for F.** The build session proposes one after F0.3, with its arithmetic. F does not draw on E's $120.
- Same Vast.ai rules as E4: Vishnu rents and holds the key, verified datacenter host, budget guard, destroy the instance when done.
- Rough guess only, not sized: $50 to $150.

### Kill rules for F

- **F0.1 unclear or unfavourable:** stop. Publish nothing from SHIFT-Wing.
- **F0.6 fails:** stop and report what in E has to change. Do not fork E's scripts.
- **E not finished, or the cap for F not set, by the time F would start:** drop F.
- **Cap reached:** stop, destroy the instance, report what exists.

### F is done when

- The split commit predates the first training log line.
- Both demos verify from a clean install, and every earlier demo still verifies.
- The contamination test passes and fails loudly when a held-out case is added to training on purpose.
- Spend is recorded and at or under the cap Vishnu set.

## Work package G: patient blood-flow surrogate, the medical case

**Superseded (2026-12-19).** The surrogate-track spec (`docs/shared-split-spec.md`) puts the bound claim on the race car holdout and the case studies on the cold plate, SuperWing, CarBench, DrivAerML and the pipe. This package is kept for the record and is not built.

**Why.** Medical devices are the beachhead, and A, E and F are a pipe, a car and a wing. This is an open, published surrogate for blood flow in patient vessels. It is also the cleanest picture of what uqais is for: on one model, the developers' number is a claim, the in-range error can be measured, and the new-patient error has never been assessed by anyone.

**What it produces.** Measured error of the Stanford graph-network blood-flow model (Pegolotti et al.) against 3D simulation, for new flow conditions on patients it trained on, and for a patient it never saw.

**Depends on.** A3 and E5 (the validation contract and its recorded-predictions mode). It comes after F in order, but it does not need F. If F is dropped, G can still run.

**Due.** No outside deadline of its own. It serves the preprint and the book. If Vishnu wants it in the talk, the upload is April 2, 2027.

**Plain limit, to keep in every artifact.** This is patient anatomy, not a medical device. The reference is 3D simulation, not patient measurement. Nothing here is a clinical claim.

### What is known (checked 2026-12-05)

| Fact | Source |
|---|---|
| Eight patient models from the Vascular Model Repository, 310 simulations: five healthy aortas (0090_0001, 0091_0001, 0093_0001, 0094_0001, 0095_0001) with 32 runs each; an aortofemoral aneurysm (0140_2001), a healthy pulmonary tree (0080_0001) and an aortic coarctation (0104_0001) with 50 runs each | arXiv 2303.07310 |
| Runs differ by a random scaling of the inlet flow and of every outlet boundary setting. The paper gives the range as 0.8 to 1.2 in one place and 0.8 to 1.8 in another | same |
| Reference solver is SimVascular, 3D, rigid walls. Mesh details and the 3D time step are not reported | same |
| Quantities of interest: cross-section average pressure and flow rate at centerline nodes. Errors are normalized sums of squares over branch nodes (the paper's equations 5 and 6) | same |
| Every reported test is on a patient seen in training: 10-fold cross-validation on the five aortas (144 train, 16 test), 5-fold on the other three. No experiment holds out a whole patient. The authors list unseen geometries as future work | same |
| Hyperparameters were tuned against rollout error on the test set | same |
| Developer claim: errors below 2% for pressure and 3% for flow rate, given adequate training data | same, abstract |
| Code is MIT at StanfordCBCL/gROM. Data and some trained models are in a Google Drive folder, `gromdata`, with no stated terms | https://github.com/StanfordCBCL/gROM ; https://drive.google.com/drive/folders/1IByz6kyouNtNgnOxKrFK4DnAVu2yh6S1 |
| NVIDIA ships the same model as a PhysicsNeMo example and says it trains on a CPU or a single GPU | https://docs.nvidia.com/physicsnemo/26.05/physicsnemo/examples/healthcare/bloodflow_1d_mgn/README.html |

### G0. Gate: confirm before training (investigation items)

| # | Question | Why it matters |
|---|---|---|
| G0.1 | What terms cover the `gromdata` files and the Vascular Model Repository models? May per-run errors derived from them be published? If the terms are missing or unclear, draft a short note to the authors for Vishnu to send, and wait | Can stop G. Not legal advice; record what the terms say |
| G0.2 | Can the build session download the Drive folder? If not, Vishnu downloads it. Record a SHA-256 for every file | The folder has no revision pin, so the digests are the only identity the data has |
| G0.3 | Which code runs today with the least change: the gROM repo or the PhysicsNeMo example? Pin the commit | Picks the toolchain |
| G0.4 | Does the data match the paper: eight models, 32 and 50 runs? What is the real range of the scaling factors, and are the factors recorded per run? | Sets the in-range envelope and settles the paper's 1.2 versus 1.8 |
| G0.5 | How long does one training take on a laptop CPU and on one H100? | Sizes the split design and the cap |
| G0.6 | Can the code train on a chosen subset of patients and test on another, without changes to the model? | The whole package rests on holding out a patient |
| G0.7 | Can a model trained on aortas take the coarctation or pulmonary model as input at all (same node and edge features, same boundary-condition types)? | Decides whether the hard rung below exists |

### G1. The split, frozen before training

Use the five healthy aortas.

- **New patient (out of range).** Leave one whole patient out: train on four aortas, test on every run of the fifth. Do this for all five patients if G0.5 shows five trainings are affordable. That removes any choice of which patient to hold out. If only one training is affordable, hold out 0095_0001, chosen here in advance and for no reason other than being last in the list.
- **Known patient (in range).** In each training, also hold out 10% of the runs of the four training patients, chosen by a seeded draw. Augmented copies of a run stay with their original, as in the paper.
- **Different disease (hard rung, only if G0.7 says yes).** Test the aorta-trained model on the coarctation model. If the model cannot take it, the line reads "not assessed" with the reason.

Commit the split file, with run IDs, the seed and the data digests, before any training starts.

### G2. No tuning on the test runs

Use the paper's published settings as they are. No hyperparameter search. If any setting must change to make the code run, change it using a validation slice cut from the training runs only, and record it. The paper tuned on its test set; this package must not.

Do not use the trained models shipped in `gromdata` for any measured result. Their training runs are not named. They may be used once, as a smoke test that the code runs.

### G3. Contexts of use

- **Known patient:** estimate pressure and flow for a patient the model was trained on, under flow conditions inside the trained scaling range.
- **New patient:** the same estimate for a patient the model has never seen.

Each declares the decision, subject, environment, consequence and decision owner, like every uqais plan. Keep the consequence wording modest: this is a research model, not a clinical tool.

### G4. Run and report

Scripts live in `studies/bloodflow/`, same pattern as E3: fetch and digest, train, predict, write `predictions.jsonl`. Dry run on CPU with two patients and one epoch first.

Report three lines side by side, and keep them apart:

| Line | Status | Value |
|---|---|---|
| Developer claim, known patients | **claimed** | under 2% pressure, under 3% flow, with its source and domain |
| Our result, known patients | **measured against 3D simulation** | from this package |
| Our result, new patient | **measured against 3D simulation** | from this package. Note that the developers did not assess this |

Use the paper's own error definition so the claim and the measurement are comparable. Also report plain mean absolute error in physical units.

Other fixed lines:

- Numerical error: "not assessed: the source paper does not report mesh or time-step details, and no signed verification package exists".
- Repeat control: train with three seeds if G0.5 allows, and report the spread. If not, say one seed was used.
- If our known-patient error does not come close to the developer claim, report that as a finding. Do not tune to close the gap.

### G5. uqais side and demos

A second recorded-predictions family, `bloodflow-mgn@1`, with no new uqais code beyond the family entry and its pairing module. Same contamination check: no test run, and for the new-patient context no run of the held-out patient, appears in the training list.

Pins: the data files are pinned by digest. Say plainly in the report that they can be re-fetched only while the authors' folder stays up.

Demos:

- `examples/model-error/bloodflow-known-patient/`
- `examples/model-error/bloodflow-new-patient/`
- `examples/model-error/bloodflow-coarctation/` only if the hard rung ran

### G6. Spend

$0 until Vishnu sets a cap for G. The build session proposes one after G0.5. If a laptop CPU can do it, use that and spend nothing. Rough guess if a GPU is needed: under $30 on Vast.ai, same rules as E4.

### Kill rules for G

- **G0.1 unclear:** publish nothing from this data until the authors or the terms answer.
- **G0.6 fails:** stop. Without a held-out patient this package has no point.
- **Cap reached:** stop and report what exists.
- **Only one context finishes:** report it alone and say so.

### G is done when

- The split commit predates the first training log line.
- The demos verify from a clean install, and every earlier demo still verifies.
- The contamination test passes and fails loudly when a held-out patient's run is added to training on purpose.
- The report shows the claimed line and the measured lines apart, with the plain limit above.

## Order and effort

A, B and C have no dependency on each other and can run in parallel. D waits on C, so the reviewer installs from PyPI. Ideally it also waits on A, so they check the model-error demo. E waits on A3. F waits on E. G waits on E5.

| Package | Paired hours | Vishnu's own time |
|---|---|---|
| A0 to A1 | 1 | review the metric choice |
| A2 | 3 | |
| A3 | 4 | |
| A4 plus the release chain | 1.5 | push one physmap tag |
| B | 2 to draft | about 4 to check the five sources |
| C | 1.5 | about 20 minutes of manual steps |
| D | 1 | find one reviewer |
| E0 to E2 | 2 | approve the path and the spend cap |
| E3 scripts and dry run | 4 | |
| E4 GPU run | 1, plus about 31 hours unattended (about 25 of them training) | rent the instance, start the run, destroy it |
| E5 to E6 | 4 | |
| G | 8 to 10, a guess | answer the data-terms question, download the data if the session cannot, set the cap |
| F (stretch) | 6 to 8, a guess | accept the dataset terms, answer the licence question, set the cap, rent and destroy the instance |

## Out of scope

- The six-step milestones M1 to M3, the agent study, the M-SYNTH runner and the C³LLM runner.
- The other two models in the accepted NWC27 abstract (NeuralGCM, MACE-MP-0).
- DrivAerML volume fields, and any wind-tunnel comparison.
- Any change to the population bound or the existing demos.
- Claiming anything about a system other than the physmap GP surrogate on NACA TN-1451 Fig. 10 and, for E, the one DoMINO model on the named DrivAerML held-out cars.
- Writing the preprint itself.

## Open investigation items (summary)

| Item | What to confirm | Where to record it |
|---|---|---|
| A0 | NACA split rule and counts (expected 40 training rows with 5 distinct values, 45 entrance rows) | PR description for A |
| A1 | Area metric form, citation with page, and how measurement uncertainty enters | `docs/model-error-method.md` |
| C | `uqais` still free on PyPI | PR description for C |
| E0.1 to E0.6 | Split families, checkpoint held-out list, drag convention, surface-only support, repeatability, licences. Answered 2026-12-05 | PR description for E, and `studies/drivaerml/gate-report.md` |
| F0.1 to F0.6 | Non-commercial licence, gated access, size and ranges, force convention, split, reuse of E on the sample | PR description for F |
| G0.1 to G0.7 | Data terms, download, toolchain, data against the paper, training time, hold-out-a-patient support, coarctation as input | PR description for G |
