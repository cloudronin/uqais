"""Moved to uqais.agents.live (the agent track is parked; docs/shared-split-spec.md, step R10).

This name stays so that `uqais.live` and `from uqais import live` keep working: it is the same module.
"""
import sys

from .agents import live as _moved

sys.modules[__name__] = _moved
