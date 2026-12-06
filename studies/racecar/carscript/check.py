"""Gate H0.3: automated watertight check, no hand repair.

For every parameter set it builds the car, writes the three STL files exactly as the CFD
case does, reads them back with an independent library (trimesh) and checks:

  1. manifold3d reports a valid solid (status NoError)            -- per part
  2. the re-read STL is watertight, winding-consistent, a volume  -- per part
  3. each part is one connected piece                             -- per part
  4. volume is within 5 % of the nominal car (guards a lost part) -- body
  5. body and wheels do not touch: smallest gap >= 10 mm          -- body vs each wheel
  6. the body clears the ground by >= 5 mm                        -- body
  7. each wheel sits 8 mm into the ground (the contact patch)     -- wheels

Usage: python -m carscript.check [design.csv] [--out report.csv]
Exit status 1 if any case fails.
"""

import csv
import io
import itertools
import sys
from pathlib import Path

import numpy as np
import trimesh

from .dims import NOMINAL, PARAMS, dim
from .geometry import build_car

MIN_GAP_M = 0.010
MIN_CLEARANCE_M = 0.005


def _to_trimesh(solid):
    m = solid.to_mesh()
    tm = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
    buf = io.BytesIO()
    tm.export(buf, file_type="stl")           # binary STL round trip, as written to disk
    buf.seek(0)
    return trimesh.load(buf, file_type="stl", process=True)


def check_one(params, nominal_volume=None):
    parts = build_car(params, half=True)
    res = {}
    fails = []
    for name, solid in parts.items():
        tm = _to_trimesh(solid)
        ok = solid.status().name == "NoError"
        res[f"{name}_status_ok"] = ok
        res[f"{name}_watertight"] = bool(tm.is_watertight)
        res[f"{name}_winding"] = bool(tm.is_winding_consistent)
        res[f"{name}_is_volume"] = bool(tm.is_volume)
        res[f"{name}_pieces"] = len(solid.decompose())
        res[f"{name}_tris"] = solid.num_tri()
        for k in ("status_ok", "watertight", "winding", "is_volume"):
            if not res[f"{name}_{k}"]:
                fails.append(f"{name}:{k}")
        if res[f"{name}_pieces"] != 1:
            fails.append(f"{name}:pieces={res[f'{name}_pieces']}")
    body = parts["body"]
    res["body_volume_m3"] = round(body.volume(), 5)
    if nominal_volume:
        dv = abs(body.volume() - nominal_volume) / nominal_volume
        res["body_volume_rel_to_nominal"] = round(dv, 4)
        if dv > 0.05:
            fails.append("body:volume")
    for w in ("wheel_front", "wheel_rear"):
        gap = body.min_gap(parts[w], 0.2)
        res[f"gap_body_{w}_mm"] = round(gap * 1000, 1)
        if gap < MIN_GAP_M:
            fails.append(f"gap:{w}")
        zmin = parts[w].bounding_box()[2]
        res[f"{w}_into_ground_mm"] = round(-zmin * 1000, 2)
        if abs(-zmin * 1000 - dim("tyre_squash")) > 0.5:
            fails.append(f"{w}:ground_contact")
    zmin = body.bounding_box()[2]
    res["body_ground_clearance_mm"] = round(zmin * 1000, 1)
    if zmin < MIN_CLEARANCE_M:
        fails.append("body:ground_clearance")
    res["pass"] = not fails
    res["fails"] = ";".join(fails)
    return res


def corner_sets():
    """Every corner of the full declared box (training range joined with the out-of-range band)."""
    names = list(PARAMS)
    bounds = []
    for n in names:
        b = [PARAMS[n]["train"]] + ([PARAMS[n]["oor"]] if PARAMS[n]["oor"] else [])
        bounds.append((min(x[0] for x in b), max(x[1] for x in b)))
    for combo in itertools.product(*bounds):
        yield dict(zip(names, combo))


def main(argv):
    design = None
    out = None
    args = list(argv)
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    if args:
        design = args[0]
    nominal_volume = build_car(NOMINAL, half=True)["body"].volume()
    sets = [("nominal", dict(NOMINAL))] + [(f"corner{i:02d}", p) for i, p in enumerate(corner_sets())]
    if design:
        with open(design) as f:
            for r in csv.DictReader(f):
                sets.append((r["case_id"], {n: float(r[n]) for n in PARAMS}))
    rows = []
    n_fail = 0
    for cid, p in sets:
        r = {"case_id": cid, **p, **check_one(p, nominal_volume)}
        rows.append(r)
        n_fail += not r["pass"]
        if not r["pass"]:
            print(f"FAIL {cid}: {r['fails']}", flush=True)
    if out:
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    gaps = [min(r["gap_body_wheel_front_mm"], r["gap_body_wheel_rear_mm"]) for r in rows]
    clear = [r["body_ground_clearance_mm"] for r in rows]
    print(f"checked {len(rows)} cars: {len(rows) - n_fail} pass, {n_fail} fail; "
          f"smallest body-wheel gap {min(gaps)} mm; smallest ground clearance {min(clear)} mm")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
