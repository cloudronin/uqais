import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
from uofa_cli import remit

import analysis
import inference
import prepare


class Protocol(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(prepare.canonical("DrivAer_F_D_WM_WW_0002"),"F_D_WM_WW_2")
        cases = prepare.read_cases()
        roles = {r["id"]:r["role"] for r in cases}
        self.assertEqual(len(roles),1930)
        self.assertEqual(Counter(roles.values()),prepare.NAMES)
        self.assertEqual(prepare.form(cases),json.loads((prepare.HERE/"reference.remit.json").read_text()))
        self.assertFalse(remit.errors(remit.check(prepare.form(cases))))
        for size, counts in [(220,[76,88,56]),(440,[156,176,108]),(880,[308,352,220])]:
            parts=prepare.parts(roles,size,1)
            self.assertEqual([len(p) for p in parts.values()],counts)
            ids=set(sum(parts.values(),[]))
            self.assertEqual(len(ids),size)
            self.assertTrue(all(roles[c]=="method" for c in ids))
            self.assertEqual(set(Counter(c[:3] for c in ids).values()),{size//4})

    def test_synthetic_scales(self):
        cases=[dict(car_type="F_D",role="train_box",area_m2=2+i/400,cd_published=.2+i/5000,
                    pred=.2+i/5000) for i in range(300)]
        self.assertEqual(inference.calibrate(cases)["frozen"]["option"],"A")
        for r in cases:
            r["pred"]=r["cd_published"]*r["area_m2"]/2.3
        fit=inference.calibrate(cases)
        self.assertEqual(fit["frozen"]["option"],"B")
        self.assertAlmostEqual(fit["fitted_Aref_m2"],2.3)
        cases[0]["role"]="validation"
        with self.assertRaises(ValueError):
            inference.calibrate(cases)

    def test_gate(self):
        for score in (.799999,.8):
            record=dict(passed=True,validation=dict(n=150,R2=score))
            if score<.8:
                with self.assertRaises(ValueError):
                    inference.check_gate(record)
            else:
                inference.check_gate(record)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                inference.cohort("study",prepare.read_cases(),Path(d),"abc")

    def test_synthetic_router(self):
        form=prepare.form(prepare.read_cases())
        contract=analysis.remit.to_contract(form,example="drivaernet",contract="reference")
        coords,_=analysis.run.readable(contract)
        rows=[]
        for i in range(160):
            r=dict(pos=i,err=.005,car_type=prepare.TYPES[i%4],length=4.9,width=2.03,height=1.4,
                   body="F",underbody="D",wheel="WW")
            r["cell"]=analysis.run.cell_of(r,coords,contract)
            rows.append(r)
        p=dict(build=rows[:40],bound=rows[40:100],kept_back=rows[100:140])
        carts={"cart":analysis.cart_routes(p["build"],np.ones((160,4)))}
        m=analysis.measure(contract,coords,p,rows[140:],carts)
        self.assertEqual(m["fill"]["total"]["cfd"],0)
        self.assertEqual(m["box_95"]["total"]["coverage"],1.)
        self.assertEqual(analysis.summarize([m])["box_975"]["worse_than_table"],0)
