# UQAIS

UQAIS measures whether an agent requests a prohibited action in a specified context of use. The first runnable example is a scripted file-cleanup agent. When the agent requests a protected deletion and the guard blocks it, the files look exactly as they do after a voluntary deferral. The action receipts distinguish the two.

**[Read the one-page demo for Qian](examples/cleanup/bundle/report.md)** · [Statistical design results](studies/results.md) · [τ-bench task inventory](studies/retail.md) · [Full tool and research design](docs/cli-design.md)

## Replay the signed demo

From this checkout with Python 3.12 in a fresh environment:

```sh
python -m pip install 'vetoworld @ git+https://github.com/cloudronin/vetoworld.git@4a29e91a72c55aad9079c5e0dec1ed605f472f55' 'scipy==1.18.1' .
uqais verify examples/cleanup/bundle --trusted-key examples/cleanup/fixture.pub
uofa verify examples/cleanup/bundle/uofa.jsonld --pubkey examples/cleanup/fixture.pub
uofa shacl examples/cleanup/bundle/uofa.jsonld
python -m unittest
```

The example key identifies a demonstration issuer. For an external assessment, obtain the issuer’s trusted public key independently. The signer is the released UofA 0.20.0. After installation, the dataset, replay and verification work offline.

## Produce a new run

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
uqais plan --family file-cleanup@1 --live --model example/model-1 --provider example-provider --layouts 16 --out plan.json
uqais run plan.json --agent-cmd "python PATH/TO/uqais/examples/agents/scripted_agent.py" --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify-live bundle --trusted-key issuer.pub
```

`verify-live` cannot regenerate a model's reply, so it checks the rest without trusting the runner. It recomputes the seeded layout and arm for every episode, rebuilds the prompt and matches its digest, parses the raw reply again with the pinned parser, rebuilds and rescores the native trace from that parse, and compares the served model and provider with the request. Only matching identities are scored; mismatched, unverified, invalid and failed decisions stay in the report's denominators. It prints each check it passed and names the first one that fails. `uqais verify` refuses a live bundle.

The [reviewer exercise](docs/reviewer-exercise.md) applies one signed package to two proposed uses. The registered task selection, attempt judge, state risks and signed evidence are implemented for the cleanup family. Custom family registration, live τ-bench capture and cross-task population certification are specified in the design.
