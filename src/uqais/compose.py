"""Opt-in research Step 7. Exact finite responses, never production authority."""
import argparse
import json
import re
from datetime import datetime, timezone
from fractions import Fraction as Q
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import jsonschema
import uofa_cli
from uofa_cli.integrity import INTEGRITY_FIELDS, verify_file
from uofa_cli.interrogate.signing import fingerprint_from_public_key, verify_decision

from . import assess, bundle

CONTEXT = bundle.CONTEXT.replace("v0.5", "v0.10")
SPEC = Path(uofa_cli.__file__).parent/"_data/repo/spec"
VERSION = "uqais-total/0.10"
LINKS = {"surrogate": "X-R", "numerical": "R-M", "model": "M-Y"}
FILES = ("claim.json", "propagation.json", *(k+".json" for k in LINKS),
         *(k+".txt" for k in LINKS))
EVIDENCE = "https://github.com/cloudronin/uqais#evidence"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, names, where):
    require(isinstance(obj, dict) and set(obj) == set(names), f"{where}: missing or unexpected fields")


def pairs(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate JSON key")
    return result


def read(raw):
    return json.loads(raw.decode("utf8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: require(False, "nonfinite value"))


def number(value):
    require(isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,30})?", value),
            "expected exact decimal string")
    return Q(value)


def stamp(s):
    require(isinstance(s, str) and s.endswith("Z"), "expected UTC timestamp")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def text(s):
    return isinstance(s, str) and s.strip().lower() not in {"", "unknown", "missing", "none", "unassessed"}


def document(claim, manifest):
    base = "urn:uqais:total:" + manifest["claim.json"]
    return {"@context": CONTEXT, "id": base, "type": "UnitOfAssurance",
            "conformsToProfile": "https://uofa.net/vocab#ProfileMinimal",
            "name": "Conditional VV&UQ evidence for research",
            "bindsRequirement": base+":scope",
            "hasContextOfUse": {"id": base+":use", "type": "ContextOfUse",
                                "intendedUse": claim["scope"]["use"]},
            "hasDecisionRecord": {"id": base+":decision", "type": "DecisionRecord",
                                  "actor": claim["reviewer"], "role": "reviewer",
                                  "decidedAt": claim["issued"], "decisionProvenance": "asserted", "outcome": "Accepted",
                                  "rationale": claim["basis"]},
            "hasValidationResult": ["urn:sha256:"+manifest[k] for k in FILES],
            "generatedAtTime": claim["issued"], EVIDENCE: manifest}


def term(record, name, states):
    fields(record, ["link", "measure", "includes", "complete", "by_state"], name)
    require(record["link"] == LINKS[name] and record["measure"] == "absolute-radius",
            f"{name}: unsupported measure or link")
    require(record["includes"] == [name], f"{name}: overlapping or embedded terms")
    require(record["complete"] is True, f"{name}: incomplete reference or evidence")
    fields(record["by_state"], states, name)
    out = {}
    for key, row in record["by_state"].items():
        fields(row, ["kind", "radius", "miss", "alpha"], name)
        d, e, a = (number(row[k]) for k in ("radius", "miss", "alpha"))
        require(d >= 0 and 0 <= e < 1 and 0 <= a < 1, f"{name}: invalid budget")
        require((row["kind"] == "hard" and e == a == 0) or
                (row["kind"] == "probability" and e > 0), f"{name}: unsupported assurance")
        out[key] = d, e, a
    return out


def finite(request):
    fields(request, ["version", "scope", "propagation", "surrogate", "tolerance", "content"], "request")
    require(request["version"] == VERSION, "unsupported request version")
    scope = request["scope"]
    strings = "owner use reference revision solver fidelity predictor preprocessing quantity units normalization population geometry domain".split()
    fields(scope, strings+["states", "synthetic", "law"], "scope")
    for k in strings:
        require(text(scope[k]), f"unknown {k}")
    require(type(scope["synthetic"]) is bool and scope["law"] == "exact-equiprobable",
            "unsupported population")
    states = scope["states"]
    require(isinstance(states, dict) and states and all(text(k) for k in states), "empty state set")
    p = request["propagation"]
    fields(p, ["includes", "outputs"], "response")
    require(p["includes"] == ["input"], "response already includes discrepancy or lacks input")
    fields(p["outputs"], states, "conditional outputs")
    laws = {}
    for k, atoms in states.items():
        require(isinstance(atoms, list) and atoms and all(text(i) for i in atoms)
                and len(set(atoms)) == len(atoms), "invalid exhaustive input atoms")
        fields(p["outputs"][k], atoms, "frozen predictor outputs")
        laws[k] = [number(p["outputs"][k][i]) for i in atoms]
    terms = term(request["surrogate"], "surrogate", states)
    tol, content = number(request["tolerance"]), number(request["content"])
    require(tol >= 0 and 0 < content <= 1, "invalid risk setting")
    confidence = 1-sum(a for _, _, a in terms.values())
    require(confidence > 0, "surrogate confidence exhausted")
    lower = min(1-e if d <= tol else 0 for d, e, _ in terms.values())
    relative = dict(basis="conditional on supplied research contract", status="supported" if lower >= content else "insufficient",
                    lower=str(lower), upper="1", confidence=str(confidence),
                    measure="absolute discrepancy at declared tolerance", owner=scope["owner"])
    return relative, laws


def upstream(folder, key, policy, request, now, hashes):
    require(folder is not None, "missing upstream UoFA")
    require(version("uofa") == "0.22.0", "unsupported UoFA version")
    assess.checked(SPEC/"context/v0.10.jsonld",
                   "27e557a10d291453fafd5aa0262450cc4d589ccf96aa5f12731a54dc16d77112")
    require(key is not None and policy is not None, "missing external trust policy or key")

    def fetch(path):
        try:
            data = path.read_bytes()
        except OSError as error:
            raise ValueError(f"missing or unreadable {path.name}") from error
        if path.parent == folder and path.name in (*FILES, "uofa.jsonld"):
            hashes[path.name] = bundle.digest(data)
        return data

    policy_raw, public = fetch(policy), fetch(key)
    hashes["trust_policy"], hashes["trusted_key"] = map(bundle.digest, (policy_raw, public))
    policy = read(policy_raw)
    fields(policy, ["review", "manifest", "key_sha256", "adequate", "request_sha256"], "owner policy")
    require(policy["request_sha256"] == hashes["request"], "unapproved request")
    require(policy["adequate"] is True, "owner has not accepted adequacy")
    require(policy["key_sha256"] == bundle.digest(public), "untrusted issuer key")
    reviewer = fetch(folder/"reviewer.pub")
    hashes["reviewer_key"] = bundle.digest(reviewer)
    raw = fetch(folder/"uofa.jsonld")
    doc = read(raw)
    require(doc.get("@context") == CONTEXT, "unsupported UoFA context")
    require(doc.get("signature"), "missing signature")
    require(doc.get("signatureAlg") == "ed25519" and doc.get("canonicalizationAlg") == "json-sortkeys/v1"
            and re.fullmatch("ed25519:[a-f0-9]{128}", doc["signature"])
            and re.fullmatch("sha256:[a-f0-9]{64}", doc.get("hash", "")), "unknown integrity format")
    # Verify precisely the bytes used below, even if source files change during replay.
    with TemporaryDirectory() as tmp:
        path, pub = Path(tmp)/"uofa.jsonld", Path(tmp)/"key.pub"
        path.write_bytes(raw)
        pub.write_bytes(public)
        require(all(verify_file(path, pub)), "signature or document hash mismatch")
        actor = Path(tmp)/"reviewer.pub"
        actor.write_bytes(reviewer)
        identity = fingerprint_from_public_key(actor)
        require(identity != fingerprint_from_public_key(pub), "distinct issuer and reviewer required")
        require(verify_decision(doc, actor)[0], "invalid reviewer signature")
    schema = assess.checked(SPEC/"schemas/v0.5.json",
                            "6ca95101e5de9410b29a1873d0431b60bf2095a3abb55d78de61d8b16db63b5e")
    jsonschema.validate(doc, read(schema))
    files = {k: fetch(folder/k) for k in FILES}
    manifest = {k: bundle.digest(v) for k, v in files.items()}
    for k in FILES:
        require(manifest[k] == doc[EVIDENCE].get(k), "evidence digest mismatch "+k)
    require(manifest == policy["manifest"], "unapproved evidence manifest")
    claim = read(files["claim.json"])
    fields(claim, ["version", "scope", "issued", "expires", "reviewer", "basis", "decision"], "claim")
    require(bundle.dump(claim) == bundle.dump(policy["review"]) and claim["decision"] == "adequate"
            and text(claim["reviewer"]) and text(claim["basis"]), "review not authorized")
    require(claim["version"] == VERSION, "unsupported claim version")
    require(stamp(claim["issued"]) <= now < stamp(claim["expires"]), "expired or not yet valid")
    require(bundle.dump(claim["scope"]) == bundle.dump(request["scope"]), "scope mismatch")
    expected = document(claim, manifest)
    node = doc["hasDecisionRecord"]["hasDecisionSignature"]
    fields(node, ["signerIdentity", "signatureRole", "signedAt", "signatureAlgorithm",
                  "signatureValue", "measurementHash", "type"], "reviewer signature")
    require(identity == claim["reviewer"] == node["signerIdentity"]
            and node["signatureRole"] == "reviewer" and node["signatureAlgorithm"] == "ed25519"
            and node["signedAt"] == claim["issued"] and node["measurementHash"]
            and re.fullmatch("ed25519:[a-f0-9]{128}", node["signatureValue"])
            and node["type"] == "DecisionSignature", "reviewer identity or decision metadata")
    expected["hasDecisionRecord"]["hasDecisionSignature"] = node
    require({k:v for k,v in doc.items() if k not in INTEGRITY_FIELDS} == expected,
            "UoFA decision or profile mismatch")
    for name in ("propagation", "surrogate"):
        require(bundle.dump(read(files[name+".json"])) == bundle.dump(request[name]), name+" mismatch")
    require(len({manifest[name+".txt"] for name in LINKS}) == len(LINKS),
            "duplicate source artifact across terms")
    for name in LINKS:
        require(text(files[name+".txt"].decode("utf8")), name+" provenance absent")
    return {k: term(read(files[k+".json"]), k, request["scope"]["states"]) for k in LINKS}


def transfer(laws, links):
    """Exact right-continuous step bounds with unknown residual tail mass."""
    from bisect import bisect_right
    confidence = 1-sum(a for link in links.values() for _, _, a in link.values())
    require(confidence > 0, "joint confidence exhausted")
    budgets, jumps, ordered = {}, set(), {}
    for state, values in laws.items():
        d = sum(link[state][0] for link in links.values())
        e = sum(link[state][1] for link in links.values())
        require(e < 1, "joint content exhausted")
        budgets[state] = d, e
        ordered[state] = sorted(values)
        jumps.update(x+shift for x in values for shift in (-d, d))

    def band(t, state):
        d, e = budgets[state]
        xs = ordered[state]
        if t is None:
            return Q(0), e
        return (max(0, Q(bisect_right(xs, t-d), len(xs))-e),
                min(1, Q(bisect_right(xs, t+d), len(xs))+e))

    rows = []
    for t in [None]+sorted(jumps):
        bands = {s: band(t, s) for s in laws}
        rows.append(dict(t=None if t is None else str(t),
                         lower=str(min(x for x, _ in bands.values())),
                         upper=str(max(y for _, y in bands.values())),
                         conditional={s: list(map(str, v)) for s, v in bands.items()}))
    components = {k: {s: dict(radius=str(d), miss=str(e), alpha=str(a))
                      for s, (d, e, a) in part.items()} for k, part in links.items()}
    return dict(status="assessed", components=components, criterion="not_declared", confidence=str(confidence),
                budgets={s: dict(radius=str(d), miss=str(e), content=str(1-e))
                         for s, (d, e) in budgets.items()}, cdf=rows)


def compose(request, root, *, folder=None, key=None, policy=None, now=None):
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    hashes = {"request": bundle.digest(bundle.dump(request).encode()),
              "implementation": bundle.digest(Path(__file__).read_bytes())}
    receipt = dict(version=VERSION, operational_authorization=False, research_only=True,
                   method="finite transfer / union bounds", hashes=hashes,
                   checked_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    reason = "missing upstream UoFA"
    if isinstance(request, dict) and "binding" in request:
        hashes["v1_reader"] = bundle.digest(Path(assess.__file__).read_bytes())
        try:
            receipt["relative"] = assess.assess(assess.Request.parse(request), root)
        except (TypeError, KeyError, ValueError):
            receipt["relative"] = dict(status="invalid request", selection="defer")
        if folder is not None:
            reason = "assessment/1 has no registered exact response propagation"
    else:
        try:
            relative, laws = finite(request)
            receipt.update(relative=relative, scope=request["scope"],
                           surrogate_response=transfer(laws, {}))
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            receipt["relative"] = dict(status="invalid request")
            reason = str(error)
        else:
            try:
                links = upstream(folder, key, policy, request, now, hashes)
                receipt["physical"] = transfer(laws, links)
                return receipt
            except Exception as error:
                # Third-party verification and decoding failures cannot grant authority.
                reason = f"{type(error).__name__}: {error}"
    receipt["physical"] = dict(status="not_assessed", reason=reason)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--trusted-key", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--verify", type=Path, help="recompute unsigned receipt against trusted inputs")
    args = parser.parse_args()
    request = read(args.request.read_bytes())
    previous = read(args.verify.read_bytes()) if args.verify else None
    now = datetime.now(timezone.utc)
    if args.verify:
        checked = stamp(previous["checked_at"])
        require(checked <= now, "future receipt")
        require(previous["hashes"]["request"] == bundle.digest(bundle.dump(request).encode()),
                "wrong request")
    result = compose(request, args.root, folder=args.upstream, key=args.trusted_key,
                     policy=args.policy, now=now)
    if args.verify:
        original = compose(request, args.root, folder=args.upstream, key=args.trusted_key,
                           policy=args.policy, now=checked)
        result["checked_at"] = previous["checked_at"]
        if bundle.dump(previous) != bundle.dump(result) or bundle.dump(original) != bundle.dump(result):
            parser.error("receipt mismatch or evidence no longer valid")
    print(bundle.dump(result))


if __name__ == "__main__":
    main()
