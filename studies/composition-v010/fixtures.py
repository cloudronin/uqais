"""Only synthetic, scoped test approvals. Never retain a private key."""
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli.integrity import generate_keypair, sign_file
from uofa_cli.sign_roles import sign_decision_records
from uofa_cli.interrogate.signing import fingerprint_from_private_key
from uqais import bundle, compose as c


def example(root, key, pub, probability=False, multiple=False):
    root.mkdir(exist_ok=True)
    folder = root/"upstream"
    folder.mkdir(exist_ok=True)
    n = 10 if probability else 1
    atoms = [f"u{i}" for i in range(n)]
    states = {"base": atoms}
    if multiple:
        states["offset"] = atoms
    scope = dict(owner="fixture decision owner", use="synthetic demonstration only",
                 reference="toy discretization", revision="1", solver="exact addition",
                 fidelity="toy coarse", predictor="X(i)=(300+i+offset)/1000",
                 preprocessing="atom index, offset=20 for offset state else 0",
                 quantity="Cd", units="1", normalization="synthetic unit area",
                 population="finite uniform atoms conditional on state", geometry="toy body",
                 domain="listed atoms only", states=states, synthetic=True, law="exact-equiprobable")
    reviewer, reviewer_pub = generate_keypair(key.with_name(root.name+"-reviewer.key"))
    (folder/"reviewer.pub").write_bytes(reviewer_pub.read_bytes())
    claim = dict(scope=scope, version=c.VERSION, reviewer=fingerprint_from_private_key(reviewer),
                 basis="exact enumeration of synthetic increments only", decision="adequate",
                 issued="2026-01-01T00:00:00Z", expires="2036-01-01T00:00:00Z")
    outputs = {s:{a:f"0.{300+i+(20 if s=='offset' else 0)}" for i,a in enumerate(atoms)}
               for s in states}
    p = dict(includes=["input"], outputs=outputs)
    bundle.write(folder/"claim.json", claim)
    bundle.write(folder/"propagation.json", p)
    for j, (name, link) in enumerate(c.LINKS.items()):
        radius = ["0.008","0.003","0.010"][j]
        row = dict(radius=radius, kind="probability" if probability else "hard",
                   miss="0.10" if probability else "0", alpha="0.05" if probability else "0")
        record = dict(link=link, measure="absolute-radius", includes=[name], complete=True,
                      by_state={s:row for s in states})
        bundle.write(folder/(name+".json"), record)
        exception = f" except +0.100 on u{j}" if probability else ""
        (folder/(name+".txt")).write_text(
            f"Synthetic {name} evidence only. {link} right minus left = +{radius}{exception}. "
            f"All {n} atoms enumerated per state. No real validation.\n")
    request = dict(version=c.VERSION, scope=scope, propagation=p,
                   surrogate=bundle.read(folder/"surrogate.json"), tolerance="0.008", content="0.9")
    bundle.write(root/"request.json", request)
    (root/"test.pub").write_bytes(pub.read_bytes())
    seal(root, key)


def seal(root, key):
    folder = root/"upstream"
    claim = bundle.read(folder/"claim.json")
    hashes = {name:bundle.digest((folder/name).read_bytes()) for name in c.FILES}
    doc = c.document(claim, hashes)
    sign_decision_records(doc, key.with_name(root.name+"-reviewer.key"), "reviewer", now=claim["issued"])
    bundle.write(folder/"uofa.jsonld", doc)
    sign_file(folder/"uofa.jsonld", key)
    request = bundle.read(root/"request.json")
    bundle.write(root/"policy.json", dict(review=claim, adequate=True, manifest=hashes,
                 request_sha256=bundle.digest(bundle.dump(request).encode()),
                 key_sha256=bundle.digest((root/"test.pub").read_bytes())))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        key, pub = generate_keypair(Path(tmp)/"synthetic.key")
        for case in ("fixed", "adverse"):
            example(Path(case), key, pub, case=="adverse")
