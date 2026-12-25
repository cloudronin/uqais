"""Compare all v1 requests with a clean pre-extension checkout."""
import json
import subprocess
from collections import Counter
from pathlib import Path

from uqais import assess, bundle

ROOT = Path(__file__).resolve().parents[2]
BASE = "5d82cd01c9fa2ba5624caf5b971a711f7bf0d223"


def replay():
    from uqais import compose
    def git(*args):
        return subprocess.check_output(["git", "-C", ROOT, *args])
    # Load only the pinned v1 reader, not the new module, for baseline results.
    source = git("show", BASE+":src/uqais/assess.py")
    assert source == Path(assess.__file__).read_bytes()
    original = {}
    exec(compile(source, "baseline-assess.py", "exec"), original)
    paths = ["studies/transfer-v08/manifest.json", "studies/transfer-v08/decisions.csv",
             "studies/transfer-v08/counts.csv", "studies/interaction-v09/summary.json"]
    paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/"studies/interaction-v09").glob("*/*.json"))]
    hashes = {}
    for path in paths:
        raw = git("show", BASE+":"+path)
        assert raw == (ROOT/path).read_bytes()
        hashes[path] = bundle.digest(raw)
    frozen = bundle.read(ROOT/paths[3])
    for path,digest in frozen["sha256"].items():
        assert bundle.digest((ROOT/"studies/interaction-v09"/path).read_bytes()) == digest
    v9 = {name:{a:dict(accepted=r["accepted"], counts=r["counts"], total=r["total"])
                for a,r in v["arms"].items()} for name,v in frozen["local"].items()}
    v9["archives"] = frozen["archives"]
    decisions, _ = assess.load(ROOT)
    methods = dict(iid="dkw", roster="census", future="census", real="enclosure")
    results = {}
    for case in assess.BINDINGS:
        records, statuses = [], Counter()
        for row in decisions:
            if row["case"] != case:
                continue
            req = assess.template(case)
            req.update(mode=row["mode"], query=row["query"], scope=row["scope"],
                       tolerance=float(row["tolerance"]), content=float(row["content"]))
            for method in [methods[row["scope"]]] + (["wilks"] if row["wilks07"] and row["scope"] == "iid" else []):
                req["method"] = method
                prior = original["assess"](original["Request"].parse(req), ROOT)
                result = compose.compose(req, ROOT)
                assert bundle.dump(result["relative"]) == bundle.dump(prior)
                assert result["physical"]["status"] == "not_assessed"
                records.append(bundle.dump(prior))
                statuses[prior["status"]] += 1
        assert records
        results[case] = dict(count=len(records), statuses=dict(statuses),
                             sha256=bundle.digest(("\n".join(records)+"\n").encode()))
    return dict(base=BASE, files=hashes, v1=results, v09=v9)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    result = replay()
    print(result["v1"])
    Path("replay.json").write_text(json.dumps(result,indent=2)+"\n")
