# DrivAerNet++ · RegDGCNN

**At 880 cases and 20 counts, fill-in kept cars on the surrogate in 277 of 500 cuts. The 95% table kept cars in 18.** Averaged across all cuts, fill-in sent **86.7%** of the 600 audit cars to CFD and the table sent **99.1%**. That is a **12.5% relative saving** using unrounded means.

Fill-in kept roughly a quarter of the audit cars or none. It kept 144 cars in 272 cuts, 153 cars in five cuts and none in 223 cuts. Compared with the standalone 95% table on the same cuts, fill-in referred fewer cars in 260, tied in 227 and referred more in 13.

**The registered measure is the gap between medians.** Fill-in sent 456 of 600 cars (76%) to CFD at the median and the table sent 600 (100%). This 24% relative gap clears the registered 10% criterion. Both medians were 100% at 220 and 440 cases.

At 880 cases and 30 counts the table’s median was lower (74.5% versus 76%). The table kept cars in 251 cuts, just over half. Fill-in kept cars in all 500. Across all cuts, fill-in sent 75.6% to CFD on average and the table sent 87.2%.

![Share of 500 cuts keeping at least one audit car, by tolerance](kept.png)

[All tolerances and both figures](results.md) · [Means and counts](results/referrals.json) · [Registered summary](results/results.json) · [1,480 predictions and targets](results/study.csv) · [Pre-registration](prereg.md) · [Case list and split](cases.csv)

## What car type adds

The training size box contained 144 of 150 detailed fastbacks and nine other audit designs. The median standalone bound for detailed fastbacks was 17.01 counts, compared with 54.73 to 74.41 for the other types. Fill-in could keep the detailed fastbacks on the surrogate when the pooled bound failed.

At 880 cases and 20 counts, CART with point coordinates and type sent fewer cars to CFD than fill-in in **372 of 500 cuts**, more in **8** and the same number in **120**. It kept cars in **377 cuts**. Type includes body, underbody and wheel.

CART bounds each leaf at 95% confidence. Fill-in splits the 5% miss chance equally between its table and its derived routes. It bounds the table at 97.5% and each derived piece at 1 − 0.025/k, where k counts pieces with bound cases. The observed levels ranged from 97.5% to 99.583%.

When we used each cut’s fill-in confidence for the same CART leaves, CART kept cars in **237 cuts**. Its mean CFD share rose from **81.15% to 88.15%**, above fill-in’s 86.69%. CART still referred fewer cars in 232 cuts, more in 59 and the same number in 209. The confidence change reversed the comparison of means. It did not give CART the table fallback or its guarantee. [Confidence levels and paired results](results.md#how-the-bounds-differ)

**Size check (exploratory, added after the results were read).** The point coordinates have no common landmark order. With length, width and height alone, CART kept cars in 205 cuts and sent 92.285% to CFD on average. Adding the type columns gave 377 cuts and 81.150% sent to CFD. Both used 95% confidence per leaf on the same cuts. This check and the confidence rerun are outside the verdict.

On this case, declaring car type is what makes routing pay. The choice of learner matters less. The study does not show a savings advantage for fill-in over CART given the same declaration. At matched confidence, the two perform about the same, and only fill-in carries the never-worse guarantee.

## Coverage and guarantee

Among the 277 cuts where fill-in kept audit cars at the primary setting, median coverage was 94.44%. Coverage fell below 90% in 31 of those cuts. It is the fraction of kept cars whose errors were at or below their assigned bounds.

Fill-in guarantees that it refers no more judged bound cases than its 97.5% table candidate. There were zero violations across all 7,500 combinations of size, tolerance and cut. This guarantee does not cover independent audit cars or the 95% table. CART has no such guarantee.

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
python -m unittest -v test_study test_recuts test_reporting
python verify_results.py
python verify_primary.py
python report.py
python wiring_figure.py
```

The checks above use saved outputs. The primary replay calls the stock v0.6 runner on all 500 primary partitions. The tables and both figures use the saved JSON and the paired ledgers. The supplementary results are in `results/referrals.json`. The registered summary stays in `results/results.json`. To reproduce inputs, the script retrieves 19 files (131 MB) from the pinned sources. Use a new directory outside the checkout. The [download ledger](sources.json) includes the original archive checksums for provenance. No ZIP download is needed.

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

## Reproduce the supplementary CART checks

With the verified input files, run the checks against the committed predictions and paired counts. The script replays fill-in and the original point-plus-type CART at 95% in each primary cut. It checks both referral counts before saving the two size variants and the rerun at that cut’s derived confidence. It writes only `results/cart-checks-880.csv`. The report reads this alongside the original ledgers.

```sh
python cart_checks.py "$IN"
python report.py
```
