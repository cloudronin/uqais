"""Hash the frozen evidence, code and declared sources, without inspecting held labels."""
import json
from pathlib import Path
from sample import cfg,sha

inputs = ["../../docs/protocols/uqais-v0.8-T1.md","../interval-v08/design.json",
          "../interval-v08/boxes.json","../interval-v08/decisions.csv","../interval-v08/freeze.py",
          "../interval-v08/finite.json","../interval-v08/model.json","../interval-v08/requirements.txt",
          "../interval-v07/run.py","../interval-v07/transfer/results.json",
          "../rq1-throwaway/build.py","../rq1-throwaway/steps4to7/draw.py",
          "../drivaerml/fullrun-results/data/checkpoint_fixed.txt","../splits/drivaerml.json",
          "../drivaerml/remit-v05/cases/drivaerml.csv","../drivaernet/cases.csv",
          "../drivaernet/prepare.py","../drivaernet/results/study.csv","../drivaernet/sources.json",
          "../../src/uqais/route_bound.py"]
inputs.extend(str(p) for p in sorted(Path("../rq1-throwaway/airfoil/polars").glob("*.csv")))
inputs.extend(str(p) for p in sorted(Path(".").iterdir()) if p.is_file() and p.name!="manifest.json")
result = dict(protocol=cfg["version"],parent=cfg["parent"],dependency=cfg["dependency"],
              registered="a52f18e",locked="7cb4e5ead889745f8706af89fcf46ec99f261537",signed=False,
              phases={"calibration":81001,"audit":81002},
              sha256={p:sha(p) for p in inputs})
Path("manifest.json").write_text(json.dumps(result,indent=2)+"\n")
