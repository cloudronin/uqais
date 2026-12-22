# DrivAerNet++ study

Whether the router saves CFD work is unknown until the registered validation and study gates pass. [Pre-registration](prereg.md) records the scale decision before any prediction.

This is a **reference, not a blind run**. The F_D study designs come from the official test population and are no longer untouched for a later CarBench test. Other car types' official test IDs remain reserved. The [geometry credit and CC BY-NC 4.0 terms](NOTICE.md) apply to the data.

## Reproduce the input checks

Use Python 3.12 with the repository installed, uofa 0.22.0, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0 and CPU PaddlePaddle 3.2.2. From this directory set `IN` to a private input directory and `OUT` to a fresh private run directory. The file names and hashes are pinned in [sources.json](sources.json). Put the model files under their recorded keys in IN, the three official splits under train.txt, val.txt and test.txt, and the two published CSVs under drag.csv and areas.csv. Put the ten [sample files](https://github.com/cloudronin/uqais/tree/957b71a83894105a2c3b91bf4c0330a3a253a4a6/studies/drivaernet/samples) in IN/samples. The 15 archive entries document origin only.

```sh
python prepare.py "$IN"
python -m unittest -v test_study
```

Run inference using the pre-registration commit SHA. A stage writes per-car checkpoints under OUT. Reuse the same directory after interruption. Completed stages refuse to rerun. The study command checks the validation record before loading the model.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python inference.py train "$IN" "$OUT" "$PREREG" &&
python inference.py validation "$IN" "$OUT" "$PREREG" &&
python inference.py study "$IN" "$OUT" "$PREREG" &&
python analysis.py "$IN" "$OUT"
```
