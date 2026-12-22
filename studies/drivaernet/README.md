# DrivAerNet++ · RegDGCNN

**The validation R² of 0.90909 passed the 0.80 gate.** The frozen rule can now be applied to the 1,480 study designs.

The 300 training cars selected one fixed frontal area (2.149248499 m²). This gave 8.68 counts RMSE against 44.33 for published Cd. With the scale frozen, RMSE on 150 separate validation cars was 7.59 counts. [Full scores and figure](validation.md) · [Pre-registration](prereg.md) · [Case list and split](cases.csv).

## What this check covers

We reconstructed point clouds from mesh vertices, disabled all augmentation, and used the published PaddleScience RegDGCNN weights without training. The 300 training F_D cars select the target convention and define the size box. The 150 validation F_D cars check the frozen choice once. These groups are separate from the 880 method and 600 audit cars. The reference declaration is [reference, not a blind run](reference.remit.json). UofA accepts the declaration and flags unknown CFD solver uncertainty.

The [input audit](input_checks.json) found all 114 missing frontal areas in F_S_WWS_WM. The previously selected cars all had areas, so zero replacements were needed. The official split files agree byte for byte between Hugging Face and upstream revision f473206. The model-specific files from data.tar remain unavailable. We assume the F_D subsets are the model's original cohorts. The F_D study designs were taken from the official test list and are no longer untouched for CarBench. All other official test designs remain excluded.

The [Harvard collection](https://dataverse.harvard.edu/dataverse/DrivAerNet) lists 86 ZIP files. Checking file names, the seven datasets' published version histories and the Harvard index did not locate `AeroCoefficients_DrivAerNet_FilteredCorrected.csv`. The full CFD archives were not searched internally. We cannot independently establish the training labels or exact original point-cloud construction.

## Reproduce

Use a full clone with the [executable registration](https://github.com/cloudronin/uqais/commit/851f9e4b2225090c3aedd153958bf6d0f9de3bed) in its history. Run from the repository root with Python 3.12 and curl. The [sample data](https://github.com/cloudronin/uqais/tree/957b71a83894105a2c3b91bf4c0330a3a253a4a6/studies/drivaernet/samples) are for noncommercial research and education under [CC BY-NC 4.0](NOTICE.md). No model weights or geometry files are added to this PR.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e . paddlepaddle==3.2.2 numpy==2.3.5 scipy==1.17.0 scikit-learn==1.8.0 matplotlib
cd studies/drivaernet
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v test_study test_recuts
python verify_results.py
python wiring_figure.py
```

The checks above use saved outputs. To reproduce inputs, the script retrieves 19 files (131 MB) from the pinned sources. Use a new directory outside the checkout. The [download ledger](sources.json) includes the original archive checksums for provenance. No ZIP download is needed.

```sh
IN="$HOME/uqais-drivaernet-input"
OUT="$HOME/uqais-drivaernet-output"
PREREG=851f9e4b2225090c3aedd153958bf6d0f9de3bed
python fetch_inputs.py "$IN"
python prepare.py "$IN"
```

To repeat the registered computation from scratch, use a fresh output directory. Pass the same directory after interruption. A completed stage refuses to repeat. The training stage writes its choice before the validation stage can start. The validation stage saves its results and exits with an error if the gate fails. No GPU or paid service is required.

```sh
python inference.py train "$IN" "$OUT" "$PREREG" &&
python verify_results.py "$OUT" --train-only &&
python inference.py validation "$IN" "$OUT" "$PREREG"
python verify_results.py "$OUT"
```

The [registration](prereg.md) records two CPU implementation amendments before the first car prediction. The checkpoint names each shared normalization tensor once. We verify the aliases and bind the original values. The CPU implementation fuses the affine edge map with neighbour pooling, which avoids materializing very large edge tensors. The published graph search, input points and weights are unchanged. Rounding can differ in float32. The synthetic full-network comparison in the registration checks only one input.

## Run steps 4 to 7 after a pass

The study command refuses a failed or mismatched validation record. The 1,480 study predictions use the same checkpoint, processing and frozen target. There is no study-car refit. Use the same private input and output paths as above.

```sh
python inference.py study "$IN" "$OUT" "$PREREG" &&
python recuts.py "$IN" "$OUT"
```

The original registered serial implementation remains in analysis.py. The optional four-process schedule in recuts.py calls the same tree builder, seven-method comparison and summary. It writes the same medians plus small per-cut referral ledgers and a separate check of the 97.5% table guarantee on judged cases. A synthetic comparison checks equality with the serial calls at all three sizes and five tolerances. The large per-cut JSON files stay in OUT.
