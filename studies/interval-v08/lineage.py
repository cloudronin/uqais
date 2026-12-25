"""Record exact inputs and receipts. Does not generate any solver answers."""
from hashlib import sha256
import json
from pathlib import Path

from certify import design

sources = ["../../docs/protocols/uqais-v0.8.md", "../interval-v07/run.py",
           "../interval-v07/samples.csv", "../interval-v07/results.json",
           "../interval-v07/transfer/samples.csv", "../interval-v07/transfer/results.json",
           "../rq1-throwaway/build.py", "../rq1-throwaway/steps4to7/draw.py",
           "../../src/uqais/route_bound.py", "../rq1-throwaway/pipe-re4000/plan.md"]
files = sources + sorted(str(p) for p in Path(".").iterdir() if p.suffix in
                         (".py",".json",".csv",".png",".txt") and p.name!="manifest.json")
result = dict(version=design["version"], baseline=design["base"], registered="b83a2d2",
              locked="17152ed9d736bd38b5e223d500a1c02ae1e31c11", signed=False,
              build=dict(points=56,seed=0,reference="gnielinski-2013",wall="uniform_heat_flux"),
              calibration=dict(pipe=70701,transfer=70801,excluded_old_audits=[70702,70802]),
              audit=dict(seed=design["audit_seed"],key="query index, draw",references=59400,
                         population="common log-uniform Pr per interval across all its Re"),
              sha256={p:sha256(Path(p).read_bytes()).hexdigest() for p in files})
Path("manifest.json").write_text(json.dumps(result,indent=2)+"\n")
