import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("budget_guard", ROOT / "studies/drivaerml/budget_guard.py")
budget_guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(budget_guard)

RUN = {"actual_status": "running", "intended_status": "running", "dph_total": 3.12, "storage_total_cost": 0.22}
OUTBID = {"actual_status": "exited", "intended_status": "stopped", "dph_total": 3.12, "storage_total_cost": 0.22}


def play(snaps, cap, credit=50.0, state=None):
    """snaps: (hours, instance). Credit never moves, as when Vast posts charges late."""
    state = dict(state or {})
    actions = []
    for hours, inst in snaps:
        acts, state = budget_guard.decide(state, {"t": hours * 3600, "credit": credit, "instance": inst}, cap, 120)
        actions += acts
    return actions, state


class BudgetGuardTest(unittest.TestCase):
    def test_an_outbid_instance_is_charged_its_disk_rate_not_the_rate_vast_still_shows(self):
        # Vast keeps dph_total at the full rate for an outbid instance (seen 2026-12-06).
        _, state = play([(0, RUN), (1, RUN), (1 + 2 / 60, OUTBID), (5, OUTBID), (5 + 2 / 60, RUN)], cap=100)
        # gaps that cross a status change are charged at the higher rate
        expected = 3.12 * 1 + 3.12 * 2 / 60 + 0.22 * (5 - 1 - 2 / 60) + 3.12 * 2 / 60
        self.assertAlmostEqual(state["accrued"], expected, places=6)

    def test_a_long_pause_does_not_reach_the_cap(self):
        actions, _ = play([(0, RUN), (0.1, OUTBID), (30, OUTBID)], cap=10)
        self.assertFalse([m for k, m in actions if k == "destroy"])  # 30 h at full rate would be $94

    def test_running_time_still_reaches_the_cap(self):
        actions, _ = play([(0, RUN), (2, RUN), (3, RUN), (3.3, RUN)], cap=10)
        self.assertTrue([m for k, m in actions if k == "destroy"])

    def test_a_restarted_guard_keeps_what_was_already_counted(self):
        _, state = play([(0, OUTBID), (1, OUTBID)], cap=100, state={"start_credit": 50.0, "accrued": 5.0})
        self.assertAlmostEqual(state["accrued"], 5.0 + 0.22, places=6)

    def test_a_credit_rise_is_a_top_up_not_spend_coming_back(self):
        state = {}
        for t, credit in ((0, 30.0), (1, 26.9), (1.1, 76.6)):
            acts, state = budget_guard.decide(state, {"t": t * 3600, "credit": credit, "instance": RUN}, 100, 120)
        self.assertAlmostEqual(state["topups"], 76.6 - 26.9, places=6)
        self.assertIn("spend $3.43", [m for k, m in acts if k == "info"][0])


if __name__ == "__main__":
    unittest.main()
