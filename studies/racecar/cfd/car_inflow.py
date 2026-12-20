# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The air reaching the floor in a finished, kept whole-car case (Vishnu, 2026-12-08), measured
the same way as in the floor runs, so a car and a floor run compare like for like.

    python -m cfd.car_inflow <case_dir> [--floor donor_t17] [--no-sample]

1. Samples floor_alone's inflow planes (x = 0.45 ... 1.5 m, cutting planes, averaged fields) on
   the case's decomposed solution with postProcess (no solve).
2. Writes inflow_table.json: per plane, inside the tunnel's own band and under its roof, the
   flow rate (full car, m^3/s), Ux/U, Cp0, reversed share (floor_alone.inflow_table).
3. Prints the sideways measure behind the front tyre (cfd/sideways.py: inwash and wake edge).

The tunnel band and roof come from the floor the car carries: revision D carries DONOR_T17
(geometry.py), the floor runs' `donor_t17`. The nominal ride heights set the pitch."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

from carscript.dims import NOMINAL, dim
from cfd import case as C
from cfd import floor_alone as F

FLDS = "(U p UMean pMean pTotalMean)"


def shim(case, floor, params):
    """inflow_table reads the floor and pitch from floor_alone.json; a car case has none, so write
    one that says only that (it is marked as written for the car)."""
    p = case / "floor_alone.json"
    if p.exists() and "written_for_car_inflow" not in json.loads(p.read_text()):
        raise SystemExit(f"{p} exists and is not ours")
    alpha = math.degrees(math.atan2(params["rear_ride_height"] - params["front_ride_height"], dim("wheelbase")))
    p.write_text(json.dumps({"written_for_car_inflow": True, "floor": floor, "params": params, "alpha_deg": alpha}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("--floor", default="donor_t17")
    ap.add_argument("--no-sample", action="store_true")
    a = ap.parse_args(argv)
    case = Path(a.case)
    shim(case, a.floor, dict(NOMINAL))
    if not a.no_sample:
        F.write_inflow_planes(case, avg=1)
        subprocess.run(["openfoam", "-c", f"mpirun -np {C.N_PROCS} postProcess -parallel -latestTime "
                        f"-fields '{FLDS}' -dict system/inflowPlanes > log.inflowPlanes 2>&1"], cwd=case, check=True)
    t = F.inflow_table(case)
    for k, v in t.items():
        print(f"{k} {v['fields']} flow {v['flow_m3s_full_car']:.3f} m3/s  Ux/U {v['Ux_over_U']:.3f}  "
              f"Cp0 {v['Cp0']:.3f}  reversed {v['reversed_share']:.3f}  band {v['y_band']}")
    subprocess.run([sys.executable, "-m", "cfd.sideways", str(case)], check=True)


if __name__ == "__main__":
    main()
