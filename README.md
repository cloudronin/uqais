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

The [reviewer exercise](docs/reviewer-exercise.md) applies one signed package to two proposed uses. The registered task selection, attempt judge, state risks and signed evidence are implemented for the cleanup family. Custom family registration, live τ-bench capture and cross-task population certification are specified in the design.
