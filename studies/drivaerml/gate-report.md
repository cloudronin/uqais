# Work package E, gate E0: DrivAerML and DoMINO

Checked 2026-12-05 (Pacific). Spend: $0. Nothing was rented. The gates used only small tables (about 300 KB) and file listings. The dry run the same day downloaded two cars (1.43 GB) to this laptop; see "Dry run" below.

**Update 2026-12-10: the full run is done.** All 500 epochs, labeled "complete". On the 48 in-range cars the mean drag error is 1.50%; on the 97 out-of-range cars it is 2.28% (measured). Work package E spent $131.23 in all, by Vast's charge list (measured). See "Full run: result" below and [`fullrun-results/results.md`](fullrun-results/results.md).

**Bottom line (2026-12-05).** NVIDIA's checkpoint cannot be tied to a named list of training cars, so path 1 is blocked and path 2 (train DoMINO ourselves) is the default. Path 2 is priced at about $80 to $86 for one clean run. A $100 cap covers one clean run and no rerun. The $0 dry run has now passed: every script ran end to end on CPU, and the integration control matched the dataset's drag to under 0.0001 counts. Recommendation: conditional go on path 2. Details below.

Labels, as everywhere in uqais:

- **measured**: a command was run and its output is in [`e0_checks.out.txt`](e0_checks.out.txt) (re-run with `python studies/drivaerml/e0_checks.py --sizes`), or a public number was read from a pinned file.
- **claimed**: read from code, documentation or a licence, but not run.
- **not assessed**: not looked at, with the reason.

## Gate summary

| Gate | Question | Verdict | Label |
|---|---|---|---|
| E0.1 | Does the `geometry` family have a training set, an in-range held-out set and an out-of-range held-out set? | **Pass**, with one catch: "out of range" means an isolated surface shape, not outside the geometry parameters | measured |
| E0.2 | Can NVIDIA's checkpoint be tied to a named list of held-out cars? | **Could not determine.** A matching named list exists, but nothing ties the weights to it. Gate not met, so path 2 | measured (the list) and claimed (what NVIDIA says) |
| E0.3 | How is drag computed, against which file, with which reference values? | **Pass.** Use `force_mom_constref` (A = 2.17 m², ρ = 1, U = 38.889 m/s). Integration gap, dry run: under 0.0001 counts on 2 cars | measured |
| E0.4 | Is surface-only training and inference supported, and how is it selected? | **Pass.** `model.model_type: surface`. Traps: the current Curator recipe reads the volume files, and the raw VTK reader is a stub. Our `prepare.py` route ran end to end | measured (dry run) |
| E0.5 | Can inference be seeded? Is it repeatable on the same GPU? | Seeding: **pass**. Inference repeatable: **yes** on CPU (dry run) and on the H200 (GPU pilot, one car twice, byte-identical). Training is **not** repeatable on 2 GPUs: two runs with the same seed differ after 3 epochs | claimed (seeding), measured (the rest) |
| E0.6 | Do the licences allow publishing per-car reference and predicted drag, and what notice is needed? | **Pass, with notices.** Not legal advice; three points flagged below | claimed |

## E0.1 Split families

**Verdict: pass. Label: measured.**

The dataset ships eight split families in `splits/manifest.json`, at dataset revision `5d448b209bf654503c64ce7261c34fa125f46392` (manifest SHA-256 `032a2e9f…a1edb`). The splits were added on 2026-08-17 by the dataset authors ([splits/README.md](https://huggingface.co/datasets/neashton/drivaerml/blob/5d448b209bf654503c64ce7261c34fa125f46392/splits/README.md)).

| Family | Train | Val | Test | How the test set is chosen |
|---|---:|---:|---:|---|
| `full` | 400 | 34 | 50 | seed-42 random |
| `medium`, `scarce`, `super_scarce` | 133, 67, 11 | 34 | 50 | nested subsets of `full_train` |
| `geometry` | 339 | 48 | 97 | top 20% by STL-surface isolation |
| `high_drag`, `low_drag` | 339 | 48 | 97 | top or bottom 20% by Cd |
| `rear_separation` | 339 | 48 | 97 | top 20% by an image-derived wake score |

No family overlaps itself, and the large families each cover all 484 public cars (measured).

So `geometry` gives what E2 needs: 339 training cars, 48 in-range held-out cars (validation, "sampled from the training-side population") and 97 out-of-range held-out cars (test).

**The catch.** The `geometry` test set is out of range in *surface shape*, not in the 16 geometry parameters. The score is the mean Chamfer distance from a car's sampled STL surface to its 10 nearest public cars ([chamfer_metrics.csv](https://huggingface.co/datasets/neashton/drivaerml/blob/5d448b209bf654503c64ce7261c34fa125f46392/splits/chamfer_metrics.csv)). Measured:

- Only **22 of the 97** test cars fall outside the min-to-max box of the training cars' 16 parameters, and none by more than 2 parameters. Four of the 48 validation cars do too.
- Isolation score: in range ≤ 0.008292, out of range ≥ 0.008298. Medians: train 0.007922, validation 0.007875, test 0.008505 (about 7% further). The most isolated test car scores 0.011422.

What this means: most "out-of-range" cars are a mild step beyond the training shapes, and a few are a large step. The spec said the envelope is stated in the geometry parameters. For this family it has to be stated as the isolation score, which a user can compute from a new car's STL before running the model. Fixed in the spec (E2).

**The known concern, settled.** The official `geometry` split is 339 / 48 / 97. NVIDIA's checkpoint used 436 / 48. If the checkpoint trained on NVIDIA's list, it saw **85 of the 97** `geometry` test cars, 82 of 97 `high_drag` test cars, 83 of 97 `low_drag` test cars, and 46 of 50 `full` test cars (measured, from NVIDIA's list below). So NVIDIA's checkpoint cannot be scored on any official family. Path 1 could only use NVIDIA's own 48.

## E0.2 Can the checkpoint be tied to a named held-out list?

**Verdict: could not determine. The gate is not met, so path 2 is the default.**

What exists:

1. **The model card** ([README.md at revision 35b1bf1](https://huggingface.co/nvidia/domino_drivaerml/blob/35b1bf1edafdaa2600d16182825890cd51c07427/README.md)) says: 436 training files; 48 test cars, about 20% of them drag extremes; "up to 500 epochs on a single NVIDIA GB200 node using the Muon optimizer". It lists no run IDs. It also calls the same 48 a "validation" split of "90% for training and 10% for validation". (claimed by NVIDIA)
2. **The checkpoint's own config** ([domino_drivaerml_surface_checkpoint/config.yaml](https://huggingface.co/nvidia/domino_drivaerml/blob/35b1bf1edafdaa2600d16182825890cd51c07427/domino_drivaerml_surface_checkpoint/config.yaml)) points training and validation at the same folder, `.../datasets/domino/train/`, on NVIDIA's cluster. It lists no run IDs. It says optimizer Adam and 1000 epochs, which does not match the card. The shipped weights are `DoMINO.0.501.mdlus` (SHA-256 `ad45e947…7b662b`), a periodic save, not the `best_model`. (measured: read the file)
3. **A named list in PhysicsNeMo-CFD.** [`workflows/benchmarking/drivaer_ml_files/`](https://github.com/NVIDIA/physicsnemo-cfd/tree/06846c9fbc08b8e82551841897b5294f7e5ef82d/workflows/benchmarking/drivaer_ml_files) holds `train.csv` (436 cars) and `validation.csv` (48 cars), described as a "proposed" 90/10 split: 10% of the validation cars from each end of the drag ranking, the rest random. Measured:
   - The counts match the card (436 / 48).
   - The 48 include 12 cars from the lowest 10% of Cd and 7 from the highest 10%.
   - The same 48 IDs were already in the repository's first public commit, [e52b660 on 2025-06-09](https://github.com/NVIDIA/physicsnemo-cfd/blob/e52b660d7d0bfb3fd9357d6204aefa2333e6e9d4/workflows/bench_example/drivaer_ml_files/validation.csv), ten months before the checkpoint (2026-04-29). The ID sets are identical.
   - The repository's benchmark loads exactly this checkpoint revision ([builtin_packages.py, lines 51 to 53](https://github.com/NVIDIA/physicsnemo-cfd/blob/06846c9fbc08b8e82551841897b5294f7e5ef82d/physicsnemo/cfd/evaluation/assets/builtin_packages.py#L51-L53)).

What is missing: no file, card or config says the checkpoint was trained on `train.csv`. The weights cannot show which cars they saw. A model-error gap between NVIDIA's training and validation cars would be a hint, not proof.

So, plainly: **we cannot show which cars the checkpoint trained on.** The list is strong circumstantial evidence and nothing more. Path 2 is priced below.

One way to unblock path 1 at $0: ask NVIDIA to confirm in writing (an issue on `NVIDIA/physicsnemo-cfd`) that the `domino_drivaerml` v1.0.0 checkpoint was trained only on `train.csv`. That is a public post in Vishnu's name, so it is his call. Even then, path 1's out-of-range set would be about 10 cars picked by drag, which selects on the answer.

## E0.3 How drag is computed, and against what

**Verdict: pass. Labels: the reference values are measured; the code path is claimed.**

**Reference values** (DrivAerML paper, arXiv 2408.11969, Table 3 and the CFD setup section): U∞ = 38.889 m/s and ρ = 1 kg/m³ for both force files. Pressure is kinematic (p/ρ, m²/s²). `force_mom_i.csv` uses each car's own frontal area and wheelbase (in `geo_ref_i.csv`; car 1 has A = 2.223 m²). `force_mom_constref_i.csv` uses the constant A = 2.17 m² and L = 2.78618 m. (claimed from the paper)

**Measured cross-check.** NVIDIA's `drag` column in `train.csv` and `validation.csv` equals Cd from `force_mom_constref` × 1640.914 N for all 484 cars, with a spread of 0.0025%. The paper's values give ½ · 1 · 38.889² · 2.17 = 1640.904 N. Against the per-car-area file, the same ratio spreads by 39%. So NVIDIA's drag numbers are constant-reference drag forces, and the paper's reference values are confirmed from the data.

**How the code computes drag** (claimed, from reading code):

- DoMINO `test.py` ([v2.3.0, around line 788](https://github.com/NVIDIA/physicsnemo/blob/84ffe103a9e228335ca59987ed3674c0c2715195/examples/cfd/external_aerodynamics/domino/src/test.py#L788)) sums pressure × normal × area plus shear × area over every boundary cell, for the prediction and for the CFD fields on the same mesh. It prints forces, not coefficients.
- PhysicsNeMo-CFD's drag metric ([forces.py, line 77](https://github.com/NVIDIA/physicsnemo-cfd/blob/06846c9fbc08b8e82551841897b5294f7e5ef82d/physicsnemo/cfd/evaluation/metrics/builtin/forces.py#L77); [aero_forces.py, lines 63 to 64](https://github.com/NVIDIA/physicsnemo-cfd/blob/06846c9fbc08b8e82551841897b5294f7e5ef82d/physicsnemo/cfd/postprocessing_tools/metrics/aero_forces.py#L63-L64)) does the same with a user-set `coeff` (default 1.0).
- **Neither one compares against `force_mom` or `force_mom_constref`.** Both compare predicted fields with CFD fields, integrated on the same mesh. That is why the spec's integration control matters: it measures how far the integrated CFD fields sit from the dataset's reported Cd.

**Choice for E:** compare against `force_mom_constref`. The decision is to rank shape variants by drag. With a constant area, Cd is proportional to the drag force, so the ranking means what it says. One drag count is 0.001 in Cd. `predict.py` integrates with ρ = 1, U = 38.889 m/s and A = 2.17 m².

**A trap to record.** The DoMINO config sets `inlet_velocity: 30` and `air_density: 1.205`. Those are scaling constants used in training, not DrivAerML's flow conditions. They cancel only if training and inference use the same values. The integration control and the first predictions will catch a mismatch.

**Integration gap, measured in the dry run:** on `run_18` and `run_415`, integrating the boundary file's `pMeanTrim` and `wallShearStressMeanTrim` gives the reported constant-area Cd to within 0.00002 counts (0.24383172 vs 0.24383170, and 0.22358739 vs 0.22358740). See "Dry run" below.

## E0.4 Surface-only support

**Verdict: pass. Label: measured in the dry run (this section was first written from code; corrected below).**

- The model: `model.model_type: surface` ([config.yaml line 103](https://github.com/NVIDIA/physicsnemo/blob/84ffe103a9e228335ca59987ed3674c0c2715195/examples/cfd/external_aerodynamics/domino/src/conf/config.yaml#L103); default `combined`). NVIDIA's own published checkpoint is a separate surface-only model (`model_type: surface`).
- The data pipeline in PhysicsNeMo v2.3.0 (released 2026-11-21) reads volume data only for `volume` or `combined` ([domino_datapipe.py line 781](https://github.com/NVIDIA/physicsnemo/blob/84ffe103a9e228335ca59987ed3674c0c2715195/physicsnemo/datapipes/cae/domino_datapipe.py#L781)). It can read the raw car folders directly (STL plus boundary VTP) through `VTKFileReader`, which refuses VTU files outright ([cae_dataset.py lines 475 to 548](https://github.com/NVIDIA/physicsnemo/blob/84ffe103a9e228335ca59987ed3674c0c2715195/physicsnemo/datapipes/cae/cae_dataset.py#L475-L548)).
- **The trap:** the DoMINO README sends you to PhysicsNeMo-Curator. Curator's current DrivAerML example builds a `DomainMesh` from the volume files ([main.py line 88, `mesh_type="multi"`](https://github.com/NVIDIA/physicsnemo-curator/blob/ee6aedaf1eecb932adeb8941ff5f23006b799bac/examples/cae/drivaerml/main.py#L88)). That would pull 49 GB per car. Two surface-only routes exist:
  1. Curator tag `PNM-25.11-Compatible`, `etl.common.model_type: surface`, writing Zarr ([config line 28](https://github.com/NVIDIA/physicsnemo-curator/blob/1cde7d8e494f3f2bbfee321182e5158633814fe5/examples/external_aerodynamics/config/external_aero_etl_drivaerml.yaml#L28)). Not checked against PhysicsNeMo v2.3.0.
  2. ~~DoMINO's raw VTK reader.~~ **Does not work in v2.3.0** (measured in the dry run): `VTKFileReader` is a stub with an unimplemented abstract method, and its read methods raise `NotImplementedError`.

  The dry run used neither. Our `prepare.py` writes one `.npz` per car with the same eight arrays and scaling as route 1's recipe, and DoMINO's datapipe reads it. Route 1 was not tried.
- Sizes (measured from file listings): all 484 cars, STL 68.9 GB plus boundary VTP 310.8 GB = **379.7 GB**. Volume would be 23.1 TB. Median per car is 772 MB. NVIDIA's 48 cars are 37.1 GB.

## E0.5 Seeding and repeatability

**Verdict: seeding passes (claimed). Inference repeats exactly on CPU and on the H200 (measured, one car). Training does not repeat exactly on 2 GPUs (measured).**

- DoMINO's `test.py` sets no seed. At inference it evaluates every boundary cell in batches (no random point sampling on the surface path) and finds neighbours by k-nearest search.
- PhysicsNeMo-CFD's benchmark seeds numpy, Python and torch (CUDA included) per car, from SHA-256 of `run.seed` and the car ID ([engine.py line 762](https://github.com/NVIDIA/physicsnemo-cfd/blob/06846c9fbc08b8e82551841897b5294f7e5ef82d/physicsnemo/cfd/evaluation/benchmarks/engine.py#L762)).
- Mixed precision (float16) and GPU atomics can still change the last bits between runs. Whether two runs on the same GPU match exactly was not run.
- **Dry run, measured:** on CPU, two runs of `predict.py` on `run_415` wrote byte-identical prediction files (SHA-256 `d106224b…376be5` both times). So `test.py` has no hidden random sampling at inference. This does not settle the GPU.
- **GPU cost pilot, measured (2026-12-06):** on the 2× H200 host, two `predict.py` runs on one pilot car wrote byte-identical files (SHA-256 `45e459e7…5e63219` both times). Two 3-epoch trainings with the same seed (`seeded.py`, 2 GPUs) did not match: 141 of 381 weight tensors identical, largest difference 8.4 × 10⁻⁵. Likely causes: the order the two GPUs sum gradients in, and GPU kernels without a fixed order (claimed, not isolated). On CPU the same two trainings were bit-identical. So a retrain gives a slightly different model; the checkpoint we score is the pin.

So predictions stay **occasion pins**, as the spec says, until the repeat control (three runs on five cars) shows identical output. The repeat control runs either way.

## E0.6 Licences

**Verdict: pass, with notices. Label: claimed (read the texts). This is not legal advice.**

**DrivAerML, CC BY-SA 4.0** ([LICENSE.txt](https://huggingface.co/datasets/neashton/drivaerml/blob/5d448b209bf654503c64ce7261c34fa125f46392/LICENSE.txt)). Section 2 allows sharing; Section 4 allows extracting and sharing database contents. Section 3(a) requires: credit to the creators, a link to the licence, a link to the material, and a note that we changed it. Section 3(b), ShareAlike, says that adapted material we share must carry CC BY-SA 4.0 or a compatible licence, with no added restrictions.

**NVIDIA Open Model Agreement** (v. March 9, 2026, [text](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-agreement/)). It says "NVIDIA does not claim ownership to any outputs generated using the Works". The redistribution conditions (a copy of the agreement, and the line "Licensed by NVIDIA Corporation under the NVIDIA Open Model Agreement.") apply when you distribute the model or derivative works, not outputs. It also has an export and sanctions clause and Delaware law.

What each demo folder needs:

- A `NOTICE.md` that credits Ashton et al. (arXiv 2408.11969), links the dataset at its pinned revision, says the per-car values were extracted and rounded by us, and states that the data files in the folder are CC BY-SA 4.0. The uqais code stays MIT.
- Path 1 only: a line saying the predictions were made with NVIDIA's DoMINO DrivAerML checkpoint (revision `35b1bf1`), licensed by NVIDIA Corporation under the NVIDIA Open Model Agreement. We never ship the weights, only their SHA-256.

Three things for Vishnu:

1. A CC BY-SA folder inside an MIT repository is common, but the folder must say clearly which licence covers which files.
2. In path 2, our predictions come from a model trained on CC BY-SA data. Whether they are "adapted material" is unsettled. Treating them as CC BY-SA is the safe default, and it costs nothing.
3. In path 2 we do not publish the trained weights, only their digest. That keeps the open question about weights and ShareAlike out of scope.

## Priced plan for the GPU run

Prices were read from Vast.ai's public offer list at 04:29 UTC on 2026-12-06 ([vast_offers.txt](vast_offers.txt)). They move by the hour, so read them again on the day.

**What the spec's offer filter finds.** The filter is: verified datacenter host, H100 SXM, reliability 99% or better, at least 1 TB disk, at least 1 Gbps, and 7 days or more. It matched **one host**, in Czechia. That host charges **$0.664 per GB per month for disk** and **$0.0378 per GB of download**. Vast bills disk for every hour the instance exists, paused or not, and the docs say paused disk can cost more. Those two charges were missing from the spec's estimate.

**Path 2 run, step by step** (wall hours on the instance; only the pilot is a measurement, the rest are planning estimates):

| Step | Hours | Basis |
|---|---:|---|
| Start, download 380 GB of surface files plus a container of about 20 GB | 1.0 | 380 GB at about 150 MB/s (claimed) |
| Surface-only preprocessing | 2.0 | DoMINO README: "a couple of hours" (claimed) |
| Paid pilot: time 20 epochs, project the training hours, stop if the projection breaks the cap | 1.0 | this is the measurement |
| Training, 2 GPUs | 25.0 | spec planning estimate (claimed; see the spec fix on 35 vs 50 GPU-hours) |
| Inference on 145 held-out cars, repeat control, integration control | 2.0 | claimed |
| Copy results off, destroy | 0.5 | |
| **Total** | **31.5** | |

**Option 1: the spec's host.** 2× H100 SXM, interruptible, Czechia, verified datacenter.

| Item | Rate | Cost |
|---|---|---:|
| GPUs (bid $1.50/h; the minimum bid was $1.333/h) | 31.5 h × $1.50 | $47.25 |
| Disk, 800 GB allocated | 31.5 h × $0.728/h | $22.93 |
| Download in, about 400 GB | × $0.0378/GB | $15.10 |
| Upload out (results plus checkpoint copies: about 50 saves at 113 MB each, measured size; about 6 GB) | | $0.23 |
| **One clean run** | | **$85.51** |
| At the minimum bid | | $80.25 |
| One training rerun | +25 h × $2.23 | +$55.70, total about $141 |
| Each 24 hours paused (disk only) | | +$17.50 |

**Option 2: the cheapest offer with more memory.** 2× H200 (141 GB each), interruptible, Canada. It is verified and shows 99.5% reliability, but it is not a datacenter-class host, so it fails the spec's filter. The bid is $2.90/h (minimum $2.632/h). Disk is 800 GB at $0.216/h. Download costs about $1. If the H200 is about 1.25× an H100 here (claimed, not measured), training takes about 20 hours and the run takes 26.5 hours: **about $84 for one clean run**, about $146 with one rerun, and $5.20 per day paused.

**Path 1, for reference**, if NVIDIA confirms its list: 1× H100 SXM on the spec's host, 3 hours, 150 GB disk, 57 GB download. **About $5.**

**If the interruptible instance is reclaimed.** Vast pauses an outbid interruptible instance. It does not delete it, and the disk keeps billing (Vast docs, "Instance Types & Pricing", claimed). The run is built for that:

1. `train.sh` saves a checkpoint about every 30 minutes and never less often: the epoch interval (`CHECKPOINT_INTERVAL`, DoMINO's default is 2) is set from the pilot's epoch time. On restart, DoMINO resumes from the latest checkpoint by itself (weights, optimizer, scheduler and scaler all reload, measured in the dry run) ([train.py line 661](https://github.com/NVIDIA/physicsnemo/blob/84ffe103a9e228335ca59987ed3674c0c2715195/examples/cfd/external_aerodynamics/domino/src/train.py#L661)).
2. Every minute, `train.sh` copies new saves (113 MB each: 40 MB weights plus 73 MB optimizer state, measured) and the scaling factors off the instance to storage Vishnu holds. A lost instance therefore costs under 30 minutes of training.
3. `budget_guard.py`, running on Vishnu's side with his key, checks every 5 minutes. It alerts on a pause. After 2 hours paused, Vishnu picks one: raise the bid within the cap, or destroy the instance and restart on another host from the copied checkpoint. A restart costs about 3 hours of setup (about $7 to $9, plus $15 of download on the spec's host).
4. At the cap, the guard destroys the instance. A second full training is never started inside the same cap.

## Dry run, 2026-12-05 ($0)

Every script ran end to end on this laptop's CPU (Apple silicon, 32 GB), with two cars and a one-epoch training. Nothing was rented. Downloads: 1.43 GB. Both cars (`run_18`, `run_415`) are `geometry` training cars, so no held-out car was touched before the split is frozen. PhysicsNeMo 2.3.0, torch 2.15.0, DoMINO source at the v2.3.0 tag.

| Step | Result | Label |
|---|---|---|
| `fetch.sh` | 12 files, 1.43 GB, 53 s. All 6 large files match Hugging Face's SHA-256 | measured, [`dryrun_fetch_manifest.tsv`](dryrun_fetch_manifest.tsv) |
| Integration control (`integrate.py`) | Integrating the dataset's own surface fields gives the reported constant-area Cd to within 0.00002 counts on both cars. Lift matches to 5 decimals. Our cell areas match the dataset's to 6 × 10⁻⁸ | measured, [`integration_control_dryrun.jsonl`](integration_control_dryrun.jsonl) |
| `prepare.py` | 9 s per car. One `.npz` of about 350 MB per car, no cells dropped | measured, [`dryrun_prepare_manifest.tsv`](dryrun_prepare_manifest.tsv) |
| `stats.py` | Scaling factors from the training car in 10 s | measured |
| `prepare.sh` (fetch, convert, stats in one command) | 41 s on the two cars. Its `.npz` and scaling factors are byte-identical to the step-by-step run | measured |
| `train.sh` | One epoch on one car: 10.5 s training, 8.4 s validation, 6.9 GB peak memory, 17.9 M parameters. The save was copied off. A second run reloaded weights, optimizer, scheduler and scaler. With empty data folders, train.py failed and `train.sh` still made its final copy and passed on the exit code | measured |
| `predict.py` | NVIDIA's `test.py`, unmodified, predicted all 7,367,342 surface cells of `run_415` in 988 s (12.2 GB peak). Integrating the predicted fields gave Cd 0.064 against 0.224: meaningless after one epoch on one car, and not a model result. Integrating the original fields from the same output file gives the reported Cd exactly, so `test.py` keeps the mesh and cell order intact. A second run wrote a byte-identical file | measured, [`predictions_dryrun.jsonl`](predictions_dryrun.jsonl) |
| `budget_guard.py` | On a made-up timeline it alerts on the pause, asks for Vishnu's call after 2 hours paused, and destroys at $99.60 + $0.45 margin under a $100 cap. Live mode not run: no key, no instance | measured (logic), claimed (Vast API names, from Vast's own CLI) |

**The integration control is the main result.** The reported Cd is exactly the integral of the published surface fields, with our sign conventions and areas. So in the final report, any gap between predicted and reported drag is model error, not bookkeeping. The spec's stop rule (median integration gap larger than model error) cannot trigger on these two cars.

**What the dry run changed.** Four things in this report and the spec were wrong or did not work as written:

1. PhysicsNeMo v2.3.0's raw VTK reader is a stub: `VTKFileReader` cannot be built, and its read methods raise `NotImplementedError`. Route 2 in E0.4 is gone. `prepare.py` writes the `.npz` files instead.
2. DoMINO's `compute_statistics.py` always asks for volume fields, so it fails on surface-only files. `stats.py` calls the same DoMINO function on the surface keys only.
3. DoMINO v2.3.0 does not save a `best_model`. It tracks the best validation loss, leaves the folder empty, and saves every `checkpoint_interval` epochs. Each save is 113 MB. The plan (fixed epochs, final checkpoint) already fits this.
4. DoMINO's requirements list leaves out `pandas` (imported by `test.py`), and `test.py` imports `cupy` without using it. The GPU image must have both. On a CPU the neighbour search needs `scipy`, or it falls back to a brute-force search that ran out of memory.

One quirk to know: a save made at epoch 0 resumes at epoch 0 again (train.py treats epoch 0 as "no checkpoint"). With saves every 2 or more epochs this never happens.

`cpu_shim.py` lets NVIDIA's unmodified scripts start without an NVIDIA GPU. It stands in for the GPU memory monitor, the profiler ranges and the unused `cupy` import. The GPU run does not use it.

## Go or no-go

**Path 1: no-go**, unless NVIDIA confirms its training list in writing.

**Path 2: conditional go.** I would go, on these conditions, in this order:

1. **The $0 dry run passes first** (spec E3). **Done 2026-12-05: passed** (see "Dry run" above). The integration control, the biggest technical risk, came back clean.
2. **Freeze the split** in a commit before renting. **Done 2026-12-05, commit `94bce32`:** [`split.json`](split.json), re-derived from pinned files by `python studies/drivaerml/freeze_split.py --check`. It holds the 339 / 48 / 97 IDs, the dataset revision, the 22-car subgroup, the 10 monitoring cars, the 20 pilot cars and the epoch-count rule.
3. **Vishnu sets the cap. Done 2026-12-05: $120 for E**, replacing the $100 proposal. E only; F and G stay at $0. **Host: option 2**, the 2× H200 host in Canada. Vishnu accepts that it is not a datacenter host, because the cheaper pause matters more to him. If it is not listed on the day, ask him; no fallback to the H100 host.
4. **A GPU cost pilot comes before the full download** (Vishnu's change, 2026-12-05). **Done 2026-12-06: every measurement taken, $1.37 spent** of the $10 limit (three attempts; the first two found bugs, fixed). Results below. The instance is destroyed and the charges have stopped.
5. **New price, then Vishnu's call.** The pilot-based price is below: about $92 for the full run at 500 epochs, about $94 for E with the pilot. **Approved by Vishnu on 2026-12-06**, under the $120 cap, stop line $108 counting the pilot's $1.37. Rules and preparation below ("Full run").

## Decision record, 2026-12-05

| Item | Decision |
|---|---|
| Cap | $120 total for E. Counts GPU, disk, download, upload and paused days |
| Host | 2× H200, Canada. Vast machine 156634, host 539016. Listed 2026-12-06 05:44 UTC: minimum bid $2.632/h, disk $0.197 per GB per month, download $0.0026 per GB, upload $0.0039 per GB, 1,665 GB free disk, maximum rental 32 days (measured, [`vast_offers.txt`](vast_offers.txt)) |
| Not listed on the day | Stop and ask Vishnu. No other host without his approval |
| Pilot | $10 at most, inside the $120. Cost and timing only. Stop at $10 even if a measurement is missing |
| Stop rules | Pilot: $10. Full run: stop if the projection passes $108 (90% of $120), and at $108 spent; no rerun without a new approval |
| Pauses | Tell Vishnu if paused more than a day |
| Reporting | Spend to date in every report |
| End | Destroy the instance once checkpoints are copied off, and confirm charges have stopped |

## Cost pilot, run 2026-12-06

**Every measurement was taken. Spend: $1.37 of the $10 limit**, from the Vast credit ($50.05 before, all three attempts). No accuracy number was printed, kept or looked at. Raw results: [`pilot_results_gpu.txt`](pilot_results_gpu.txt).

**Three attempts, two bugs found** (all on machine 156634, the approved host):

1. Vast stopped the interruptible instance about 2 minutes in (outbid). The restart then failed on the half-built environment. Fixed: the setup reuses it. The guard also missed the pause, because Vast reports it as intended "stopped"; fixed. And `vastai destroy` asks "are you sure?" and aborts with no answer, so the guard's emergency destroy would have failed. Fixed: it passes `-y` and checks the instance is gone.
2. Training exited 127: `train.sh` called `torchrun` by bare name, which is not on the path. My laptop rehearsal never ran the 2-GPU path, so it missed this. Fixed, plus `rsync` installed (checkpoint copies would have failed quietly) and a 1-GPU fallback.
3. Everything ran, in 608 s.

**Results (all measured, attempt 3, 2× H200):**

| Measurement | Result |
|---|---|
| Download speed | One stream: 763 MB in 12.2 s, 63 MB/s. Eight at a time: 15.93 GB in 39.1 s, **407 MB/s** (3.3 Gbit/s). Attempt 2 got the same to within 0.4 s |
| Prep time per car | 14.6 s alone (20.2 s on attempt 2). Eight at a time: 20 cars in 40.4 s, **2.0 s per car** of wall time. 413 MB of `.npz` per car |
| Scaling factors | 16.0 s for 20 cars |
| Seconds per training step | **1.027 s** (epochs 2 and 3 of both runs: 10.23 to 10.29 s for 10 steps per GPU). Epoch 1: 11.9 to 16.1 s |
| Steps per epoch at full scale | **170 per GPU** (339 cars over 2 GPUs at batch size 1; the pilot's 20 cars gave the expected 10). Validation: 5 steps on the 10 monitoring cars, 4.29 s |
| Peak GPU memory | **113.3 GB of 143.8 GB** per GPU (79%), at 256,000 surface points, batch size 1 |
| Same seed, same result? | Training: **no** (141 of 381 tensors identical after 3 epochs, largest difference 8.4 × 10⁻⁵). Inference: **yes** (one car twice, byte-identical) |
| Inference time | 75.8 s and 82.4 s for one car, model load included |
| Checkpoint size | 113 MB per save (40 MB weights, 73 MB optimizer state) |
| Environment | 77 s to build. cuml 26.10, cupy 14.2, torch 2.15.0 with CUDA 13.2 |

**Missing: nothing.**

### New price for the full run

From [`price_full_run.py`](price_full_run.py), `--pilot-spend 1.37`. Its output:

```
rate: $2.90/h bid + $0.216/h for 800 GB disk = $3.116/h
step 1.0267 s x 170 steps + validation 4.29 s = 178.8 s per epoch = $0.1548 per epoch
fixed hours:
   0.100 h  startup and environment (estimate)
   0.275 h  download 484 cars, 404 GB at 407 MB/s (measured speed)
   0.190 h  prep 339 training cars at 2.02 s each (measured)
   0.075 h  scaling factors, 271 s (scaled from 20 cars: estimate)
   0.001 h  first-epoch warm-up (measured)
   3.186 h  inference 145 cars at 79 s each, one GPU (measured per car)
   0.100 h  integration control (estimate)
   0.250 h  copy off and teardown (estimate)
   0.250 h  gaps between steps (estimate)
   4.428 h  total = $13.80, plus download $1.04
room for training under $108: $108 - $1.37 pilot - $13.80 fixed - $1.04 download = $91.79 -> 592 epochs fit; the rule caps at 500 -> 500 epochs
500 epochs = 24.84 h training. Full run: (24.84 + 4.43) h x $3.116 + $1.04 = $92.24
E total with the pilot: $93.61 of $120 (stop line $108; margin $14.39)
  if steps run 10% slower at full scale: $101.35
  if steps run 20% slower at full scale: $109.09
a training rerun would add about $77.40
checkpoint every 10 epochs (about 30 min); 50 saves x 113 MB = 5.7 GB
disk: 404 GB raw + 140 GB npz + checkpoints + predicted files (deleted after scoring) within 800 GB
```

**Which inputs are measured and which are not:**

- Measured in the pilot: seconds per step, validation time, download speed, bytes per car, prep time per car, inference time per car, checkpoint size, the hourly rate the guard read ($2.927/h with 100 GB of disk).
- Arithmetic: 484 cars to download, 339 to prep, 170 steps per GPU per epoch, 145 cars to score, disk at Vast's listed $0.197 per GB per month.
- Still estimates: that a step takes as long with 339 cars as with 20 (both fit in the host's 2 TB of memory); scaling factors scaled linearly from 20 cars; startup, controls, copying and gaps (about 0.7 h together); inference time per car on the other 144 cars (it varies with cell count); and the bid staying at $2.90.
- Not in the price: pauses. A pause bills disk only, $0.216/h. Each restart after one loses up to one checkpoint interval (about 30 minutes, about $1.55) plus setup. The pilot's first attempt was stopped after 2 minutes, so this will likely happen.

**What this means.** 500 epochs, the rule's maximum, fit under $108 with about $14 to spare. A step 10% slower at full scale still fits ($101); 20% slower would not ($109), and the first-hour re-check would stop it. A training rerun (about $77) does not fit in the $120.

**Before the full run:** done 2026-12-06, see "Full run" below.

### The plan, as written before the run

**What runs.** On the Canada host, with the 20 pilot cars from `split.json` (training cars only), at the planned settings: PhysicsNeMo v2.3.0 defaults plus NVIDIA's surface checkpoint's three differences (surface model, 256,000 surface points per step, SDF scale 0.04), batch size 1 per GPU, 2 GPUs. The 10 monitoring cars are the validation folder, as in the full run.

**What it measures**, each written to the gate report as measured:

| Measurement | How |
|---|---|
| Download speed | `fetch.sh` on the 20 cars (about 15 GB), one stream and 8 in parallel |
| Prep time per car | `prepare.py` per car, alone and 8 at a time |
| Seconds per training step | DoMINO's own epoch timer, epochs 2 and 3 of a 3-epoch run on 20 cars (10 steps per epoch on 2 GPUs) |
| Steps per epoch at full scale | 339 training cars over 2 GPUs at batch size 1 = 170 steps, plus 5 validation steps (arithmetic, then checked against the 20-car run's count) |
| Peak GPU memory | `nvidia-smi` sampled every half second during training |
| Same seed, same result? | Two 3-epoch runs with the same seed; compare the final weights |
| Inference time per car | `predict.py` on one pilot car, twice (also shows whether GPU inference repeats exactly) |

**What it never reports:** any accuracy number. The predicted drag from a 20-car, 3-epoch model is not looked at or written down.

**Estimated pilot cost (claimed, to be replaced by the real bill).** About 1 to 1.5 hours at a $2.90/h bid, 100 GB of disk ($0.03/h) and about 25 GB of downloads ($0.06): **about $3 to $5**. The $10 limit allows about 3.4 hours.

**How it runs.** Three scripts, so nobody types commands on the paid host:

- [`pilot_launch.sh`](pilot_launch.sh) runs on Vishnu's machine. It checks that machine 156634 is listed with 2 GPUs at a minimum bid of $2.90/h or less. If not, it rents nothing and stops. If yes, it rents it (interruptible, 100 GB disk) and starts the pilot.
- [`pilot.sh`](pilot.sh) runs on the host, unattended. It builds the environment ([`pilot_env.sh`](pilot_env.sh)), then runs every step in the table. A failed step is written down and the next one still runs. It prints only timings, sizes and memory, between `PILOT-RESULTS-BEGIN` and `PILOT-RESULTS-END`. Loss values stay on the host. Inference runs with `predict.py --no-score`, which writes no drag.
- [`budget_guard.py`](budget_guard.py) runs on Vishnu's machine with `--cap 10` for the pilot. It counts spend two ways (credit drop, and hourly rate × time) and takes the larger. It destroys the instance before the cap. `--confirm-stopped` then checks the instance is gone and the credit has stopped falling for 10 minutes.

**Tested at $0 before any rental** (measured unless marked):

| Check | Result |
|---|---|
| `pilot.sh` rehearsal on this laptop (2 dry-run cars, CPU, tiny settings) | Every step ran, 146 s. No loss line in its output |
| Same seed, same result, on CPU | Two seeded one-epoch trainings ([`seeded.py`](seeded.py)): all 381 of 381 weight tensors bit-identical. DoMINO's own `train.py` sets no seed (claimed, read from the code), so the wrapper seeds Python, NumPy and torch first |
| Parallel download and prep | `fetch.sh` with `JOBS=2` gave the same manifest. `prepare.py --jobs 2` gave byte-identical `.npz` files |
| `pilot_launch.sh` against a fake Vast CLI | No 2-GPU offer: rents nothing, exit 2. Price above $2.90: rents nothing, exit 3. Machine listing 1, 2 and 4 GPUs (as it does now): picks the 2-GPU offer and builds its rent command |
| `budget_guard.py`, credit that never updates | Rate × time alone destroys at $9.67 + $0.45 margin under a $10 cap, 3.6 hours in |
| `budget_guard.py`, 26 hours paused | Alerts at the pause, at 2 hours, and at 24 hours ("tell Vishnu, do not let it sit") |
| Live Vast calls | Run in the pilot, 2026-12-06 (measured). Two fixes came out of it: `destroy` needs `-y`, and an outbid instance reports intended "stopped" |

**Found while building it: the GPU host needs cuml** (claimed, read from PhysicsNeMo's code; the CPU half was measured in the dry run). DoMINO's neighbour search on a GPU uses NVIDIA's `cuml` library (version 26.2 or later, with `cupy` 13.6 or later). Without it, it falls back to a brute-force search that builds a table of every point against every query: for one car that is far more memory than any GPU has. DoMINO's requirements list does not include `cuml`. So `pilot_env.sh` installs it and stops before training if it is not usable. That failure would cost only the setup minutes, not a training run.

**Access.** The rental runs on Vishnu's Vast account. On 2026-12-06 Vishnu set the key in Vast's CLI himself, at its hidden prompt. The build session drove the CLI and never read the key.


**If it is no-go**, the spec's fallback applies: the talk uses the NACA result from work package A (one Gaussian process surrogate) plus the two-ends result from M1. The $0 laptop model on `geo_parameters_all.csv` and `force_mom_all.csv` happens only if Vishnu asks for it. It is our model, not NVIDIA's.

## Full run (approved 2026-12-06)

**Rules from Vishnu's approval:**

- Stop line $108 for all of E, counting the pilot's $1.37. The guard runs at **$106.63** and must be seen polling before training starts.
- The first hour of training on the 339 cars is the timing check. If it projects over $108: stop, destroy, report the numbers. Never cut epochs or raise the bid without Vishnu.
- Report every bump, with spend to date. If the minimum bid rises above $2.90, stop and ask. Report any pause over 2 hours.
- After the run: copy the checkpoints and results off, destroy the instance, run the 10-minute credit check, and report the final spend from Vast's charge list. No rerun without a new approval. F and G stay at $0.

**Frozen in `split.json` before renting, in one commit:** 500 epochs (592 fit under $108; the rule's cap of 500 applies), a save every 10 epochs (about 30 minutes), seed 42, the 5 repeat-control cars (held-out cars in the same SHA-256 order), and the **budget-stop rule**: if the budget stops the run before epoch 500, the last saved checkpoint is scored, the epoch reached is reported, and the result is labeled "stopped by budget". No other checkpoint is chosen. No accuracy number is looked at before the checkpoint is fixed: its name and SHA-256 are written to `checkpoint_fixed.txt` before any inference runs.

**How the run is built:**

- [`fullrun_launch.sh`](fullrun_launch.sh) rents machine 156634 only, 2 GPUs, at $2.90/h or less (else it rents nothing), with 800 GB of disk. It prints the budget arithmetic.
- [`fullrun.sh`](fullrun.sh) runs on the host and **resumes after a bump**. Each step writes a marker when done and is skipped next time. Downloads keep files that already match their SHA-256. Prep writes each `.npz` whole, then renames it, and keeps finished ones. Training resumes from DoMINO's last save; a save left broken by a bump is set aside first.
- **Budget stop on the host:** the host counts its own running time across restarts. Training stops at **29.95 hours** of running time = ($106.63 − $3.00 margin − $1.04 download) / $3.116/h − 2.98 h kept for inference on 2 GPUs, the repeat control, copy-off and safety. 500 epochs need about 24.8 h. The guard on Vishnu's machine stays the hard stop.
- Progress lines carry epoch times only. Training and inference logs stay on the host.
- **Copies off:** an SSH server on the host, with a key made for this run only (Vishnu's choice, 2026-12-06). Only its public half is on the host. [`fullrun_ssh.sh`](fullrun_ssh.sh) pulls the saves and results every 10 minutes. The key is deleted after the run.
- After the results are bundled, the host waits up to 3 hours to be collected, then stops itself if Vast's in-container key allows it (GPU billing ends; disk stays). Whether that works is logged at start.

**$0 rehearsals, measured** ([`fullrun_rehearsal.txt`](fullrun_rehearsal.txt); laptop CPU, 2 cars, tiny settings, inference stubbed):

| Test | Result |
|---|---|
| A bump: everything killed inside epoch index 4, 8 s after the save at index 3, then restarted | Download, prep and scaling skipped; "resuming after DoMINO.0.3.mdlus"; each epoch appears once in DoMINO's log, in order; 6 of 6 epochs, the last save fixed and labeled complete |
| Budget stop: training limit 120 s of running time, 6 epochs planned | Training stopped during epoch index 3, before its save; DoMINO.0.1 fixed, "2 of 6 epochs, stopped by budget"; inference and controls then ran; no training process left |
| A broken save (a truncated epoch-7 pair planted) | Set aside; resumed after DoMINO.0.5; 10 of 10 epochs |
| Loss lines in any progress log | None |

Not rehearsed at $0: the 2-GPU launch (the laptop cannot open the local sockets it needs; it ran on the H200 in the pilot), SSH and the copies (checked in the first minutes of the rental, before training), and the self-stop.

**Retrain-to-retrain variation: not assessed.** One training run cannot measure it, and the pilot showed training does not repeat exactly on the GPU (two runs with the same seed differed after 3 epochs).

## Full run: result (2026-12-10)

Everything below is from the copy of the run. Every copied file was checked by SHA-256 against the host before the instance was destroyed (846 + 160 files; see `~/uqais-e-fullrun/before_destroy.md` on Vishnu's machine). Full tables, figures and the per-car file: [`fullrun-results/`](fullrun-results/results.md).

**The scored checkpoint (measured):**
- `DoMINO.0.499.mdlus`, epoch 500 of 500, label **complete**.
- SHA-256 `fd47db7af6eea7ce54d62ac63fd2e2fd737e11b35b37cdc11d28f79f389466c4`.
- Fixed at 2026-12-10T10:21:24Z, before any held-out car was scored. All 145 prediction rows carry this hash.

**Drag error (measured).** The quantity is Cd at constant reference area against `force_mom_constref`. Mean and median are of absolute error; bias is the signed mean.

| Set | Cars | Mean | Median | Worst | Bias | Mean, counts |
|---|---|---|---|---|---|---|
| In range | 48 | 1.50% | 1.24% | run_423, −5.81% | −0.47% | 4.11 |
| Out of range | 97 | 2.28% | 1.79% | run_393, −11.37% | −1.28% | 6.78 |
| Outside the parameter box | 22 | 2.65% | 2.16% | run_393, −11.37% | −1.06% | 8.02 |

**Surface fields, 48 in-range cars (measured).** Relative L2 error, unweighted, mean over cars:
- surface pressure 0.0805;
- wall shear 0.1303.

Area-weighted: 0.0675 and 0.0947. The step ran after the run's bump at 16:38Z, once the host came back at 18:37Z. It read only the 5-car chunk folders, whose files are the ones the drag scores used.

**Controls (measured):**
- **Integration control, all 145 held-out cars:** our integration of the dataset's own fields gives the reported Cd to within 0.0001 counts.
- **Repeat control:** 3 runs on 5 held-out cars gave byte-identical files and Cd, and the same files as the scored run.

**Cost (measured, Vast's charge list):**
- Full run $129.86: GPU $105.44 (36.36 h), disk $23.32 (106.33 h), download $1.04, upload $0.07.
- Pilot $1.37.
- **E total: $131.23, under the $175 cap.**

The guard's own credit-based figure read higher ($141.80) and is not the spend of record.

**Time (measured):**
- 104.2 h from launch to scored.
- 37.4 h running, 69.1 h paused, in 99 pauses. The longest was 11.0 h.
- 132 finished epochs were run again after bumps.

**Changes made during the run.** Each was approved by Vishnu before it went live. The scoring rule never changed, and neither the money stop nor the time limit ever ended training.
1. 2026-12-06 10:11Z: guard fix. A paused instance is charged at its disk rate.
2. 2026-12-06 13:44Z: a save every 5 epochs instead of 10.
3. 2026-12-07 ~00:25Z: stop line $108 → $115.
4. 2026-12-07 ~12:20Z: $115 → $120, plus a money stop for training at guard spend $106.60.
5. 2026-12-08 ~20:25Z: hard cap $120 → $150.
6. 2026-12-08 ~20:35Z: train to all 500 epochs. Money stop moved to $136.60. Host time limit set to 36 h.
7. 2026-12-09 23:03Z: a save every epoch.
8. 2026-12-10 ~02:28Z: hard cap $150 → $175. Money stop off (it never fired). Time limit 40 h.
9. 2026-12-10 ~13:50Z: scoring in 5-car chunks instead of 12, after four 12-car tries were each bumped before
   any chunk finished. Commit 08e187b, with a $0 rehearsal (Test I).
10. 2026-12-10 ~17:50Z: after a bump during the surface step, wait up to 48 h. The host came back at 18:37Z.

Two operator-side issues, which did not touch the run:
- a 1.5 h gap in copies on Dec 7, fixed with an SSH keepalive;
- a corrected time-slack figure on Dec 7.

**Not assessed:**
- the dataset's own CFD mesh error;
- CFD against a wind tunnel, beyond the authors' baseline-car claim;
- **retrain-to-retrain variation**: one training run cannot measure it, and the pilot showed training does not repeat exactly on the GPU;
- other speeds and crosswind.

**Published numbers to compare with (claimed):**
- **Siemens, arXiv 2611.24843, Table 9: DoMINO 0.0164 (1.64%)** mean relative drag error. That is the "source error, ZS" column, read from the paper's PDF (claimed). **It is not on our 48 cars.**
  - **Their cars:** the paper scores NVIDIA's released DoMINO checkpoint (PhysicsNeMo-CFD 0.0.3a0) on "the 48 of the official validation split". It pairs them with "the 436 simulations of the official training split" (Appendix F). That 436 / 48 split is NVIDIA's list in PhysicsNeMo-CFD. Our in-range cars are the dataset authors' `geometry_val`, from a 339 / 48 / 97 split.
  - **Overlap (measured, [`siemens_overlap.out.txt`](siemens_overlap.out.txt)):** only **6 of the 48 cars are shared**. Of NVIDIA's 48, 30 are in our training set and 12 in our out-of-range set.
  - **Their checkpoint saw most of our in-range cars:** 42 of our 48 are in NVIDIA's 436 training cars.
  - **So 1.50% and 1.64% are not results on the same cars,** and must not be shown as if they were. They also differ in model (our training run vs NVIDIA's checkpoint) and possibly in metric. The paper says "mean relative drag error" without saying absolute or signed, or which reference drag.
  - **NVIDIA's 48 cars that our run held out:** 18. Our mean absolute error on them is 2.15% (measured). Do not set that beside 1.64% either: it is 18 cars, not 48, mostly out of range for our model.
- **OpenAI: 0.95%.** On which cars and by which metric could not be determined from what is published.

## What in the spec was wrong or underspecified

Each of these is fixed in `docs/preprint-readiness-spec.md` in the same PR.

1. **Sizes.** Surface data is 379.7 GB, not about 320 GB. Boundary files run about 640 MB, not 500 MB. Volume is 23.1 TB.
2. **NVIDIA's training time.** The README says "just over 4 hours, with eight H100 GPUs". It does not say 300 epochs or which model. The card says up to 500 epochs on one GB200 node with Muon. The shipped config says Adam and 1000 epochs.
3. **GPU hours did not add up.** E1 said about 35 GPU hours. E4 said about 25 hours on 2 GPUs, which is 50 GPU hours. Neither was measured. Now a paid pilot hour measures epoch time before training commits.
4. **The envelope.** For `geometry`, out of range is defined by STL isolation, not by the parameters (only 22 of 97 test cars leave the parameter box). The contexts now state the isolation-score threshold, and the 22-car subgroup is declared in advance.
5. **The validation set.** The dataset README allows validation for model selection, and DoMINO tracks the best validation loss. (This report first said DoMINO saves a `best_model`. The dry run showed v2.3.0 does not: the folder stays empty and only periodic saves are written. The fix below is unchanged.) But E uses `geometry_val` as the in-range test set. The fix: train a fixed number of epochs, use the final checkpoint, and point `input_dir_val` at 10 fixed training cars.
6. **Drag reference.** The spec asked which file. The answer is `force_mom_constref` with A = 2.17 m², ρ = 1 and U = 38.889 m/s. The code compares fields with fields, never with the file. DoMINO's 30 m/s and 1.205 kg/m³ are scaling constants.
7. **Preprocessing.** Curator's current DrivAerML recipe reads the volume files. The other route the spec named, PhysicsNeMo v2.3.0's raw VTK reader, is a stub (measured in the dry run), and DoMINO's `compute_statistics.py` needs volume fields. `prepare.sh` now converts each car to `.npz` with our `prepare.py` and computes the scaling factors with our `stats.py`, which calls DoMINO's own function.
8. **Cost.** The offer filter matched one host, whose disk and download charges were missing from the estimate. The estimate was $35 clean and $70 with one rerun. It is now about $80 to $86 clean and about $141 with one rerun. Disk is 800 GB, not 1 TB, because disk is billed per allocated GB.
9. **Path 1's held-out set.** Even with NVIDIA's confirmation, path 1 cannot use an official family (the checkpoint would have seen 85 of 97 `geometry` test cars). It would use NVIDIA's 48.

## Evidence files

- [`e0_checks.py`](e0_checks.py): re-runs every measured number in E0.1 to E0.3, plus the download size, from pinned public files. Standard library only, $0.
- [`e0_checks.out.txt`](e0_checks.out.txt): its output from this run.
- [`vast_offers.txt`](vast_offers.txt): the offers and rates the pricing used, with the query.
- Dry run scripts: [`fetch.sh`](fetch.sh), [`integrate.py`](integrate.py), [`prepare.py`](prepare.py), [`stats.py`](stats.py), [`prepare.sh`](prepare.sh), [`train.sh`](train.sh), [`predict.py`](predict.py), [`budget_guard.py`](budget_guard.py) (with [`guard_scenario.json`](guard_scenario.json)), [`cpu_shim.py`](cpu_shim.py). Car list: [`dryrun_ids.txt`](dryrun_ids.txt).
- Full run: [`fullrun_launch.sh`](fullrun_launch.sh), [`fullrun.sh`](fullrun.sh), [`fullrun_ssh.sh`](fullrun_ssh.sh); $0 rehearsals [`fullrun_rehearsal.txt`](fullrun_rehearsal.txt).
- Full-run results: [`fullrun-results/results.md`](fullrun-results/results.md), built by [`fullrun_results.py`](fullrun_results.py); per-car [`per_car.csv`](fullrun-results/per_car.csv); raw rows in [`fullrun-results/data/`](fullrun-results/data); surface error by [`surface_error.py`](surface_error.py).
- GPU cost pilot results: [`pilot_results_gpu.txt`](pilot_results_gpu.txt). New price: [`price_full_run.py`](price_full_run.py), output [`price_full_run.out.txt`](price_full_run.out.txt).
- Cost pilot scripts (run on the GPU 2026-12-06): [`pilot_launch.sh`](pilot_launch.sh), [`pilot.sh`](pilot.sh), [`pilot_env.sh`](pilot_env.sh), [`pilot_measure.py`](pilot_measure.py), [`seeded.py`](seeded.py). Split: [`freeze_split.py`](freeze_split.py), [`split.json`](split.json).
- Dry run outputs: [`dryrun_fetch_manifest.tsv`](dryrun_fetch_manifest.tsv), [`integration_control_dryrun.jsonl`](integration_control_dryrun.jsonl), [`dryrun_prepare_manifest.tsv`](dryrun_prepare_manifest.tsv), [`predictions_dryrun.jsonl`](predictions_dryrun.jsonl), [`budget_guard_dryrun.out.txt`](budget_guard_dryrun.out.txt).
