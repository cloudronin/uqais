"""Sign the draft-send evidence as uqais-dag@1 bundles, from the native files already in this repository.

Run from the repository root, with the issuer's private key (never committed):

    python examples/draft-send/parity/sign_generic_bundles.py ~/Dropbox/Praxis/keys/uqais-draft-send-dag-demo.key

Each bundle is made by ``uqais dag sign`` semantics (``uqais.dag.sign``): the native files the mapping selects are
copied byte for byte. The limited views withhold whole sources or a whole journal, declared before signing:

- ``outbox-unavailable`` and ``approvals-unavailable`` are the #21 ``normal`` export without one source (#21's
  views F and I also dropped other cases' lines; a uqais-dag@1 view may not).
- ``retry-no-order`` is the 90a46c4 no-order export, whose records already carry no app sequence numbers.
"""
import shutil
import sys
import tempfile
from pathlib import Path

from uqais import dag

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
RULES = DEMO/"rules"
OUT = DEMO/"generic-bundles"
NONE = {"sources": {}, "journals": {}}
BUNDLES = {
    "normal": (DEMO/"bundles"/"normal", NONE),
    "bad-policy": (DEMO/"bundles"/"bad-policy", NONE),
    "outbox-unavailable": (DEMO/"bundles"/"normal", {"sources": {
        "outbox": "withheld from this export before signing: the outbox journal (app/outbox.jsonl), as in #21's "
                  "view F"}, "journals": {}}),
    "approvals-unavailable": (DEMO/"bundles"/"normal", {"sources": {
        "approvals": "withheld from this export before signing: the approval store journal (app/approvals.jsonl), "
                     "as in #21's view I"}, "journals": {}}),
    "retry": (DEMO/"dag-bundles"/"retry", NONE),
    "retry-no-order": (DEMO/"dag-bundles"/"retry-no-order", {"sources": {}, "journals": {
        "app": "withheld from this export before signing: no app record carries its sequence number (the no-order "
               "view); clock readings are cut to the minute"}}),
    "commit-before-permit": (DEMO/"dag-bundles"/"commit-before-permit", NONE),
}


def main(key):
    rule = (RULES/"draft-send-order-v2.json").read_bytes()
    mapping = (RULES/"draft-send-mapping-v2.json").read_bytes()
    OUT.mkdir(exist_ok=True)
    for name, (export, withheld) in BUNDLES.items():
        target = OUT/name
        if target.exists():
            shutil.rmtree(target)
        with tempfile.TemporaryDirectory() as scratch:
            built = Path(scratch)/name
            built.mkdir()
            dag.sign(export, rule, mapping, key, built, withheld)
            shutil.copytree(built, target)
        print(name, dag.sha((target/"uofa.jsonld").read_bytes()))


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
