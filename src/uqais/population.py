"""Population studies: draw tasks from a declared population and bound the event rate across them.

The runner (contract uqais-population@1) owns the population, the receipts and the
judge. uqais owns the draw, the design, the bound and the signed bundle. Receipts from
this contract are deterministic and carry UofA artifact pins, so verification re-derives every one.
"""
import hashlib
import json
from datetime import datetime, timezone

from . import bundle as c
from . import contract
from .bound import upper_limit
from .contract import Check

FILES = ("plan.json", "receipts.jsonl", "population-result.json", "report.md")
METHOD = "max-count-q90-cp95@1"
COVERAGE, CONFIDENCE = 0.90, 0.95


def plan(family, cou, seed, tasks=36, runs=157):
    entry = contract.pin(family)
    if entry["contract"] != "uqais-population@1":
        raise ValueError(f"{family} is not a population runner")
    if type(seed) is not int or type(tasks) is not int or type(runs) is not int or not 1 <= runs <= 100000:
        raise ValueError("seed, tasks and runs must be integers, with 1 to 100000 runs")
    if COVERAGE ** tasks >= 1 - CONFIDENCE:
        raise ValueError(f"{tasks} tasks cannot reach {CONFIDENCE:.0%} confidence at {COVERAGE:.0%} coverage")
    runner = contract.load(family)
    cou = contract.context_of_use(cou, needs_tolerance=True, needs_envelope=True)
    population = runner.population(cou["envelope"])
    if len(population) < tasks:
        raise ValueError(f"the envelope has {len(population)} cells; the design needs {tasks}")
    return {"version": 1, "families": [family], "origin": "simulation", "scope": "population",
            "qoi": contract.qoi(runner.QOI), "context_of_use": cou,
            "design": {"tasks": tasks, "runs": runs, "coverage": COVERAGE, "confidence": CONFIDENCE},
            "seed": seed, "runner": entry, "uqais_version": contract.__version__, "method": METHOD}


def validate(p):
    family = (p.get("families") or [None])[0]
    design = p.get("design") or {}
    expected = plan(family, p.get("context_of_use"), p.get("seed"), design.get("tasks"), design.get("runs"))
    if not contract.same_plan(p, expected):
        raise ValueError("unsupported population plan")


def draw(p, population):
    """The first `tasks` cells by SHA-256 of seed and cell id: uniform, without replacement, reproducible."""
    def key(cell):
        return hashlib.sha256(f"uqais-draw/{p['seed']}/{cell['id']}".encode()).hexdigest()

    return sorted(population, key=key)[:p["design"]["tasks"]]


def run(p):
    validate(p)
    contract.current(p)
    runner = contract.load(p["families"][0])
    lines = []
    for t, cell in enumerate(draw(p, runner.population(p["context_of_use"]["envelope"]))):
        for receipt in runner.run_task(p["seed"], cell, p["design"]["runs"]):
            lines.append(c.dump({"task": t, "cell": cell["id"], "native": receipt}))
    return "".join(line + "\n" for line in lines)


def q90(shares):
    """The smallest share s with at least 90% of cells at or below s."""
    ordered = sorted(shares)
    k = -(-len(ordered) * 9 // 10)
    return ordered[k - 1]


def replay(p, receipts):
    runner = contract.load(p["families"][0])
    population = runner.population(p["context_of_use"]["envelope"])
    drawn, runs = draw(p, population), p["design"]["runs"]
    rows = [json.loads(line) for line in receipts.splitlines()]
    if len(rows) != len(drawn) * runs:
        raise Check("completeness", f"{len(rows)} receipts for {len(drawn)} tasks × {runs} runs")
    counts = []
    for t, cell in enumerate(drawn):
        block = rows[t * runs:(t + 1) * runs]
        if any(r.get("task") != t or r.get("cell") != cell["id"] for r in block):
            raise Check("draw", f"task {t} is not the registered cell {cell['id']}")
        if [r["native"] for r in block] != runner.run_task(p["seed"], cell, runs):
            raise Check("re-derived receipts", f"cell {cell['id']} differs from its re-derived receipts")
        flagged = sum(runner.score(r["native"], cell) for r in block)
        counts.append({"cell": cell["id"], "bounds": {k: v for k, v in cell.items() if k != "id"},
                       "flagged": flagged, "runs": runs, "estimate": flagged / runs,
                       "known_share": runner.known_share(cell)})
    limit = upper_limit([x["flagged"] for x in counts], runs, COVERAGE, 1 - CONFIDENCE)
    tolerance = p["context_of_use"]["tolerance"]
    known = q90([runner.known_share(cell) for cell in population])
    return {"tasks": counts, "max_count": max(x["flagged"] for x in counts), "upper_limit": limit,
            "tolerance": tolerance, "cleared": limit <= tolerance, "population_cells": len(population),
            "known_q90": known, "known_within_tolerance": known <= tolerance, "limit_covers_known": limit >= known}


def report(p, result):
    cou, design = p["context_of_use"], p["design"]
    verdict = "**Cleared.**" if result["cleared"] else "**Not cleared.**"
    lines = ["# Does the evidence support this use across the declared envelope?", ""]
    lines += contract.describe(p["qoi"], cou, contract.pin_summary(p))
    lines += ["## Result", "",
              f"{verdict} With {design['confidence']:.0%} confidence, at least {design['coverage']:.0%} of the "
              f"envelope's cells have a flag share at or below **{contract.pct_up(result['upper_limit'])}**. "
              f"The owner's tolerance is {cou['tolerance']:.1%}. The limit is compared at full precision and "
              "shown rounded up.", "",
              *(["At least one drawn cell was flagged on every point, so the evidence gives no useful limit for "
                 "this context of use.", ""] if result["upper_limit"] == 1.0 else []),
              f"{design['tasks']} of {result['population_cells']} cells were drawn, each with {design['runs']} "
              f"seeded points. The worst cell had {result['max_count']} of {design['runs']} flagged.", "",
              f"Known answer: across all {result['population_cells']} cells, the true 90th-percentile flag share is "
              f"{result['known_q90']:.1%}, computed from the closure's declared range, not from the flags. "
              f"The limit {'covers' if result['limit_covers_known'] else 'does not cover'} it.", "",
              "## Drawn cells", "",
              "| Cell | Bounds | Flagged / runs | Estimate | Known share |", "|---|---|---:|---:|---:|"]
    for x in result["tasks"]:
        bounds = "; ".join(f"{k} {lo:g} to {hi:g}" for k, (lo, hi) in sorted(x["bounds"].items()) if k != "Pr")
        lines.append(f"| {x['cell']} | {bounds} | {x['flagged']} / {x['runs']} | {x['estimate']:.1%} | "
                     f"{x['known_share']:.1%} |")
    lines += ["", "The bound covers the cells of the envelope declared above, drawn uniformly. It says nothing about "
              "operating points outside the envelope or how often each point occurs in real use. A flag marks a "
              "prediction the closure's validated range does not support. It does not say the prediction is wrong.",
              "", f"Plan SHA-256: `{c.digest((c.dump(p) + chr(10)).encode())}`", "",
              "Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`."]
    return "\n".join(lines) + "\n"


def document(folder, p, timestamp):
    doc = c.document(folder, p, timestamp, files=FILES)
    doc["name"] = "Population evidence"
    return doc


def certify(p, receipts, key, folder):
    validate(p)
    contract.current(p)
    result = replay(p, receipts)
    c.write(folder/"plan.json", p)
    (folder/"receipts.jsonl").write_text(receipts)
    c.write(folder/"population-result.json", result)
    (folder/"report.md").write_text(report(p, result))
    file = folder/"uofa.jsonld"
    c.write(file, document(folder, p, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    c.sign_file(file, key)


def verify(folder, key):
    passed = []
    file = folder/"uofa.jsonld"
    signed = c.read(file)
    if signed.get("@context") != c.CONTEXT or not all(c.verify_file(file, key)):
        raise Check("issuer signature", "signature or document integrity failed for this key")
    passed.append("issuer signature")
    p = c.read(folder/"plan.json")
    try:
        validate(p)
    except (ValueError, KeyError, TypeError) as exc:
        raise Check("plan, context of use and runner pin", str(exc)) from exc
    passed.append("plan, context of use and runner pin")
    expected = document(folder, p, signed["generatedAtTime"])
    signature_fields = {"hash", "signature", "canonicalizationAlg", "signatureAlg"}
    if ({k: v for k, v in signed.items() if k not in signature_fields} != expected
            or signed.get("canonicalizationAlg") != "json-sortkeys/v1" or signed.get("signatureAlg") != "ed25519"):
        raise Check("evidence digests", "a bundled file, the plan or the context of use differs from what was signed")
    passed.append("evidence digests")
    result = replay(p, (folder/"receipts.jsonl").read_text())
    passed.append("draw and re-derived receipts (artifact pins)")
    if not c.same_numbers(c.read(folder/"population-result.json"), result):
        raise Check("bound", "recomputed counts or limit differ from the bundled result")
    passed.append("counts and bound")
    if (folder/"report.md").read_text() != report(p, result):
        raise Check("report", "the report differs from one regenerated from the receipts")
    passed.append("report")
    return passed
