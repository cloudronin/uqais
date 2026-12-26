"""v0.9 planning and the step 6 verdict, as frozen by studies/interaction-v09.

policy.py and design.json here are byte-for-byte the files of that study, which stays the record.
Their SHA-256 is pinned in studies/watch-v011/design.json and checked by tests/test_watch.py and
tests/test_interaction_v09_package.py. Protocol: docs/protocols/uqais-v0.9.md.
"""
import json
from pathlib import Path

DESIGN_PATH = Path(__file__).resolve().parent/"design.json"


def design():
    """The v0.9 design, read from the packaged file."""
    return json.loads(DESIGN_PATH.read_text())
