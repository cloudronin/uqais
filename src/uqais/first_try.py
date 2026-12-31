"""A deterministic live demonstration, with no reference table or saved answers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import warnings

from . import solvers, stepflow
from .workflow import CannotRun, Recipe, play

TRAIN, LEARN, PROOF, REQUEST = 20, 10, 40, 40
LIMIT_MM = .25
NOTE = ("This teaching solver does not replace OpenFOAM. The counts describe this example only. "
        "No independent reference is available for uncalled designs.")


def first_try():
    """Solve the first 20 cases, then use only fresh cases for routing and proof."""
    designs = stepflow.designs(TRAIN + LEARN + PROOF + REQUEST, seed=0)
    rows = {r["case_id"]: r for r in designs}
    if len(rows) != len(designs):
        raise ValueError("duplicate design ID")
    train, live = designs[:TRAIN], designs[TRAIN:]
    settings = solvers.prepare("step", stepflow.INPUTS)
    ledger = {}
    notes = []

    def pay(ids, role):
        if len(set(ids)) != len(ids) or ledger.keys() & set(ids):
            raise ValueError("duplicate solver request")

        def execute(k):
            return solvers.solve(settings, rows[k])

        # Each subprocess receives only the current design's three physical inputs.
        with ThreadPoolExecutor(max_workers=2) as pool:
            for k, (value, receipt) in zip(ids, pool.map(execute, ids), strict=True):
                ledger[k] = dict(role=role, value_mm=value, receipt=receipt)
        return {k: ledger[k]["value_mm"] for k in ids}

    paid = pay([r["case_id"] for r in train], "training")
    predictions = {}
    routing = None
    try:
        if None in paid.values():
            raise CannotRun("incomplete training batch")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            predict = stepflow.fast_model(train, list(paid.values()))
            estimates = predict(live)
        notes.extend(str(w.message) for w in caught)
        if not all(math.isfinite(v) for v in estimates):
            raise CannotRun("non-finite fast prediction")
        predictions = dict(zip((r["case_id"] for r in live), estimates, strict=True))
        roles = ["build"]*LEARN + ["certify"]*PROOF + ["test"]*REQUEST
        cases = [dict(r, group="step", split=split, pred=predictions[r["case_id"]])
                 for r, split in zip(live, roles, strict=True)]
        routing = play(Recipe(), cases, pay, limit=LIMIT_MM, seed=0,
                       budget=LEARN + PROOF, x=list(stepflow.INPUTS))
    except (CannotRun, ArithmeticError, ValueError) as exc:
        notes.append(f"Routing unavailable, sending outstanding cases to the solver: {exc}")

    kept = set()
    if routing is not None:
        if routing["outside_proof"]:
            raise ValueError("unexpected unproved answer")
        kept = {d["case_id"] for d in routing["decisions"] if d["decision"] == "keep"}
    if kept & ledger.keys() or not kept <= predictions.keys():
        raise ValueError("inconsistent decision ledger")
    pay([k for k in rows if k not in ledger and k not in kept], "fallback")
    counts = Counter(entry["role"] for entry in ledger.values())
    failures = [k for k, entry in ledger.items() if entry["value_mm"] is None]
    proof = [k for k in ledger if ledger[k]["role"] == "proof" and k not in failures]
    avoided = len(rows) - len(ledger)
    if avoided != len(kept):
        raise ValueError("unaccounted designs")
    return dict(
        message=NOTE, seed=0, limit_mm=LIMIT_MM,
        limit_source="Illustrative absolute error of 5% of a nominal 5 mm step, not an engineering tolerance.",
        design_source="Independent uniform draws over stepflow.INPUTS, assigned in order before solving.",
        planned=dict(training=TRAIN, learn=LEARN, proof=PROOF, requests=REQUEST),
        solver=settings, designs=designs, ledger=ledger, predictions_mm=predictions,
        routing=routing, warnings=notes, failed_ids=failures,
        counts=dict(all_solver_baseline=len(rows), calls=len(ledger),
                    **{r: counts[r] for r in ("training", "learn", "proof", "fallback")},
                    failed_calls=len(failures), completed=len(rows)-len(failures),
                    proof_observed=len(proof),
                    proof_exceedances=sum(abs(predictions[k]-ledger[k]["value_mm"]) > LIMIT_MM for k in proof),
                    trusted=len(kept), wrong_trusted=None if kept else 0,
                    calls_avoided=avoided, net_saved=None if failures else avoided,
                    error_adjusted_net=None if kept or failures else 0))


def main(argv):
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise ValueError(message)

    parser = Parser(prog="uqais first-try", description=NOTE)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", type=Path, help="write the complete JSON receipt to a new file")
    try:
        args = parser.parse_args(argv)
        if args.out and args.out.exists():
            raise ValueError("choose a new receipt file")
        result = first_try()
        data = json.dumps(result, allow_nan=False)
        if args.out:
            with args.out.open("x", encoding="utf8") as stream:
                print(data, file=stream)
    except (OSError, ValueError) as exc:
        print(json.dumps(dict(message=str(exc), error=type(exc).__name__)) if "--json" in argv else str(exc))
        return 2
    if args.json:
        print(data)
    else:
        print(NOTE)
        print(f"Limit: {LIMIT_MM} mm. {result['limit_source']}")
        print(json.dumps(result["counts"], indent=2))
        print("Failed calls are included in each stage. Null means unavailable.")
        for warning in result["warnings"]:
            print(warning)
    return 4 if result["failed_ids"] else 0
