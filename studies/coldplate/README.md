# Cold plate POD-NN: the NAFEMS run

Scores the University of Arkansas cold plate surrogate (POD-NN, CC0) on its maker's 400 test
runs, `sim_1601` to `sim_2000`, for the NAFEMS extended abstract. Prints only aggregate R² and
RMSE, never a per-run error, as `docs/shared-split-spec.md` requires. The touch is already
logged in `studies/splits/touched.jsonl` (commit `10f7151`), so do not log it again.

## What it checks

| Check | Source of the number |
|---|---|
| RMSE against the published 1.94 K | 400 runs × 11,110 nodes, pooled |
| R² against the published 0.998 | Printed two ways, pooled over all values and mean over nodes, because the card does not say which it reports |
| Input ranges | `doe_configuration` in `model_setup.json`: the 2,000-run box and the training-run box (runs 1 to 100) |
| Test runs outside a range | Counts only, overall and per input |
| Model file hashes and library versions | Saved in the run record |

## Training split (from the model card and the dataset card)

- Runs 1 to 100 trained and validated the released model (80/20 inside them). The scalers and PCA were fit on them.
- Runs 1601 to 2000 are the maker's test set, not used in training.
- Runs 101 to 1600: the README does not say. They likely fed the dataset-size sweep (script 09). `coldplate.json` already excludes them.

The input box that matters for "inside the sampled envelope" is the training-run box. Every
test run sits inside the 2,000-run box by construction, so that check will print 0.

## Before the session: download (1.38 GB)

Pick one. The split file pins the Dryad zip by SHA-256, so the Dryad route is the one that
closes that check.

**Dryad (matches the pin).** Download `ned-009_AIEmulator.zip` from
https://datadryad.org/dataset/doi:10.5061/dryad.k0p2ngfp5 , then:

```bash
shasum -a 256 ~/Downloads/ned-009_AIEmulator.zip
# must print be895711f7c9f02ea1aa7e89b7618d1a3aa8624823375d321ca38020ec24d248
mkdir -p ~/coldplate-data && unzip -q ~/Downloads/ned-009_AIEmulator.zip -d ~/coldplate-data
```

**Hugging Face (no sign-in).** Same maker, same files per the dataset card, but not pinned:

```bash
python3 -m venv ~/cp-venv && ~/cp-venv/bin/pip install -q huggingface_hub
~/cp-venv/bin/python -c "from huggingface_hub import snapshot_download as s; print(s('UARK-NED3/ColdPlate-CFD-2000sims', repo_type='dataset', local_dir='$HOME/coldplate-data'))"
```

Unzipping can nest one extra folder. `--data` must point at the folder that holds `1_Dataset/`.

## The run (about 15 minutes once the data is down)

The three `.pkl` files run code when they load, so use a fresh venv you delete afterwards.

```bash
python3 -m venv ~/cp-venv
~/cp-venv/bin/pip install -q -r ~/path/to/uqais/studies/coldplate/requirements.txt
cd ~                      # not inside the data folder
~/cp-venv/bin/python -I ~/path/to/uqais/studies/coldplate/nafems_score.py \
    --data ~/coldplate-data --out ~/coldplate-run.json
rm -rf ~/cp-venv          # when done
```

`--ranges-only` stops before anything is unpickled: file check, ranges, out-of-range counts,
model hashes. Use it first if you want the input ranges without loading the model.

## If it breaks

| Symptom | Do |
|---|---|
| `STOP: input ... matched [...]` | The JSON nesting differs from the card. The message lists the keys found; fix the match in `read_inputs` |
| Keras fails to read `pod_nn.h5` | `pip install tf-keras` and run with `TF_USE_LEGACY_KERAS=1` in front |
| `InconsistentVersionWarning` from scikit-learn | Check `pip show scikit-learn` says 1.7.2 |
| `allow_pickle` error on an `.npz` | Stop. The script will not unpickle data files |
| Still not running by the kill line | Swap to CarBench Transolver-Large, per the calendar entry |

## Tested

Run end to end on Linux (Python 3.13.18, TensorFlow 2.22.0, Keras 3.16.0, scikit-learn 1.7.2,
NumPy 2.5.5) against stand-in files built to the card's layout: nested `doe_configuration`,
`sim_NNNN.npz` with `yz-mid|temperature`, a Keras `.h5` and three pickles. The R² and RMSE
code matches `sklearn.metrics` on the same arrays. The real files were not reachable from the
test machine, so the real `pod_nn.h5` loading under Keras 3 and the real JSON nesting are not
tested. macOS arm64 wheels exist for both pinned versions (Python 3.10 to 3.13).

Sources: model card https://huggingface.co/UARK-NED3/PODNN-ColdPlate , dataset card
https://huggingface.co/datasets/UARK-NED3/ColdPlate-CFD-2000sims , Dryad
doi:10.5061/dryad.k0p2ngfp5 (file list with SHA-256), all read Dec 19 to 20, 2026.
