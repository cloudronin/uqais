"""Read-only, exact-scope lookup. No calibration, routing changes or extrapolation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def lookup(mode, query, tolerance, content):
    result = dict(version="v0.8 candidate", approved=False, use="draft what-if",
                  scope="pipe Nu, heat flux, log-uniform Pr 0.7–7, frozen model and reference",
                  mode=mode, query=query, decision="insufficient evidence")
    try:
        manifest = json.loads((HERE/"manifest.json").read_text())
        path = HERE/"decisions.csv"
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"]["decisions.csv"]:
            return dict(result, reason="receipt mismatch")
        with path.open() as stream:
            for row in csv.DictReader(stream):
                if (row["mode"],row["query"],float(row["tolerance"]),float(row["content"])) != (
                        mode,query,tolerance,content):
                    continue
                if row["decision"] == "not assessed":
                    break
                return dict(result, tolerance=tolerance, content=content, decision=row["decision"],
                            probability_error_above_tolerance_at_most=float(row["exceedance_bound"]),
                            interpretation=("two fixed alternatives, simultaneous 95% DKW family"
                                            if mode=="finite" else "entire closed interval, real GP, deterministic"),
                            evidence=manifest["sha256"]["decisions.csv"])
    except (OSError, KeyError, ValueError):
        return dict(result, reason="missing or invalid receipt")
    return dict(result, reason="outside frozen scope")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode")
    parser.add_argument("query",help="exact registered Re pair e.g. 300-400")
    parser.add_argument("tolerance",type=float)
    parser.add_argument("content",type=float)
    print(json.dumps(lookup(**vars(parser.parse_args())),indent=2,allow_nan=False))
