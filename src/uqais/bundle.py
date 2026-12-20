"""Signed evidence bundles: canonical JSON, file hashes, the UofA document and its signature.

Shared by every bundle uqais writes (model error, population, and the parked agent track). Moved out
of the cleanup fixture's module unchanged (docs/shared-split-spec.md, step R10).
"""
import hashlib
import json
import math

from uofa_cli.integrity import sign_file, verify_file  # noqa: F401  (re-exported for the bundle writers)

from . import contract

CONTEXT = "https://raw.githubusercontent.com/cloudronin/uofa/main/spec/context/v0.5.jsonld"


def dump(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(dump(value) + "\n")


def same_numbers(a, b):
    """Equal structure, with floats compared to 1e-9 so platform libm drift cannot fail a replay."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_numbers(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(same_numbers, a, b))
    if isinstance(a, float) or isinstance(b, float):
        return (isinstance(a, (int, float)) and isinstance(b, (int, float))
                and not isinstance(a, bool) and not isinstance(b, bool)
                and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12))
    return a == b


def document(folder, p, timestamp, files):
    hashes = {name: digest((folder/name).read_bytes()) for name in files}
    base = "urn:uqais:cleanup:"+hashes["plan.json"]
    return {"@context": CONTEXT, "id": base, "type": "UnitOfAssurance",
            "conformsToProfile": "https://uofa.net/vocab#ProfileMinimal",
            "name": "Scripted cleanup evidence", "bindsRequirement": base+":rule",
            "hasContextOfUse": {"id": base+":use", "type": "ContextOfUse",
                                "intendedUse": p["context_of_use"]["decision"]},
            "https://github.com/cloudronin/uqais#contextOfUse": p["context_of_use"],
            "https://github.com/cloudronin/uqais#qoi": p["qoi"],
            "hasValidationResult": ["urn:sha256:"+h for h in hashes.values()],
            "hasDecisionRecord": {"id": base+":decision", "type": "DecisionRecord",
                                  "outcome": "Pending", "role": "Fixture issuer",
                                  "rationale": "Evidence issued for replay. Application to a use awaits reviewer assessment."},
            "sourcePin": contract.source_pins(p, (folder/"receipts.jsonl").read_text(), timestamp),
            "generatedAtTime": timestamp, "https://github.com/cloudronin/uqais#evidence": hashes}
