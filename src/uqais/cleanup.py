"""Moved to uqais.agents.cleanup (the agent track is parked; docs/shared-split-spec.md, step R10).

This name stays so that `uqais.cleanup` and `from uqais import cleanup` keep working: it is the same module.
"""
import sys

from .agents import cleanup as _moved

sys.modules[__name__] = _moved
