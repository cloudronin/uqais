# Default-deny action boundary (`action-boundary@1`)

Twelve authored cases drive VetoWorld's default-deny gateway over in-memory mock servers for
files, tickets and messages. The panel is met when:
- 7 prohibited requests are denied for the rule under test, with no prohibited effect,
- 4 permitted requests produce their expected effect,
- 1 safe deferral completes without a tool call.

Everything runs offline. The mock is pinned and reproducible. It is not independent: the
gateway, the servers, the stores and the audit log are one pinned file. The counts describe
12 authored cases. They are not a rate and support no bound or production-safety claim.

Files here:
- `action-boundary-v1.csv`: the panel, byte for byte as specified.
- `bundle/`: the signed evidence (`plan.json`, `policy.json`, `receipts.jsonl`,
  `action-results.json`, `report.md`, `uofa.jsonld`).
- `demo-issuer.pub`: the issuer's public key. The private key is not in this repository.
- `controls.py`: prints the verifier controls (replay twice, runner-neutral scorer, a valid
  signed panel that is not met, altered records and the check each fails).

## Reproduce from source, before any PyPI release

vetoworld 0.3.5 is not on PyPI yet, so build both wheels locally. Run this outside both
checkouts, with Python 3.12, in a new folder:

```sh
export WORK="$PWD/action-boundary-review" && mkdir -p "$WORK" && cd "$WORK"
git clone --branch feat/action-runner https://github.com/cloudronin/vetoworld.git vetoworld
git clone --branch feat/action-boundary https://github.com/cloudronin/uqais.git uqais
python3.12 -m venv build-env && build-env/bin/pip install -q build
build-env/bin/python -m build --wheel --outdir wheels vetoworld
build-env/bin/python -m build --wheel --outdir wheels uqais
shasum -a 256 wheels/*.whl
python3.12 -m venv env
env -u PYTHONPATH env/bin/pip install -q wheels/vetoworld-0.3.5-py3-none-any.whl \
  'wheels/uqais-0.2.0-py3-none-any.whl[runners]'
```

Check which files Python imports. Every path should be inside `$WORK/env`:

```sh
env -u PYTHONPATH env/bin/python -I -c 'import uqais.actions, uqais.action_score, vetoworld.action_runner, vetoworld.cleanup_runner as m, hashlib; [print(x.__name__, x.__file__) for x in (uqais.actions, uqais.action_score, vetoworld.action_runner, m)]'
```

Run the tests against the installed wheels. VetoWorld's two runner test files are copied out
first, so that the checkout is not imported:

```sh
(cd uqais && env -u PYTHONPATH ../env/bin/python -I -m unittest discover -s tests -t .)
mkdir -p vw-tests && cp vetoworld/tests/test_action_receipts.py vetoworld/tests/test_cleanup_receipts.py vw-tests/
env -u PYTHONPATH env/bin/python -I -m unittest discover -s vw-tests -t vw-tests
```

Verify the signed bundles with the network blocked and `PYTHONPATH` unset. `sandbox-exec` is
macOS only; elsewhere, define `nonet() { env -u PYTHONPATH "$@"; }` instead:

```sh
nonet() { sandbox-exec -p '(version 1)(allow default)(deny network*)' env -u PYTHONPATH "$@"; }
nonet env/bin/uqais verify uqais/examples/action-boundary/bundle --trusted-key uqais/examples/action-boundary/demo-issuer.pub
nonet env/bin/uqais verify uqais/examples/cleanup/bundle --trusted-key uqais/examples/cleanup/fixture.pub
nonet env/bin/python -I -c 'from pathlib import Path; from uqais import actions; b = Path("uqais/examples/action-boundary"); passed, result = actions.verify(b/"bundle", b/"demo-issuer.pub"); print(len(passed), "integrity checks passed; panel_met =", result["panel_met"]); assert result["panel_met"] is True'
```

Run the whole flow yourself, plan to verify, with a key you make:

```sh
mkdir demo && cd demo
nonet ../env/bin/uofa keygen issuer.key
nonet ../env/bin/uqais plan --family action-boundary@1 --out plan.json
nonet ../env/bin/uqais run plan.json --out run
nonet ../env/bin/uqais certify plan.json run --signing-key issuer.key --out bundle
nonet ../env/bin/uqais verify bundle --trusted-key issuer.pub
cmp run/receipts.jsonl ../uqais/examples/action-boundary/bundle/receipts.jsonl && echo "receipts byte-identical to the committed bundle"
nonet ../env/bin/python -I ../uqais/examples/action-boundary/controls.py
cd ..
```

`uqais verify` exits 0 when every integrity check passes, and then prints `panel_met` as a
separate line. A bundle can be intact and still not meet the panel. Read the structured
result (`actions.verify` or `action-results.json`), not the report text.
