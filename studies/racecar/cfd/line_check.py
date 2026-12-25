# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Does the car's case run, start to end, on the OpenFOAM that is installed here? (D-106)

Which versions of each line are supported is found by running this on them, not written down in
advance. One run = one short case on a coarse mesh: every stage of Allrun, then every reader. It
writes line-check-<line>-<version>.json with the version read from the logs and a yes or no per
stage. It says nothing about the forces: the run is far too short for the average rule (D-105).

    python -m cfd.line_check --line opencfd
    FOUNDATION_BASHRC=/path/to/OpenFOAM-14/etc/bashrc python -m cfd.line_check --line foundation
"""

import argparse
import json
from pathlib import Path

from cfd.case import LINE, LINES

# Both numbers only make the run short; neither is a limit on any result. The mesh is twice the
# coarse level's cell size (cfd/case.py MESH_LEVELS), and the solver takes a handful of iterations.
H0 = 0.64
ITERS = 20


def stages(s, iters):
    """A yes or no per stage, from run_case's summary of the short case."""
    f = s.get("forces", {}).get("all", {})
    return {
        "allrun_finished": s.get("allrun_returncode") == 0,
        "mesh_built": bool(s.get("cells")),
        "solver_ran_every_iteration": f.get("iterations") == iters,
        "forces_read": all(isinstance(f.get(k), float) for k in ("drag_N", "downforce_N")),
        "residuals_read": "p" in s.get("residuals", {}),
        "yplus_read": bool(s.get("yplus")),
        "wheel_surface_read": len(s.get("wheel_contact", {})) == 2,
        "kept_files_written_and_read_back": bool(s.get("kept_files_verified")),
        "version_read_from_logs": bool(s.get("openfoam_version")),
    }


def main(argv=None, run_case=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--line", choices=sorted(LINES), default=LINE)
    ap.add_argument("--h0", type=float, default=H0, help="background cell size, m (default: %(default)s)")
    ap.add_argument("--iters", type=int, default=ITERS, help="solver iterations (default: %(default)s)")
    ap.add_argument("--procs", type=int, default=None, help="processes (default: the case's own, cfd/case.py N_PROCS)")
    ap.add_argument("--runs", default="line-check/runs")
    ap.add_argument("--data", default="line-check/dataset")
    a = ap.parse_args(argv)
    if run_case is None:
        from cfd.run_case import run_case
    from carscript.dims import NOMINAL

    more = {} if a.procs is None else {"n_procs": a.procs}
    s = run_case(f"linecheck_{a.line}", dict(NOMINAL), a.h0, a.runs, a.data, end_iter=a.iters, keep_scratch=True,
                 mesh_gate=False, line=a.line, **more)
    result = {"openfoam_line": a.line, "openfoam_version": s.get("openfoam_version"), "openfoam_build": s.get("openfoam_build"),
              "machine": s.get("machine"), "finished_utc": s.get("finished_utc"), "h0_m": a.h0, "iterations": a.iters,
              "cells": s.get("cells"), "stages": stages(s, a.iters), "error_tail": s.get("error_tail")}
    result["runs"] = all(result["stages"].values())
    out = Path(a.data) / f"line-check-{a.line}-{result['openfoam_version'] or 'unknown'}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    print(f"\n{'RUNS' if result['runs'] else 'DOES NOT RUN'} on the {LINES[a.line]}, version {result['openfoam_version']}: {out}")
    return 0 if result["runs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
