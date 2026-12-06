"""Run a trained DoMINO surface model on held-out cars and integrate drag from its predicted fields.

    python studies/drivaerml/predict.py --domino-src <src> --train-output <dir> --checkpoint <file.mdlus> \
        --data <fetch-dir> --ids <ids-file> --work <dir> [--out predictions.jsonl] [--seed N]

- <src>: PhysicsNeMo v2.3.0's examples/cfd/external_aerodynamics/domino/src.
- <train-output>: the training run's output folder. Its hydra/config.yaml is the exact config the
  model was trained with, so inference builds the same network.
- <file.mdlus>: the checkpoint to score. Picked by the frozen rule (the last epoch), never by the
  in-range cars.
- <fetch-dir>: the folder fetch.sh wrote (STL, boundary VTP and the reference coefficients).

Steps:
1. Hash the checkpoint, and copy its weights (model.pt inside the .mdlus zip) to <work>/models/,
   because NVIDIA's test.py loads a plain weights file.
2. Run NVIDIA's test.py, unmodified, on the held-out cars. It reads each STL and boundary VTP and
   writes the VTP back with pMeanTrimPred and wallShearStressMeanTrimPred on every cell, in the
   dataset's own units (kinematic pressure; it multiplies back by DoMINO's 1.205 and 30**2).
   Without an NVIDIA GPU it runs through cpu_shim.py.
3. Integrate drag and lift from the predicted fields with integrate.py's code, the same code the
   integration control checks against the dataset: rho = 1, U = 38.889 m/s, A = 2.17 m^2.
4. Compare with force_mom_constref and write one JSON line per car.
"""
import argparse
import csv
import hashlib
import json
import os
import pathlib
import platform
import subprocess
import sys
import time
import zipfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integrate  # noqa: E402

EVAL_WEIGHTS = "DoMINO.eval.pt"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def device_name():
    import torch
    if torch.cuda.is_available():
        return torch.cuda.get_device_name(0)
    return f"CPU ({platform.machine()}, {platform.platform()})"


def run_test_py(args, runs):
    models = args.work / "models"
    models.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.checkpoint) as z:
        (models / EVAL_WEIGHTS).write_bytes(z.read("model.pt"))
    inputs = args.work / "test_input"
    inputs.mkdir(parents=True, exist_ok=True)
    for run in runs:  # only the held-out cars, so test.py sees nothing else
        link = inputs / run
        if not link.exists():
            link.symlink_to((args.data / run).resolve(), target_is_directory=True)
    import torch
    cmd = [sys.executable]
    if not torch.cuda.is_available():
        cmd.append(str(HERE / "cpu_shim.py"))
    cmd += [str(args.domino_src / "test.py"),
            "--config-path", str((args.train_output / "hydra").resolve()), "--config-name", "config",
            f"hydra.run.dir={(args.work / 'hydra_test').resolve()}",
            f"resume_dir={models.resolve()}", f"eval.checkpoint_name={EVAL_WEIGHTS}",
            f"eval.test_path={inputs.resolve()}", f"eval.save_path={(args.work / 'predicted').resolve()}"]
    if args.scaling_factors:
        cmd.append(f"data.scaling_factors={args.scaling_factors.resolve()}")
    log = args.work / "test_py.log"
    with open(log, "w") as f:
        done = subprocess.run(cmd, cwd=args.domino_src, stdout=f, stderr=subprocess.STDOUT)
    if done.returncode != 0:
        sys.exit(f"test.py failed with exit code {done.returncode}; see {log}")


def score(args, run, meta):
    import pyvista as pv
    n = run.replace("run_", "")
    pred_path = args.work / "predicted" / f"boundary_{n}_predicted.vtp"
    mesh = pv.read(pred_path)
    original_cells = len(np.load(args.data / run / f"boundary_cell_area_{n}.npy", mmap_mode="r"))
    if mesh.n_cells != original_cells:
        raise ValueError(f"{run}: predicted file has {mesh.n_cells} cells, the dataset has {original_cells}")
    S = integrate.area_vectors(mesh)
    as_float = lambda name: np.asarray(mesh.cell_data[name], dtype=np.float64)
    pred = integrate.coefficients(S, as_float("pMeanTrimPred"), as_float("wallShearStressMeanTrimPred"),
                                  integrate.A_CONST)
    truth = integrate.coefficients(S, as_float("pMeanTrim"), as_float("wallShearStressMeanTrim"),
                                   integrate.A_CONST)
    ref = integrate.read_coeffs(args.data / run / f"force_mom_constref_{n}.csv")
    return {
        "run": run,
        "cd_predicted": pred["cd"], "cd_reference": ref["cd"],
        "error_counts": round(1000 * (pred["cd"] - ref["cd"]), 3),
        "error_pct": round(100 * (pred["cd"] - ref["cd"]) / ref["cd"], 4),
        "cd_pressure_predicted": pred["cd_pressure"], "cd_shear_predicted": pred["cd_shear"],
        "cl_predicted": pred["cl"], "cl_reference": ref["cl"],
        "cd_integrated_from_dataset_fields": truth["cd"],
        "integration_gap_counts": round(1000 * (truth["cd"] - ref["cd"]), 4),
        "reference": "force_mom_constref (A = 2.17 m^2, rho = 1, U = 38.889 m/s)",
        "predicted_vtp_sha256": sha256(pred_path),
        **meta,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domino-src", type=pathlib.Path, required=True)
    ap.add_argument("--train-output", type=pathlib.Path, required=True)
    ap.add_argument("--checkpoint", type=pathlib.Path, required=True)
    ap.add_argument("--data", type=pathlib.Path, required=True)
    ap.add_argument("--ids", type=pathlib.Path, required=True)
    ap.add_argument("--work", type=pathlib.Path, required=True)
    ap.add_argument("--scaling-factors", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--seed", type=int, help="the training seed, if one was set; recorded, not used")
    ap.add_argument("--skip-inference", action="store_true", help="score files test.py already wrote")
    ap.add_argument("--no-score", action="store_true",
                    help="timing only (cost pilot): run inference, report seconds and file SHA-256, compute no drag")
    args = ap.parse_args()

    runs = ["run_" + r.strip().replace("run_", "") for r in args.ids.read_text().split()]
    import physicsnemo
    import torch
    meta = {"checkpoint": args.checkpoint.name, "checkpoint_sha256": sha256(args.checkpoint),
            "physicsnemo_version": physicsnemo.__version__, "torch_version": torch.__version__,
            "device": device_name(), "seed": args.seed}
    if not args.skip_inference:
        t0 = time.perf_counter()
        run_test_py(args, runs)
        seconds = time.perf_counter() - t0
        print(f"inference on {len(runs)} car(s): {seconds:.1f} s, including model load")
    if args.no_score:
        for run in runs:
            n = run.replace("run_", "")
            path = args.work / "predicted" / f"boundary_{n}_predicted.vtp"
            print(f"{run}: predicted file SHA-256 {sha256(path)} (no drag computed)")
        return 0
    rows = [score(args, run, meta) for run in runs]
    for r in rows:
        print(f"{r['run']}: predicted Cd {r['cd_predicted']:.5f} vs reference {r['cd_reference']:.5f}:"
              f" error {r['error_counts']:+.1f} counts ({r['error_pct']:+.2f}%);"
              f" integration gap {r['integration_gap_counts']:+.4f} counts")
    out = args.out or args.work / "predictions.jsonl"
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
