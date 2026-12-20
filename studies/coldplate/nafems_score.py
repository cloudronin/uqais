"""NAFEMS cold plate run: score the maker's POD-NN on its 400 test runs.

Prints only aggregate numbers (R2, RMSE) over runs sim_1601..sim_2000, never a per-run
error, as docs/shared-split-spec.md requires for this session. Also records the input
ranges and how many test runs fall outside them (counts only).

The three .pkl files run code when they load. Run this only in a throwaway virtual
environment, on files from the Hugging Face repos or the Dryad deposit named in README.md.

Usage (from anywhere, data outside the repo):
    python -I studies/coldplate/nafems_score.py --data ~/coldplate-data --out ~/coldplate-run.json

--data is the folder that holds 1_Dataset/ (sim_NNNN.npz and model_setup.json).
--model is the folder that holds pod_nn.h5, pca.pkl, param_scaler.pkl, mode_scaler.pkl;
by default the script looks in <data>/2_AnalyzedData/trained_model/.
"""
import argparse
import datetime as dt
import hashlib
import json
import pickle
import platform
import sys
from pathlib import Path

import numpy as np

INPUTS = [  # order fixed by the model card; it matches the scaler fit
    "chip1.thermal.heat_flux",
    "chip2.thermal.heat_flux",
    "inlet1.momentum.mass_flow_rate",
    "inlet1.thermal.total_temperature",
    "inlet2.momentum.mass_flow_rate",
    "inlet2.thermal.total_temperature",
]
FIELD = "yz-mid|temperature"
N_RUNS = 2000
TRAIN = range(1, 101)        # sim_0001..sim_0100: the released model's training and validation runs
TEST = range(1601, 2001)     # sim_1601..sim_2000: the maker's test runs
PUBLISHED = {"r2": 0.998, "rmse_K": 1.94}
MODEL_FILES = ["pod_nn.h5", "pca.pkl", "param_scaler.pkl", "mode_scaler.pkl"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sim_path(dataset, i):
    return dataset / f"sim_{i:04d}.npz"


def flatten(node, prefix=""):
    """Nested dict -> {dotted.name: value} for leaves that are lists."""
    out = {}
    if isinstance(node, dict):
        for k, v in node.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(node, list):
        out[prefix] = node
    return out


def read_inputs(setup_path):
    setup = json.loads(Path(setup_path).read_text())
    doe = setup.get("doe_configuration")
    if doe is None:
        sys.exit(f"STOP: no doe_configuration in {setup_path}. Top-level keys: {sorted(setup)}")
    flat = flatten(doe)
    cols = []
    for name in INPUTS:
        hits = [k for k in flat if k == name or k.endswith("." + name) or k.replace("/", ".").endswith(name)]
        if len(hits) != 1:
            sys.exit(f"STOP: input {name!r} matched {hits} in doe_configuration. Keys found: {sorted(flat)}")
        col = np.asarray(flat[hits[0]], dtype=float)
        if col.shape != (N_RUNS,):
            sys.exit(f"STOP: input {name!r} has shape {col.shape}, expected ({N_RUNS},)")
        cols.append(col)
    return np.stack(cols, axis=1)  # row i-1 is sim_i


def box(x):
    return {n: [float(lo), float(hi)] for n, lo, hi in zip(INPUTS, x.min(0), x.max(0))}


def outside(x, ref):
    lo, hi = ref.min(0), ref.max(0)
    per = ((x < lo) | (x > hi))
    return int(per.any(1).sum()), {n: int(c) for n, c in zip(INPUTS, per.sum(0))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--model", type=Path)
    ap.add_argument("--out", type=Path, default=Path("coldplate-run.json"))
    ap.add_argument("--ranges-only", action="store_true", help="skip loading the model; files and ranges only")
    ap.add_argument("--provenance", type=Path, help="JSON file from run_all.sh: where the data came from and its checksum")
    a = ap.parse_args()

    data = a.data.expanduser().resolve()
    dataset = data / "1_Dataset" if (data / "1_Dataset").is_dir() else data
    model_dir = (a.model or data / "2_AnalyzedData" / "trained_model").expanduser().resolve()
    rec = {"when": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "what": "NAFEMS cold plate: aggregate R2 and RMSE over the maker's 400 test runs",
           "data": str(dataset), "model": str(model_dir),
           "training_split": {
               "trained": "sim_0001..sim_0100 (80/20 train and validation inside them; scalers and PCA fit on them)",
               "tested": "sim_1601..sim_2000, the maker's test set, not used in training",
               "unstated": "sim_0101..sim_1600: the maker does not say what they were for; excluded in studies/splits/coldplate.json",
               "source": "model card and dataset card, UARK-NED3 on Hugging Face, read 2026-12-20"}}
    if a.provenance:
        rec["provenance"] = json.loads(a.provenance.read_text())

    # 1. Files present (names only, no values)
    missing = [i for i in TEST if not sim_path(dataset, i).is_file()]
    missing_train = [i for i in TRAIN if not sim_path(dataset, i).is_file()]
    print(f"test files present: {400 - len(missing)} of 400; training files present: {100 - len(missing_train)} of 100")
    if missing:
        sys.exit(f"STOP: missing test files, first few: {[f'sim_{i:04d}' for i in missing[:5]]}")

    # 2. Input ranges and the out-of-range counts (inputs only, no answers)
    x = read_inputs(dataset / "model_setup.json")
    x_train, x_test = x[[i - 1 for i in TRAIN]], x[[i - 1 for i in TEST]]
    n_all, per_all = outside(x_test, x)
    n_tr, per_tr = outside(x_test, x_train)
    rec["ranges"] = {"all_2000_runs": box(x), "training_runs_1_100": box(x_train)}
    rec["test_runs_outside"] = {"all_2000_box": {"runs": n_all, "per_input": per_all},
                                "training_box": {"runs": n_tr, "per_input": per_tr}}
    print(f"test runs outside the 2,000-run box: {n_all} of 400")
    print(f"test runs outside the training-run box (runs 1-100): {n_tr} of 400; per input: {per_tr}")

    # 3. Model files: hashes before anything is unpickled
    for f in MODEL_FILES:
        if not (model_dir / f).is_file():
            sys.exit(f"STOP: {model_dir / f} not found")
    rec["model_sha256"] = {f: sha256(model_dir / f) for f in MODEL_FILES}
    for f, h in rec["model_sha256"].items():
        print(f"sha256 {f}: {h}")

    if a.ranges_only:
        a.out.write_text(json.dumps(rec, indent=1) + "\n")
        print(f"wrote {a.out} (ranges only)")
        return

    # 4. Load (pickles run code here: throwaway environment only)
    import sklearn
    import tensorflow as tf
    import warnings
    try:
        net = tf.keras.models.load_model(str(model_dir / "pod_nn.h5"), compile=False)
        keras_used = "tf.keras " + getattr(tf.keras, "__version__", "?")
    except Exception as e:  # Keras 3 could not read the legacy file: use the Keras 2 package
        print(f"Keras 3 could not read pod_nn.h5 ({type(e).__name__}); trying tf_keras")
        import tf_keras
        net = tf_keras.models.load_model(str(model_dir / "pod_nn.h5"), compile=False)
        keras_used = "tf_keras " + tf_keras.__version__
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with open(model_dir / "pca.pkl", "rb") as f:
            pca = pickle.load(f)
        with open(model_dir / "param_scaler.pkl", "rb") as f:
            p_scal = pickle.load(f)
        with open(model_dir / "mode_scaler.pkl", "rb") as f:
            m_scal = pickle.load(f)
    load_warnings = sorted({str(w.message).splitlines()[0][:200] for w in caught})
    for w in load_warnings:
        print("pickle warning:", w)
    rec["versions"] = {"python": platform.python_version(), "tensorflow": tf.__version__,
                       "keras_used": keras_used, "sklearn": sklearn.__version__,
                       "numpy": np.__version__, "pickle_load_warnings": load_warnings}
    print("versions:", rec["versions"])

    # 5. Predict and score, aggregates only
    coeffs = m_scal.inverse_transform(net.predict(p_scal.transform(x_test), verbose=0))
    pred = pca.inverse_transform(coeffs)
    sse = 0.0
    n = 0
    s1 = 0.0
    s2 = 0.0
    node_sum = node_sq = node_sse = None
    for k, i in enumerate(TEST):
        with np.load(sim_path(dataset, i), allow_pickle=False) as z:
            if FIELD not in z.files:
                sys.exit(f"STOP: {FIELD!r} not in sim_{i:04d}.npz; keys: {z.files}")
            y = np.asarray(z[FIELD], dtype=float).ravel()
        p = pred[k]
        if y.shape != p.shape:
            sys.exit(f"STOP: field size {y.shape} does not match the model output {p.shape}")
        e = y - p
        sse += float(e @ e)
        n += y.size
        s1 += float(y.sum())
        s2 += float(y @ y)
        if node_sum is None:
            node_sum, node_sq, node_sse = np.zeros_like(y), np.zeros_like(y), np.zeros_like(y)
        node_sum += y
        node_sq += y * y
        node_sse += e * e
    rmse = (sse / n) ** 0.5
    r2_flat = 1.0 - sse / (s2 - s1 * s1 / n)
    node_sst = node_sq - node_sum ** 2 / len(TEST)
    ok = node_sst > 0
    r2_nodes = float(np.mean(1.0 - node_sse[ok] / node_sst[ok]))
    rec["scores"] = {"runs": len(TEST), "nodes_per_run": int(pred.shape[1]),
                     "rmse_K": rmse, "r2_all_values": r2_flat, "r2_mean_over_nodes": r2_nodes,
                     "published": PUBLISHED,
                     "gap": {"rmse_K": rmse - PUBLISHED["rmse_K"], "r2_all_values": r2_flat - PUBLISHED["r2"]}}
    rec["touched"] = {"source": "coldplate", "parts": ["build", "bound", "kept_back"], "count": 400,
                      "how": "aggregate R2 and RMSE only; no per-run value printed or saved",
                      "touch_log": "already logged in studies/splits/touched.jsonl (commit 10f7151)"}
    print(f"RMSE over 400 runs x {pred.shape[1]} nodes: {rmse:.3f} K   (published 1.94 K)")
    print(f"R2, all values pooled: {r2_flat:.4f}   (published 0.998)")
    print(f"R2, mean over nodes:   {r2_nodes:.4f}   (the card does not say which R2 it reports)")
    a.out.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
