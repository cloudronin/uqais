"""One external score part and a tiny synthetic solver client."""
import argparse
import csv
import json
from pathlib import Path

from uqais import jobs
from uqais.workflow import load_recipe, play


class Axis:
    interface = "1"

    def __init__(self, scale=1):
        self.scale = scale

    def score(self, learn, cases, job):
        if any(row.keys() & {"truth", "error", "bad"} for row in cases):
            raise ValueError("unexpected outcome in score inputs")
        if not job["x"]:
            raise ValueError("axis-example requires a numeric input")
        return {k: [self.scale * abs(row["x"][0]) for row in rows]
                for k, rows in (("learn", learn), ("cases", cases))}


def recipe():
    return {"score": ("axis-example", {"scale": 2})}


def _write(path, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def prepare(root):
    root.mkdir()
    selected = load_recipe("axis-run")
    selected.save(root/"saved")
    rows = []
    for split, n_a, n_b in (("build", 10, 5), ("certify", 35, 5), ("test", 3, 2)):
        for group in ["A"]*n_a + ["B"]*n_b:
            i = len(rows)
            rows.append(dict(case_id=f"case-{i}", group=group, pred=1., split=split, x_axis=i/60))
    _write(root/"designs.csv", rows)
    return dict(fingerprint=selected.fingerprint(), designs=len(rows))


def _answer(row):
    # Evaluated only when specifically requested. No reference table.
    return row["pred"] + (.001*row["x_axis"] if row["group"] == "A" else .025)


def advance(root):
    ref = root/"saved"/"recipe.toml"
    restored = load_recipe(ref)
    if restored.fingerprint() != load_recipe("axis-run").fingerprint():
        raise ValueError("recipe changed")
    folder = root/"job"
    if not folder.exists():
        jobs.start(folder, root/"designs.csv", limit=.01, recipe=ref)
    request = jobs.next(folder)
    if request["role"] == "blocked":
        raise ValueError(request["reason"])
    answers = []
    for row in reversed(request["cases"]):
        answers.append(dict(case_id=row["case_id"], answer=_answer(row)))
    if answers:
        path = root/f"batch-{request['received']}.csv"
        _write(path, answers)
        jobs.answer(folder, path)
    data = jobs.report(folder)
    if data["role"] != "done":
        return dict(role=data["role"], calls=data["received"], head=data["head"])
    with (root/"designs.csv").open(newline="", encoding="utf-8") as f:
        rows = [dict(r, pred=float(r["pred"]), x_axis=float(r["x_axis"])) for r in csv.DictReader(f)]
    actual, paid = data["result"], data["answers"]
    # Replay from previously paid checks only. No fresh solver invocation.
    def replay(ids, role):
        return {k: paid[k] for k in ids}

    repeated = play(restored, rows, replay, seed=0, limit=.01, budget=55, x=["x_axis"])
    if repeated != actual or actual["promise"] is not None or actual["outside_proof"]:
        raise ValueError("replay or promise mismatch")
    learn, proof = set(actual["learning"]), set(actual["proof"])
    fallback = {d["case_id"] for d in actual["decisions"] if d["decision"] == "solver"}
    kept = {d["case_id"] for d in actual["decisions"] if d["decision"] == "keep"}
    if (learn | proof | fallback != set(paid) or len(learn)+len(proof)+len(fallback) != len(paid)
            or kept & paid.keys() or len(kept)+len(paid) != len(rows) or None in paid.values()):
        raise ValueError("inconsistent live charges")
    return dict(role="done", designs=len(rows), calls=len(paid), learning=len(learn), proof=len(proof),
                fallback=len(fallback), kept=len(kept), wrong_kept=None if kept else 0, promise=None,
                replay_equal=True, fingerprint=restored.fingerprint(), head=data["head"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "advance"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = (prepare if args.action == "prepare" else advance)(args.folder)
    print(json.dumps(result, allow_nan=False, indent=None if args.json else 2))
