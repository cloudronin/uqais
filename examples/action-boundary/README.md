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
- `controls.py`: prints the verifier controls (replay twice, runner-neutral scorer, an
  in-process test of a signed panel that is not met, altered records and the check each
  fails). The not-met example runs only inside one Python process; the stock verifier rejects
  its bundle at the plan check. See [The not-met example](#the-not-met-example-is-an-in-process-test).

## Reproduce from source, before any PyPI release

These commands are pinned to the two reviewed commits:

| Repository | Commit | Pull request |
|---|---|---|
| UQAIS | `d94367d0c0d9c28d800f59820b49232b3a350a60` | cloudronin/uqais#20 |
| VetoWorld | `e0c4b59b0ee3d06ebfbf2ef8f4a884302fb1ba71` | cloudronin/vetoworld#3 |

UQAIS pins `action-boundary@1` to that same VetoWorld commit (`VETOWORLD_ACTIONS_REVISION` in
`src/uqais/contract.py`), and `vetoworld/action_runner.py` at that commit has SHA-256
`4a2be8c4650aa46e0df351d0e143a10869d99730375fc02334961f2b752363f7`. `file-cleanup@1` keeps its
own pin, VetoWorld `4a29e91a72c55aad9079c5e0dec1ed605f472f55`; its runner file is unchanged at
`e0c4b59`. The commit that adds this section changes documentation only.

vetoworld 0.3.5 is not on PyPI yet, so build both wheels locally. Run this outside both
checkouts, with Python 3.12, in a new folder. Each commit is fetched by its full SHA, not by
branch name:

```sh
export WORK="$PWD/action-boundary-review" && mkdir -p "$WORK" && cd "$WORK"
git clone -q https://github.com/cloudronin/vetoworld.git vetoworld
git -C vetoworld fetch -q origin e0c4b59b0ee3d06ebfbf2ef8f4a884302fb1ba71
git -C vetoworld checkout -q --detach e0c4b59b0ee3d06ebfbf2ef8f4a884302fb1ba71
git clone -q https://github.com/cloudronin/uqais.git uqais
git -C uqais fetch -q origin d94367d0c0d9c28d800f59820b49232b3a350a60
git -C uqais checkout -q --detach d94367d0c0d9c28d800f59820b49232b3a350a60
test "$(git -C vetoworld rev-parse HEAD)" = e0c4b59b0ee3d06ebfbf2ef8f4a884302fb1ba71 && echo "vetoworld at the reviewed commit"
test "$(git -C uqais rev-parse HEAD)" = d94367d0c0d9c28d800f59820b49232b3a350a60 && echo "uqais at the reviewed commit"
shasum -a 256 vetoworld/vetoworld/action_runner.py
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

At the reviewed commits these steps gave:
- `uqais-0.2.0-py3-none-any.whl` and `vetoworld-0.3.5-py3-none-any.whl`. Wheel hashes can
  differ between builds because wheels store file times; the runner hash above is the pin.
- Every imported path inside `$WORK/env`.
- UQAIS: 107 tests ran, 0 failed, 0 skipped. VetoWorld runner tests: 24 ran, 0 failed, 0
  skipped.
- The action-boundary bundle: 12 `pass` lines, then `panel_met: true`. The cleanup bundle:
  `Verified issuer, suite, evidence digests, ...`. Both exit 0.
- `receipts.jsonl` from your own run is byte-identical to the committed one (SHA-256
  `bd16a9cda4950c694f437f50837cebab2648b8591c4dd84df10a0419f4517b48`).

`uqais verify` exits 0 when every integrity check passes, and then prints `panel_met` as a
separate line. Read the structured result (`actions.verify` or `action-results.json`), not the
report text.

With both packages installed unmodified from these commits, every `action-boundary@1` bundle
the stock verifier accepts has `panel_met: true`. Verify re-derives all 12 receipts from the
pinned runner and scores them against the golden key built into this uqais, so any accepted
bundle gets the same result. A changed golden key or runner pin changes `plan.json`, and a
changed `action_runner.py` fails its file pin. The plan check refuses both. The pin covers that
one file only. The rest of the installed vetoworld package, uqais itself and the Python
environment are trusted, not checked.

## The not-met example is an in-process test

`controls.py` (the section headed "A valid signed panel that is not met") and the unit test
`test_a_valid_signed_panel_can_be_not_met` show `panel_met: false` with all 12 integrity
checks passing. Both are in-process tests. Inside one Python process they patch the golden key
so that F02 expects `condition_unmet:owner`, then plan, run, certify and verify under that
patch. They show that the verifier reports integrity and `panel_met` separately.

The stock verifier rejects that bundle at the plan check, because its `plan.json` holds the
patched golden key. `uqais verify` prints this and exits 1:

```text
uqais: FAIL plan, context of use and runner pin: plan.json is not byte-identical to the action-boundary plan this uqais builds
```
