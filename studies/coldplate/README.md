# Cold plate POD-NN: the NAFEMS run

One command scores the University of Arkansas cold plate surrogate (POD-NN, CC0) on its
maker's 400 test runs, `sim_1601` to `sim_2000`, and writes one results file. It prints only
the overall R² and RMSE, never a per-run error, as `docs/shared-split-spec.md` requires. The
touch is already logged in `studies/splits/touched.jsonl` (commit `10f7151`), so nothing here
logs it again.

## The command

From the repo root on your Mac:

```bash
bash studies/coldplate/run_all.sh
```

That is all. It works in `~/coldplate-nafems/` and does five steps:

1. Checks Python is 3.10 to 3.13 and prints its architecture. On a Mac with an Apple chip, an Intel-build Python (an x86_64 conda base, for one) only gets TensorFlow 2.16, so the script switches to an Apple-chip Python: Homebrew's if there is one, otherwise it makes one with your conda in `~/coldplate-nafems/py-arm64`. To pick one yourself: `PYTHON=/path/to/python3.12 bash studies/coldplate/run_all.sh`.
2. Builds a throwaway virtual environment: scikit-learn 1.7.2 (the pickles' version), the newest TensorFlow pip offers for that Python, and the matching tf-keras. The model's three `.pkl` files run code when they load, so they only ever load in there. It is deleted at the end.
3. Downloads the data (1.38 GB). It tries the Dryad zip first and checks it against the SHA-256 that `studies/splits/coldplate.json` pins; a zip that does not match stops the run. If Dryad will not serve the zip (it may want a sign-in), it takes the same deposit from Hugging Face (`UARK-NED3/ColdPlate-CFD-2000sims`, no sign-in) and records the revision. A second run reuses the download.
4. Scores: overall RMSE, and R² two ways (all values pooled, and mean over nodes), because the card does not say which kind its 0.998 is. If Keras 3 cannot read the model's `.h5`, it falls back to the Keras 2 reader by itself.
5. Prints the lines for the tracker and the path of the results file.

**Time.** The software install is about 600 MB and the data 1.38 GB, about 2 GB in all: roughly 3 minutes at 100 Mbps, 25 minutes at 10 Mbps (estimates). Scoring takes under a minute.

**Already have the data?** `COLDPLATE_DATA=/path/to/folder bash studies/coldplate/run_all.sh` skips the download. The pinned checksum is then not checked, and the results file says so.

## What goes in tracker row D248

The last block of output, `For tracker row D248`, gives each line:

| Field | Where it comes from |
|---|---|
| RMSE and the gap to 1.94 K | `scores.rmse_K`, `scores.gap.rmse_K` |
| R², both kinds, against 0.998 | `scores.r2_all_values`, `scores.r2_mean_over_nodes` |
| Test runs outside the training-run box | `test_runs_outside.training_box` (count and per input) |
| Training split | Runs 1 to 100 trained the model; 1601 to 2000 are held-out solver data; 101 to 1600 unstated and excluded |
| Data source and checksum | `provenance` (Dryad with the pin matched, or Hugging Face revision) |
| Cases touched | All 400 test runs, aggregate only; already in the touch log |

Also keep the results file (`~/coldplate-nafems/coldplate-run-<date>.json`). It holds the input
ranges of all 2,000 runs and of training runs 1 to 100, the model files' SHA-256, and the library
versions. Every test run sits inside the 2,000-run box by construction, so the training-run box
is the check that matters.

## Training split (model card and dataset card)

- Runs 1 to 100 trained and validated the released model (80/20 inside them). The scalers and PCA were fit on them.
- Runs 1601 to 2000 are the maker's test set, not used in training.
- Runs 101 to 1600: the maker does not say. They likely fed the dataset-size sweep (script 09). `coldplate.json` already excludes them.

## If it stops

| Message | Do |
|---|---|
| `need Python 3.10 to 3.13` | `PYTHON=/path/to/python3.12 bash studies/coldplate/run_all.sh` |
| `going on with the Intel build`, then TensorFlow crashes | Get an Apple-chip Python: `CONDA_SUBDIR=osx-arm64 conda create -y -p ~/coldplate-nafems/py-arm64 python=3.12`, then run again |
| `Dryad zip SHA-256 is ...` | The zip is not the pinned deposit. Do not score it. Delete `~/coldplate-nafems/ned-009_AIEmulator.zip` and run again; if it repeats, use the CarBench fallback |
| `input ... matched [...]` | The setup file's nesting differs from the card. The message lists the keys; fix the match in `read_inputs` in `nafems_score.py` |
| `allow_pickle` error on an `.npz` | Stop. The script will not unpickle data files |
| Not running by the kill line | Swap to CarBench Transolver-Large (below) |

## Fallback: CarBench Transolver-Large

Weights `checkpoints/transolver_large.pth` on Hugging Face `DeCoDELab/CarBench`, code at
github.com/Mohamedelrefaie/CarBench, MIT. Scored on DrivAerNet++ (CC BY-NC 4.0, non-commercial),
1,154 test cars, published R² 0.9595 and relative L2 0.1457. The page gives neither the data size
nor where the split file lives.

## Files

| File | What |
|---|---|
| `run_all.sh` | The one command |
| `nafems_score.py` | The scoring step; `--ranges-only` stops before anything is unpickled |
| `requirements.txt` | scikit-learn pin and helpers; TensorFlow is chosen by `run_all.sh` |

## Tested

On Linux (Python 3.13.18, TensorFlow 2.22.0, Keras 3.16.0, tf-keras 2.22.0, scikit-learn 1.7.2,
NumPy 2.5.5): `run_all.sh` end to end against stand-in files built to the card's layout; the R²
and RMSE code matches `sklearn.metrics`; Keras 3 and tf-keras both read a Keras 2 `.h5` built with
the card's layers; with both hosts unreachable, the Dryad step falls through to Hugging Face and
the run stops cleanly. Not tested: the real files, which the test machine could not reach. macOS
arm64 wheels exist for TensorFlow 2.22.0 and scikit-learn 1.7.2 on Python 3.10 to 3.13. Intel Macs top out at TensorFlow 2.16.2. The Apple-chip switch and the Intel path were not run on a Mac.

Sources: model card huggingface.co/UARK-NED3/PODNN-ColdPlate, dataset card
huggingface.co/datasets/UARK-NED3/ColdPlate-CFD-2000sims, Dryad doi:10.5061/dryad.k0p2ngfp5
(file list with SHA-256), all read Dec 19 to 20, 2026.
