"""No synthetic evidence in the frozen reader. Set tests below use synthetic routings."""
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from uqais import assess as a

ROOT = Path(__file__).resolve().parents[1]


def request(case="pipe", **settings):
    return a.Request.parse({**a.template(case), **settings})


class Assessment(unittest.TestCase):
    def test_real_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-m", "uqais.cli", "assess"]
            obj = json.loads(subprocess.check_output(cmd+["--template","pipe"]))
            path = Path(tmp)/"request.json"
            for method in ("dkw", "wilks"):
                obj.update(query="2000-2600", method=method)
                path.write_text(json.dumps(obj))
                result = json.loads(subprocess.check_output(cmd+["--request",str(path),"--root",str(ROOT)]))
                self.assertEqual(result, a.assess(request(query="2000-2600",method=method),ROOT))
                self.assertEqual(result["selection"], "table")
                self.assertFalse(result["operational_authorization"])

    def test_set_inclusion(self):
        # All disjoint, overlapping, empty and identical sets on a four-case population.
        for t,r in itertools.product(range(16),repeat=2):
            cost = (0,1,2,9)
            choices = [a.fill_in(t>>i&1,r>>i&1) for i in range(4)]
            self.assertEqual([i for i,x in enumerate(choices) if x=="table"],
                             [i for i in range(4) if t>>i&1])
            self.assertEqual([i for i,x in enumerate(choices) if x!="defer"],
                             [i for i in range(4) if (t|r)>>i&1])
            self.assertLessEqual(sum(w for w,x in zip(cost,choices) if x=="defer"),
                                 sum(w for i,w in enumerate(cost) if not t>>i&1))

    def test_entire_locked_family(self):
        records = a.load(ROOT)
        with patch.object(a,"load",return_value=records):
            for row in records[0]:
                mode = row["mode"]
                method = {"iid":"dkw","real":"enclosure","future":"census","roster":"census"}[row["scope"]]
                req = request(row["case"],mode=mode,scope=row["scope"],query=row["query"],
                              method=method,tolerance=float(row["tolerance"]),content=float(row["content"]))
                out = a.assess(req,ROOT)
                self.assertFalse(out["operational_authorization"])
                self.assertEqual(out["status"]=="accept",row["decision"]=="accept")
                if row["decision"]!="not assessed":
                    self.assertEqual(out["status"],row["decision"])
                    self.assertEqual(out["band"]["lower"],float(row["lower"]))
                if out.get("table_accept"):
                    self.assertEqual(out["selection"],"table")
                if mode=="continuous":
                    self.assertFalse(out.get("table_comparable"))

    def test_fail_closed(self):
        for field in a.template("pipe")["binding"]:
            obj = a.template("pipe")
            obj["binding"][field] = "changed"
            self.assertIn(a.assess(a.Request.parse(obj),ROOT)["status"],("outside scope","requalify"))
        for req,status in [
            (request(query=""),"missing input"),
            (request(query="1200-1500"),"outside scope"),
            (request("airfoil"),"failed reference"),
            (request("net",scope="future"),"missing evidence"),
            (request("sphere"),"fails content"),
            (request("sphere",mode="continuous",scope="real",query="mixed-speed-law",method="enclosure"),
             "missing evidence"),
            (request(method="wilks",content=.8),"outside scope"),
            (request(tolerance=.151),"outside scope"),
            (request(mode="continuous",scope="real",method="enclosure",query="180-220"),"outside scope")]:
            result = a.assess(req,ROOT)
            self.assertEqual((result["status"],result["selection"]),(status,"defer"))

    def test_altered_or_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(a.assess(request(),tmp)["status"],"invalid evidence")
            folder = Path(tmp)/"studies/transfer-v08"
            folder.mkdir(parents=True)
            (folder/"manifest.json").write_text("{}")
            self.assertEqual(a.assess(request(),tmp)["status"],"invalid evidence")
        read = Path.read_bytes
        with patch.object(Path,"read_bytes",lambda p:b"altered" if p.name=="decisions.csv" else read(p)):
            self.assertEqual(a.assess(request(),ROOT)["status"],"invalid evidence")

    def test_fill_and_limits(self):
        self.assertEqual(a.assess(request("sphere",mode="point",query="1.516e-05"),ROOT)["selection"],"route")
        self.assertEqual(a.assess(request("ml",mode="point",query="in_range"),ROOT)["selection"],"route")
        self.assertEqual(a.assess(request("airfoil",mode="point",query="9"),ROOT)["status"],
                         "insufficient evidence")
