# DrivAerNet++ · RegDGCNN

**Yes. At 880 method cars and 20 counts, fill-in sent 24% fewer audit cars to CFD than the 95% one-entry table.** The medians were 456 of 600 (76%) and 600 of 600 (100%). This clears the registered 10% relative savings criterion.

The saving depended on the cut. Fill-in sent fewer cars in 260 of 500 paired re-cuts, the same number in 227 and more in 13. At 220 and 440 method cars, both medians were 100%. At 880 cars and the looser 30-count tolerance the 95% table sent fewer cars, 447 versus 456 at the median.

| At 880 method cars and 0.020 Cd | Median audit referrals | Cuts accepting any audit cars | Median coverage on accepted cars |
|---|---:|---:|---:|
| Fill-in | 456 | 277/500 | 94.44% |
| One-entry box, 95% | 600 | 18/500 | 89.54% |
| One-entry box, 97.5% | 600 | 5/500 | 89.54% |
| One bound without a box, either confidence | 600 | 0/500 | Undefined |
| CART on the point coordinates | 600 | 0/500 | Undefined |
| CART with body, underbody and wheel added | 450 | 377/500 | 93.33% |

**What drove the result?** The box contained 144 of the 150 detailed fastbacks and only nine other audit designs. The median standalone bound for detailed fastbacks was 17.01 counts, compared with 54.73 to 74.41 for the other types. Fill-in could keep the detailed fastbacks on the surrogate when the pooled route failed. The CART comparison shows the value of type information. With those columns, CART referred six fewer cars than fill-in at the median. This study establishes savings against the registered table, without demonstrating that fill-in beats a tree given the same information.

Coverage is the fraction below or at the assigned bound, calculated separately in each cut with accepted audit cars. It fell below 90% in 31 of those 277 cuts for fill-in. The guarantee concerns cost on the judged bound cases against the **97.5%** table candidate. There were zero violations across the 7,500 size, tolerance and cut combinations. The independent 95% comparison is a separate question.

[Results, figure and all tolerances](results.md) · [Summary JSON](results/results.json) · [1,480 predictions and targets](results/study.csv) · [Pre-registration](prereg.md) · [Case list and split](cases.csv)

## Training choice and validation

The two scales were compared ahead of validation on the same 300 training fastbacks. The fixed-area option B had training SSE 0.022596 (8.68 counts RMSE) against 0.589444 (44.33 counts RMSE) for the published Cd in A. With Aref frozen at **2.149248499 m²**, the 150 separate validation cars gave **R² = 0.90909** and RMSE of **7.59 counts**, passing the 0.80 gate. See the [full validation results](validation.md).

All four types use published Cd × that car’s frontal area / Aref. This measures drag at a common reference area at the training flow condition. The area is fitted against the model and does not establish the original training convention. One count is 0.001 Cd. The primary tolerance stays at 0.020 Cd.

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
python verify_primary.py
python report.py
python wiring_figure.py
```

The checks above use saved outputs. The primary replay calls the stock v0.6 runner on all 500 primary partitions. The figure and tables read the saved JSON and the paired ledgers. To reproduce inputs, the script retrieves 19 files (131 MB) from the pinned sources. Use a new directory outside the checkout. The [download ledger](sources.json) includes the original archive checksums for provenance. No ZIP download is needed.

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
