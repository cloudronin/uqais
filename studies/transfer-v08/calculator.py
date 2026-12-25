"""Read-only study query. Run python -I calculator.py --help."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def lookup(case,mode,query,scope,tolerance,content):
    result = dict(version="v0.8-T1",approved=False,case=case,mode=mode,query=query,scope=scope,
                  tolerance=tolerance,content=content,decision="not assessed",
                  reason="outside frozen scope or missing evidence",exceedance=1.)
    path = HERE/"decisions.csv"
    try:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=(HERE/"lock.txt").read_text().strip():
            return result
        with path.open() as f:
            for r in csv.DictReader(f):
                if all(r[k]==result[k] for k in ("case","mode","query","scope")) and (
                        float(r["tolerance"]),float(r["content"]))==(tolerance,content):
                    return dict(result,decision=r["decision"],reason=r["reason"],
                                lower=float(r["lower"]),upper=float(r["upper"]),
                                exceedance=float(r["exceedance"]),
                                limitation={"roster":"archived cars only, no future inference",
                                            "iid":"conditional DKW, fixed T1 family",
                                            "future":"no eligible population evidence",
                                            "real":"mathematical expression only"}[scope])
    except (OSError,ValueError,KeyError):
        return result
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description="Draft T1 evidence lookup. Exact registered requests only.")
    for key in ("case","mode","query","scope"):
        parser.add_argument(key)
    for key in ("tolerance","content"):
        parser.add_argument(key,type=float)
    args = vars(parser.parse_args())
    if not (0<=args["tolerance"]<float("inf") and 0<args["content"]<1):
        parser.error("invalid risk setting")
    print(json.dumps(lookup(**args),indent=2))
