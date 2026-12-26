"""v0.11 step 8, watch after approval (studies/watch-v011). Runs that study's offline gates here too,
so the full suite fails if step 6, its design or the watch rule drift apart. The rule itself is
uqais.watch_v011 in the package; the study folder holds its gates and a pass-through watch.py."""
import importlib.util
import sys
import unittest
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "studies" / "watch-v011"
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, STUDY / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(HAVE, "numpy / scipy not installed")
class WatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        saved = {name: sys.modules.get(name) for name in ("watch", "checks")}
        try:
            _load("watch")
            cls.checks = _load("checks")
        finally:
            for name, module in saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module

    def test_every_gate_is_listed(self):
        gates = sorted(n for n in vars(self.checks) if n.startswith("test_"))
        ran = sorted(n[len("test_gate_"):] for n in vars(type(self)) if n.startswith("test_gate_"))
        self.assertEqual([g[len("test_"):] for g in gates], ran)


def _gate(name):
    def run(self):
        getattr(self.checks, name)()
    return run


for _name in ("test_pins", "test_step6_unchanged", "test_counts", "test_guard", "test_picks",
              "test_missing", "test_drift", "test_false_alarm", "test_plan"):
    setattr(WatchTest, "test_gate_" + _name[len("test_"):], _gate(_name))


if __name__ == "__main__":
    unittest.main()
