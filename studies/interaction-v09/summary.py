"""Assemble stand-alone prefix budgets alongside physically shared attempts."""
import json
from pathlib import Path

from runner import DESIGN, dump, sha


def summarize():
    paths = ["design.json","pins.json","../../docs/protocols/uqais-v0.9.md",
             "runner.py","policy.py","industrial.py","industrial.json","summary.py","checks.py"]
    cases = {}
    for case,setup in [("pipe",56),("sphere",64),("airfoil",0)]:
        receipts = []
        for phase in DESIGN["phases"]:
            p = f"{case}/{phase}"
            paths.extend([p+".json",p+".csv"])
            receipts.append(json.loads(Path(p+".json").read_text()))
        s,c,a = receipts
        arms = {}
        for arm,r in c["arms"].items():
            arms[arm] = {k:v for k,v in r.items() if k!="rows"}
            arms[arm].update(audit_accepted=a["arms"][arm],n=c["samples"][arm],
                             deferred=len(r["rows"])-len(r["accepted"]))
        cases[case] = dict(arms=arms,shared_attempts=sum(x["attempts"] for x in receipts),
                           missing=[x["missing"] for x in receipts],setup_calls=3*setup,
                           paired_identity_checks=sum(x["draws_per_state"] for x in receipts)*
                           (s["planning"]["A"]["classes"]-s["planning"]["C"]["classes"]),
                           total_seconds=sum(x["seconds"] for x in receipts))
    return dict(base=DESIGN["base"],local=cases,archives=json.loads(Path("industrial.json").read_text()),
                sha256={p:sha(p) for p in paths})


if __name__=="__main__":
    dump("summary.json",summarize())
