# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The free-stream speed: the one the batch trains at, and the one a finished case ran at.

Speed is the experiment's hidden variable (studies/domains/racecar.json). It is a setting of the CFD
run, recorded in summary.json as "freestream_speed" (m/s) beside the parameters, never among them, so
nothing that reads a case's parameters sees it.
"""

import json
import re
from pathlib import Path

U_INF = 50.0          # m/s, D-41: every training case, and any case with no recorded speed


def case_speed(case):
    """The speed (m/s) a case ran at: its summary.json, else the free stream in its own U file (a kept
    scratch folder, runs/<case>), else U_INF. Every whole-car case before 2026-12-22 ran at U_INF."""
    case = Path(case)
    if (case / "summary.json").exists():
        return float(json.loads((case / "summary.json").read_text()).get("freestream_speed", U_INF))
    if (case / "0.orig" / "U").exists():
        return float(re.search(r"internalField uniform \((\S+) 0 0\)", (case / "0.orig" / "U").read_text()).group(1))
    return U_INF
