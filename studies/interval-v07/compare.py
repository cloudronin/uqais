"""Compare completed detached replays against each other and untouched receipts."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE, POST = map(Path, sys.argv[1:3])
ROUND = list(map(Path, sys.argv[3:])) or [BASE, POST]
assert len(ROUND) == 2
RQ = "studies/rq1-throwaway/"
ML = "studies/drivaerml/remit-v05/"
PIPE = RQ + "pipe-re4000/"
S = RQ + "steps4to7/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(path):
    if path.suffix == ".json":
        return json.dumps(json.loads(path.read_bytes()), sort_keys=True, separators=(",", ":")).encode()
    if path.suffix == ".gz":
        return gzip.decompress(path.read_bytes())
    return path.read_bytes()


def files(patterns):
    return sorted(p.relative_to(ROOT) for pattern in patterns for p in ROOT.glob(pattern) if p.is_file())


outputs = files([S+"results-v0.6/*", ML+"cases/steps4to7-reference-v0.6/*",
                 ML+"round/results/steps4to7-v0.6/**/*.json", ML+"round/results/steps4to7-v0.6/summary.md",
                 PIPE+"cuts/gnielinski-2013*", PIPE+"fixed-cuts/gnielinski-2013*"])
assert len(outputs) == 23
inputs = files([S+"contracts/*.json", S+"cases/*.csv", S+"run.py", PIPE+"rerun.py",
                PIPE+"cases/gnielinski-2013.csv", ML+"cases/drivaerml.csv", ML+"reference.remit.json",
                ML+"steps4to7.py", ML+"round/results/remit/*.remit.json", ML+"round/results/fixes/*.remit.json", "studies/splits/drivaerml.json", "studies/drivaernet/results/counts-880.csv",
                RQ+"blind-runs/v0.5-pipe-held/results/fixes/*.remit.json",
                "docs/protocols/uqais-v0.7.md", "studies/interval-v07/instrument.py", "studies/interval-v07/cached_round.py"])
report = dict(tests={"baseline":145, "candidate":153, "subtests_each":5},
              seeds={"worked_examples":"1 and 2-501", "DrivAerML":"shared split and 1-500",
                     "pipe":"1 and 2-501 at 145/290/435/580/870, 1 at 1450"},
              main="41a12774c4bb49fe4077a4232cf87d65891381d1", protocol="v0.7 candidate",
              sha256={str(p): sha((ROOT/p).read_bytes()) for p in inputs},
              commands=["python -I "+S+"run.py", "python -I "+ML+"steps4to7.py --reference-only",
                        "python -I $root/studies/interval-v07/cached_round.py",
                        "python -I "+PIPE+"rerun.py route --rule gnielinski-2013"],
              drivaernet="offline verify_results.py and verify_primary.py only, 500 cuts verified",
              order=["committed", "baseline", "point_adapter"], results={})
for path in outputs:
    trees = ROUND if str(path).startswith(ML+"round/") else [BASE, POST]
    paths = [root/path for root in [ROOT, *trees]]
    raw = [sha(p.read_bytes()) for p in paths]
    hashes = [sha(canonical(p)) for p in paths]
    report["results"][str(path)] = dict(raw=raw, canonical=hashes, exact=len(set(hashes)) == 1)
(HERE/"regression.json").write_text(json.dumps(report, indent=2)+"\n")
assert all(v["exact"] for v in report["results"].values())
