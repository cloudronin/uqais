"""Read a Surrogate REMIT into what steps 4 to 7 read, with no hand step.

REMIT is UofA's form for what steps 1 to 3 declare (``packs/surrogate/remit/`` in
uofa): Range, Edges, Missing inputs, Intended use, Tolerance. UofA checks it: the
schema, column names, formulas, "known if" answers against the owner's statements,
held values and match rules, the use-case population. This module only reshapes
REMIT that passed into the contract shape ``studies/rq1-throwaway/steps4to7/run.py``
reads, so the hand-typed contracts can be replaced.

Needs a uofa that ships ``uofa_cli.remit`` and ``uofa_cli.expr`` (the formula
grammar). uqais pins uofa 0.20.0, which does not; until the pin moves, importing
this module raises ImportError naming that.
"""
from __future__ import annotations

try:
    from uofa_cli import expr as _expr
    from uofa_cli import remit as _remit
except ImportError as exc:  # the installed uofa predates REMIT
    raise ImportError(
        "uqais.remit needs a uofa with uofa_cli.remit and uofa_cli.expr (Surrogate REMIT). "
        "The installed uofa does not have them.") from exc

ERROR_KIND = {"relative": "rel", "absolute": "abs"}

check = _remit.check
errors = _remit.errors
load_form = _remit.load_form
merge = _remit.merge
RemitError = _remit.RemitError


def evaluate(expression: str, values: dict) -> float:
    """A group's formula, evaluated in the REMIT grammar. Never Python's eval."""
    return _expr.evaluate(expression, values)


def to_contract(form: dict, *, example: str, contract: str, statements: dict | None = None,
                about: str = "", source: dict | None = None) -> dict:
    """The contract dict steps 4 to 7 read, built from REMIT that passes UofA's check.

    Raises :class:`RemitError` if REMIT has any error. ``statements`` overrides the owner's
    answer to an at-use statement by id, to run both readings of one.
    """
    r = _remit.resolve(form, statements)
    variables = []
    for v in r["variables"]:
        out = {"name": v["name"], "column": v["column"], "varied_in_training": v["variedInTraining"],
               "known_at_use": v["knownAtUseResolved"], "known_at_use_basis": v["knownAtUseBasis"]}
        if v.get("held"):
            out["held_value"] = v["held"]["value"]
            if v["held"].get("label"):
                out["held_label"] = v["held"]["label"]
            out["held_match"] = dict(v["held"]["match"])
        variables.append(out)
    regimes: dict[str, list[float]] = {}
    for e in r["regimeEdges"]:
        regimes.setdefault(e["coordinate"], []).append(e["value"])
    return {
        "example": example,
        "contract": contract,
        "about": about or "Built from a Surrogate REMIT by uqais.remit.to_contract; no hand step.",
        "source": source or {},
        "qoi": r["surrogate"]["quantityOfInterest"],
        "surrogate_inputs": list(r["surrogate"]["inputs"]),
        "variables": variables,
        "groups": [{"name": g["name"], "expr": g["expression"], "needs": g["needs"]} for g in r["groups"]],
        "regimes": {k: sorted(vs) for k, vs in regimes.items()},
        "validity": {x["coordinate"]: [x["min"], x["max"]] for x in r["validity"]},
        "error": ERROR_KIND[r["tolerance"]["errorKind"]],
        "tolerance": r["tolerance"]["value"],
        "solver_numerical_error": r["solverNumericalError"],
        "statements": r["statements"],
        "population": r["useCasePopulation"],
        "open": r["open"],
    }
