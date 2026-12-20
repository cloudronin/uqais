"""The case table: every split case once, part and stratum from the split, kept-back answers kept apart."""
import csv
import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uqais import cases, splits

HAVE_PHYSMAP = importlib.util.find_spec("physmap") is not None


class CaseTable(unittest.TestCase):
    def check_table(self, source, n):
        doc = splits.load_doc(source)
        table = cases.rows(source)
        self.assertEqual(len(table), n)
        for r in table:
            self.assertIn(r["case_id"], doc["parts"][r["part"]])
            self.assertIn(r["case_id"], doc["universe"]["ids"][r["stratum"]])
            for column in (*cases.CORE, cases.PREDICTED, cases.ANSWER):
                self.assertIn(column, r)
            self.assertTrue(any(k.startswith("guard_") for k in r))
        return table

    @unittest.skipUnless(HAVE_PHYSMAP, "physmap is not installed")
    def test_pipe_table(self):
        table = self.check_table("pipe", 45)
        self.assertLessEqual({r["guard_closure_fired"] for r in table}, {0, 1})

    def test_drivaerml_table(self):
        self.check_table("drivaerml", 145)

    def test_write_keeps_kept_back_answers_apart(self):
        doc = splits.load_doc("drivaerml")
        with TemporaryDirectory() as tmp:
            hashes = cases.write("drivaerml", tmp)
            self.assertEqual(set(hashes), {"cases.csv", "kept_back_answers.csv"})
            with open(Path(tmp)/"cases.csv") as f:
                open_rows = list(csv.DictReader(f))
            with open(Path(tmp)/"kept_back_answers.csv") as f:
                answer_ids = [r["case_id"] for r in csv.DictReader(f)]
            self.assertEqual(len(open_rows), 145)
            for r in open_rows:
                self.assertEqual(r[cases.ANSWER] == "", r["part"] == "kept_back", r["case_id"])
            self.assertEqual(sorted(answer_ids), sorted(doc["parts"]["kept_back"]))
            kept = splits.load("drivaerml", "kept_back", cases.read(Path(tmp)/"cases.csv"))
            self.assertFalse(any(splits.is_answer(k) for c in kept for k in c))

    def test_sources_without_data_say_so(self):
        for source in ("coldplate", "superwing", "carbench", "racecar"):
            with self.assertRaises(cases.DataNotAvailable):
                cases.ADAPTERS[source]()
        self.assertEqual(set(cases.ADAPTERS), set(splits.rules()["sources"]))

    def test_inputs_are_pinned(self):
        for source, files in cases.PINS.items():
            for rel in files:
                cases._pinned(source, rel)


if __name__ == "__main__":
    unittest.main()
