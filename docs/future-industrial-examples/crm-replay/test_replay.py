"""Checks for the CRM replay script. Run from this folder: python -B -m unittest -v test_replay"""
import json
import math
import unittest
import warnings
from pathlib import Path

import replay

HERE = Path(__file__).resolve().parent


def made_up_cases():
    """A smooth made-up drag law on a 13 x 8 x 3 grid, 312 cases. It checks the wiring and nothing else."""
    cases = []
    for i in range(13):
        for j in range(8):
            for k, p0 in enumerate((1e5, 2e5, 4e5)):
                mach, alpha = 0.30 + 0.055 * i, -14.0 + 4.0 * j
                cases.append({"case_id": f"made-up-{i}-{j}-{k}", "mach": mach, "alpha": alpha, "p0_pa": p0,
                              "cd": 0.02 + 0.0004 * alpha ** 2 + 0.01 * mach - 0.001 * math.log10(p0)})
    return cases


class Replay(unittest.TestCase):
    def test_saved_results_replay(self):
        self.assertEqual(replay.main([]), 0)

    def test_split_rule(self):
        cases, _, _ = replay.nasa_cases()
        self.assertEqual(len(cases), 255)
        replay.assign_training(cases)
        pool = [c for c in cases if c["role"] == "method"]
        self.assertEqual((len(cases) - len(pool), len(pool)), (128, 127))
        for rep in (0, 1, 500):
            build, bound, kept = replay.parts(pool, rep)
            ids = [c["case_id"] for part in (build, bound, kept) for c in part]
            self.assertEqual((len(build), len(bound), len(kept)), (44, 51, 32))
            self.assertEqual(len(set(ids)), len(pool))
        self.assertNotEqual([c["case_id"] for c in replay.parts(pool, 1)[1]],
                            [c["case_id"] for c in replay.parts(pool, 2)[1]])

    def test_band_edges_follow_onera(self):
        self.assertEqual([replay.band(a) for a in (-10, -9.99, -3, 0, 3, 3.01, 10)],
                         [replay.BANDS[2], replay.BANDS[1], replay.BANDS[0], replay.BANDS[0], replay.BANDS[0],
                          replay.BANDS[1], replay.BANDS[2]])
        cases = [{"case_id": str(a), "mach": 0.85, "alpha": a, "role": "train"} for a in (-12.0, 12.0)]
        contract = replay.contract_for(cases, ["mach", "alpha"])
        run = replay.runner()
        coords, _ = run.readable(contract)
        cell = {a: run.cell_of({"mach": 0.85, "alpha": a}, coords, contract)[1] for a in (-10, -9.99, -3, 3, 3.01, 10)}
        self.assertEqual(cell[-10] + 1, cell[-9.99])
        self.assertEqual(cell[-3], cell[3])
        self.assertEqual(cell[3] + 1, cell[3.01])
        self.assertEqual(cell[3.01] + 1, cell[10])

    def test_sizing_uses_the_repository_rule(self):
        header, rows = replay.sizing()
        first = dict(zip(header, rows[0]))
        self.assertEqual((first["method_pool"], first["build"], first["bound"], first["kept_back"]), (156, 55, 62, 39))
        self.assertEqual([first[k] for k in header[8:13]], [29, 36, 42, 46, 49])

    def test_saved_rehearsal_never_worse_than_its_table(self):
        saved = json.loads((HERE / "results" / "nasa-rehearsal.json").read_text())
        self.assertEqual(saved["recuts"], 500)
        for record in saved["tolerances"].values():
            self.assertEqual(record["judged_worse_than_table_candidate"], 0)

    def test_three_input_table_runs(self):
        recuts, replay.RECUTS = replay.RECUTS, 20
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")     # the made-up law is exact, so the fit touches its limits
                _, _, ledger, summary, _ = replay.replay(made_up_cases(), "made-up")
        finally:
            replay.RECUTS = recuts
        self.assertEqual(summary["surrogate_inputs"], ["mach", "alpha", "log10_p0"])
        self.assertEqual((summary["surrogate_training"], summary["method_pool"]), (156, 156))
        self.assertEqual(len(ledger), 20 * 4 * len(replay.SWEEP))
        loose = summary["tolerances"]["20"]
        self.assertEqual(loose["judged_worse_than_table_candidate"], 0)
        self.assertLess(loose["methods"]["box_95"]["median_kept_to_solver"], loose["kept_back_cases"])

    def test_quality_screen_marks_cases_unresolved(self):
        cases = made_up_cases()
        for i, c in enumerate(cases):
            c["std_drag"] = 2e-4 if i % 4 == 0 else 5e-5
        replay.assign_training(cases)
        roles = [c["role"] for c in cases]
        self.assertEqual((roles.count("unresolved"), roles.count("train"), roles.count("method")), (78, 117, 117))
        self.assertTrue(all(c["role"] == "unresolved" for c in cases[::4]))


if __name__ == "__main__":
    unittest.main()
