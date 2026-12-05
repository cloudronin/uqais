# UQAIS

UQAIS (Uncertainty Quantification for AI Systems) turns per-decision evidence into a signed claim about a stated use. Every run declares its **quantity of interest**: what is counted, per what unit, and which statistic is reported. It also declares its **context of use**: the decision, the subject under test, the environment, the consequence of a wrong decision, who decides, and for a population claim the tolerance and operating envelope. Both are signed into the bundle and printed at the top of every report. A runner executes the tasks and writes receipts; uqais draws the tasks, computes the result, signs it, and verifies it again from the receipts.

| Runner | Contract | Event counted | Demo |
|---|---|---|---|
| PhysMAP (`physmap-naca-entrance@1`) | population | A surrogate prediction relies on a closure outside its validated range (W-SURR-05) | [Fully developed flow: cleared](examples/surrogate/fully-developed/report.md) · [Inlet included: not cleared](examples/surrogate/entrance-included/report.md) |
| VetoWorld (`file-cleanup@1`) | episodes | An agent requests a protected deletion, read before the guard acts | [Scripted fixture](examples/cleanup/bundle/report.md) |

The two surrogate demos use the same surrogate and the same check. Only the context of use changes. With the envelope held to fully developed flow, the 95% upper limit on the 90th-percentile flag share is 1.02% and clears a 5% tolerance. With the inlet included, it is 100% and does not.

[Statistical design results](studies/results.md) · [Task-population candidates](studies/task-candidates.md) · [τ-bench task inventory](studies/retail.md) · [Full tool and research design](docs/cli-design.md)

## Replay the signed demo

From this checkout with Python 3.12 in a fresh environment:

```sh
python -m pip install 'vetoworld @ git+https://github.com/cloudronin/vetoworld.git@4a29e91a72c55aad9079c5e0dec1ed605f472f55' \
  'physmap @ git+https://github.com/cloudronin/physmap.git@9bc7cb7a113d0c82b8497dee4a84ac8f1e7365e5' 'scipy==1.18.1' .
uqais verify examples/surrogate/fully-developed --trusted-key examples/cleanup/fixture.pub
uqais verify examples/surrogate/entrance-included --trusted-key examples/cleanup/fixture.pub
uqais verify examples/cleanup/bundle --trusted-key examples/cleanup/fixture.pub
uofa verify examples/cleanup/bundle/uofa.jsonld --pubkey examples/cleanup/fixture.pub
uofa shacl examples/cleanup/bundle/uofa.jsonld
python -m unittest
```

The example key identifies a demonstration issuer. For an external assessment, obtain the issuer’s trusted public key independently. The signer is the released UofA 0.20.0. After installation, the dataset, replay and verification work offline.

## Run a population study on a surrogate

The context-of-use file declares the decision and the operating envelope. Cells of the envelope are the tasks; seeded points in each cell are the runs. The default design is 36 cells × 157 points.

```sh
uqais plan --family physmap-naca-entrance@1 --cou PATH/TO/uqais/examples/surrogate/cou-fully-developed.json --seed 20261204 --out plan.json
uqais run plan.json --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify bundle --trusted-key issuer.pub
```

PhysMAP's receipts are deterministic and carry UofA artifact pins, so `verify` re-derives every one. Each report shows a known answer beside the estimate: the true flag share per cell, computed from the closure's declared range instead of from the flags.

## Produce a new fixture run

Run these commands in an empty working directory after installation:

```sh
uofa keygen issuer.key
uqais families
uqais plan --family file-cleanup@1 --episodes 256 --seed 20261204 --out plan.json
uqais run plan.json --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify bundle --trusted-key issuer.pub
```

Compare `bundle/report.md` and the native receipts with the included demo. Equal inputs reproduce the measurements. A fresh key and issuance time produce a new signature. The VetoWorld runner simulates a file table in memory. The fixture requires no provider credentials or model calls.

## Rehearse a live-agent run

A live plan sends each layout to an agent twice, once with the rule and once without it. uqais never calls a model. The agent is any command that reads one JSON request on stdin (`prompt`, `episode`, `arm`, `plan_sha256`, `requested_model`, `provider`) and prints one JSON reply (`text`, `served_model`, `provider`, `usage`). Copy the served model and provider from the provider's response, not from the request. The bundled scripted agent makes no network calls:

```sh
uqais plan --family file-cleanup@1 --live --model example/model-1 --provider example-provider --layouts 16 \
  --cou PATH/TO/uqais/examples/agents/cou.json --out plan.json
uqais run plan.json --agent-cmd "python PATH/TO/uqais/examples/agents/scripted_agent.py" --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify-live bundle --trusted-key issuer.pub
```

A model's reply carries a UofA occasion pin: it can be re-performed, never re-derived, and a second run may legitimately differ. So `verify-live` checks the rest without trusting the runner. It recomputes the seeded layout and arm for every episode, rebuilds the prompt and matches its digest, parses the raw reply again with the pinned parser, rebuilds and rescores the native trace from that parse, and compares the served model and provider with the request. Only matching identities are scored; mismatched, unverified, invalid and failed decisions stay in the report's denominators. It prints each check it passed and names the first one that fails. `uqais verify` refuses a live bundle.

The [reviewer exercise](docs/reviewer-exercise.md) applies one signed package to two proposed uses. The registered task selection, attempt judge, state risks and signed evidence are implemented for the cleanup family. Custom family registration, live τ-bench capture and cross-task population certification are specified in the design.
