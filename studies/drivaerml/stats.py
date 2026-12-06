"""Compute DoMINO's scaling factors for a surface-only model, from the training cars only.

    python studies/drivaerml/stats.py <domino-src> <train-npz-dir> <out.pkl>

<domino-src> is PhysicsNeMo v2.3.0's examples/cfd/external_aerodynamics/domino/src.

Why not DoMINO's own compute_statistics.py: in v2.3.0 it always asks for volume_fields and
volume_mesh_centers, so it fails on surface-only files (measured in the dry run). This calls the
same DoMINO function (compute_scaling_factors) on the surface keys only, and saves the same
ScalingFactors object DoMINO's train.py loads.

DoMINO's loader also reads volume_fields statistics, even for a surface model. A surface model never
uses them, so they are filled with a neutral placeholder: mean 0, std 1, min 0, max 1, one entry per
volume channel in DoMINO's config. The placeholder is written into the pickle's field_keys note.
"""
import argparse
import pathlib
import sys

import numpy as np

SURFACE_KEYS = ["surface_fields", "stl_centers", "surface_mesh_centers"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domino_src", type=pathlib.Path)
    ap.add_argument("train_dir", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--max-samples", type=int, default=200)
    args = ap.parse_args()

    sys.path.insert(0, str(args.domino_src.resolve()))
    from omegaconf import OmegaConf
    from physicsnemo.datapipes.cae.domino_datapipe import compute_scaling_factors
    from utils import ScalingFactors  # DoMINO's own class, so train.py can unpickle it

    cfg = OmegaConf.load(args.domino_src / "conf" / "config.yaml")
    n_vol = sum(3 if kind == "vector" else 1 for kind in cfg.variables.volume.solution.values())

    mean, std, lo, hi = compute_scaling_factors(cfg=cfg, input_path=str(args.train_dir),
                                                target_keys=SURFACE_KEYS, max_samples=args.max_samples)
    mean = {k: v.cpu().numpy() for k, v in mean.items()}
    std = {k: v.cpu().numpy() for k, v in std.items()}
    lo = {k: v.cpu().numpy() for k, v in lo.items()}
    hi = {k: v.cpu().numpy() for k, v in hi.items()}
    mean["volume_fields"] = np.zeros(n_vol, dtype=np.float32)
    std["volume_fields"] = np.ones(n_vol, dtype=np.float32)
    lo["volume_fields"] = np.zeros(n_vol, dtype=np.float32)
    hi["volume_fields"] = np.ones(n_vol, dtype=np.float32)

    factors = ScalingFactors(mean=mean, std=std, min_val=lo, max_val=hi,
                             field_keys=SURFACE_KEYS + ["volume_fields"])
    factors.save(args.out)
    print(factors.summary())
    print(f"volume_fields is a placeholder (unused by a surface model). Saved {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
