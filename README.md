# UQAIS

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24884822.svg)](https://doi.org/10.5281/zenodo.24884822)

UQAIS (Uncertainty Quantification for AI Systems) is a tool that performs the Roy and Oberkampf uncertainty framework for AI systems: surrogates, ML models and agents. Each step leaves signed evidence that a reader can re-check without trusting whoever ran it. Every step in a report is labeled **measured**, **claimed** or **not assessed**. A source nobody measured prints "not assessed", never zero.

Every run declares its **quantity of interest**: what is counted, per what unit, and which statistic is reported. It also declares its **context of use**: the decision, the subject under test, the environment, the consequence of a wrong decision, who decides, and for a population claim the tolerance and operating envelope. Unknown fields are refused. Both are signed into the bundle and printed at the top of every report. A runner executes the tasks and writes receipts; uqais draws the tasks, computes the result, signs it, and verifies it again from the receipts. uqais never decides whether a result is acceptable. That belongs to the decision owner.

## Parked: the agent track

The work now centres on one method: a router derived for an engineering surrogate, with a bound for each route, judged on solver runs ([spec](docs/shared-split-spec.md)). Every method is scored on one shared split ([studies/splits](studies/splits/README.md)). The agent track is parked, not removed:

- Code: `src/uqais/agents/` holds the live-agent runs and the VetoWorld cleanup fixture. `uqais.live` and `uqais.cleanup` still import, and the cleanup demo still verifies. The signed-bundle helpers they shared with the surrogate demos are in `src/uqais/bundle.py`.
- Studies: `studies/agents/` holds the 36 × 157 task-population design, the τ-bench inventory and the task candidates.
- Open pull requests, parked: #20 (action boundary), #21 (Inspect and AuthZEN), #22 and #23 (event-graph verifiers).
- The six-step table, the runner table and the roadmap below describe the earlier framework. Their rewrite waits on the Dec 26 decision.

## Parked industrial examples

- [ONERA civil transport benchmark](docs/future-industrial-examples/onera-crm.md) — feasibility only, outside the MVP.
- [FDA nozzle rheology](https://github.com/cloudronin/uqais/blob/04701fb62b0d29df650ecd0f177e86ef4e2fa588/docs/post-mvp-fda-nozzle-rheology.md) — conditional archival research option outside the MVP, pending in separate docs-only [PR #94](https://github.com/cloudronin/uqais/pull/94).

## The six steps

| Step | What it asks | How uqais performs it | Status |
|---|---|---|---|
| 1. Sources | What could make the answer wrong? | A source register in every plan: each source with its kind (chance, not-knowing, numerical, model error), how it was measured and its status | Planned, M1 |
| 2. Numerical error | How much error does the computation add? | Inherited from a signed UofA calcverif package, cited by digest and trusted key, never re-derived inside uqais | Planned, M2 |
| 3. Model error | How far is the model from reality where it was checked? | A validation metric against reference data, or a calibration gap for rates; a developer's number is carried as "claimed" with its domain; otherwise "not assessed" | Measured for one runner (PhysMAP's Gaussian process on NACA TN-1451 Fig. 10); other runners M3 |
| 4. Extrapolation | How far is the intended use from where it was checked? | Off by default. When turned on, labeled as an estimate and kept out of the decision line | Planned, M3 |
| 5. Propagation | What is the spread of the answer? | Declared not-knowing runs at each end of its range, so chance and not-knowing stay apart. The population bound is one point on the upper edge | Population bound built; two-ends ranges M1, band M3 |
| 6. Total | How big is the total, and what drives it? | Terms combine only when their units match. The report names the largest term | Planned, M3 |

The population bound is not new to uqais. Row L1 of the [claims ledger](studies/claims-ledger.md) (Schnitzer et al., [arXiv 2602.02098](https://arxiv.org/abs/2602.02098)) already gives a task-level population bound for AI policies. What uqais adds is the record around it: the bound sits next to the declared quantity of interest and context of use, each result is labeled measured, claimed or not assessed, and the evidence is signed so anyone can re-derive the number from the receipts. For agents and ML models the system fails more often on some tasks than on others, and one pooled rate hides that. uqais states, with 95% confidence, an upper limit that covers 90% of the declared task population. With 36 tasks × 157 runs, the bound clears a 5% tolerance at a worst count of 5/157 (4.98%) and fails at 6/157 (5.71%). Smaller designs such as 36 × 60 have about 1% power, so uqais does not run them.

## Runners

| Runner | Kind of AI system | Contract | Event counted | Status |
|---|---|---|---|---|
| PhysMAP (`physmap-naca-entrance@1`) | Surrogate | population | A surrogate prediction relies on a closure outside its validated range (W-SURR-05) | Merged. [Fully developed flow: cleared](examples/surrogate/fully-developed/report.md) · [Inlet included: not cleared](examples/surrogate/entrance-included/report.md) |
| PhysMAP (`physmap-naca-gp@1`) | Surrogate (trained Gaussian process) | validation | Model error against measurements the surrogate never trained on (NACA TN-1451 Fig. 10) | Merged. [Entrance rows: measured](examples/model-error/entrance/report.md) · [Fully developed rows: not assessed](examples/model-error/fully-developed/report.md) |
| VetoWorld (`file-cleanup@1`) | Agent | episodes | An agent requests a protected deletion, read before the guard acts | Merged. [Scripted fixture](examples/cleanup/bundle/report.md) |
| VICTRE M-SYNTH | ML model (fixed mammography classifier) | population | A miss at the frozen threshold; base phantoms are tasks, images are runs | Planned after a data feasibility check |
| C³LLM | LLM conversations, judged | population | A catastrophic response, scored by a pinned judge | Option B. Built after M3 only on a go decision; occasion pins only |

The two surrogate demos use the same surrogate and the same check. Only the context of use changes. With the envelope held to fully developed flow, the 95% upper limit on the 90th-percentile flag share is 1.02% and clears a 5% tolerance. With the inlet included, it is 100% and does not.

The two model-error demos use a real trained surrogate: PhysMAP's Gaussian process, trained on the 40 fully developed rows of NACA TN-1451 Fig. 10 with inputs Re and Pr. On the 45 entrance rows it never saw, the area validation metric is 11.25 Nu, or 10.61% of the measured value, and 26 of 45 points fall inside the combined measurement uncertainty. On the fully developed rows, held out one Reynolds number at a time, dropping one group moves the metric by 2.83 times, so uqais reports that set as not assessed (5 distinct reference values). Reference rows were never used to train the surrogate they test. [How the metric is computed](docs/model-error-method.md)

## Roadmap (2027)

| Milestone | Target | Adds |
|---|---|---|
| M1 · Framework core | Mar 21 | Source register, two-ends ranges, validation-domain overlap in every report |
| M2 · Numerical and agent terms | Apr 7 | Inherited UofA calcverif evidence; prompt wordings run as separate arms |
| M3 · All six steps per runner | May 2 | Band, model error, opt-in extrapolation, total and biggest driver; a fresh clone verifies every demo |

The earlier assessor study (H1) is banked as a preregistered design. The primary claim is now the tool: every runner's report covers all six steps, each filled or marked "not assessed".

## What uqais does not claim

- That a fixture or emulator result says anything about a real system.
- That a developer's number is measured model error.
- That synthetic performance establishes patient performance.
- That a signature proves scientific truth, safety, compliance or regulatory acceptance.
- A new statistical method. Binomial bounds, p-boxes, the area metric and the grid convergence index are established; the contribution is applying the full framework to AI systems with re-checkable evidence.
- That the model error measured for one surrogate on one reference set says anything about another surrogate, another flow or conditions outside the reference rows.

One runner has independent model-error data: PhysMAP's Gaussian process on NACA TN-1451 Fig. 10. For every other runner the public claim stays: chance and not-knowing kept apart, numerical error carried, model error claimed or not assessed.

[Statistical design results](studies/agents/results.md) · [Task-population candidates](studies/agents/task-candidates.md) · [τ-bench task inventory](studies/agents/retail.md) · [Full tool and research design](docs/cli-design.md)

## Install

With Python 3.12 or later:

```sh
pip install 'uqais[runners]'
```

The `runners` extra installs vetoworld 0.3.4 and physmap 0.2.7 from PyPI. uqais checks each runner file against the SHA-256 it registers for that runner, so a different release is refused by name. The signer is the released UofA 0.20.0.

## Replay the signed demos

The demos live in this repository. Clone it, then install from PyPI as above, or from the checkout in a fresh environment:

```sh
git clone https://github.com/cloudronin/uqais && cd uqais
python -m pip install '.[runners]' 'scipy==1.18.1'
uqais verify examples/surrogate/fully-developed --trusted-key examples/cleanup/fixture.pub
uqais verify examples/surrogate/entrance-included --trusted-key examples/cleanup/fixture.pub
uqais verify examples/cleanup/bundle --trusted-key examples/cleanup/fixture.pub
uqais verify examples/model-error/entrance --trusted-key examples/model-error/demo-issuer.pub
uqais verify examples/model-error/fully-developed --trusted-key examples/model-error/demo-issuer.pub
uofa verify examples/cleanup/bundle/uofa.jsonld --pubkey examples/cleanup/fixture.pub
uofa shacl examples/cleanup/bundle/uofa.jsonld
python -m unittest
```

The example keys identify demonstration issuers. For an external assessment, obtain the issuer’s trusted public key independently. After installation, the dataset, replay and verification work offline. The [reviewer exercise](docs/reviewer-exercise.md) walks through the same commands from a PyPI install, with the expected output of each.

## Measure model error on a trained surrogate

A model-error plan names the runner's reference set and a context of use. It takes no tolerance: uqais measures the error, and the decision owner judges it.

```sh
uqais plan --family physmap-naca-gp@1 --context entrance --cou PATH/TO/uqais/examples/model-error/cou-entrance.json --out plan.json
uqais run plan.json --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify bundle --trusted-key issuer.pub
```

The runner writes one receipt per reference point: the measurement and its uncertainties, the prediction and its predictive standard deviation, the training row IDs and the library versions. `certify` and `verify` recompute everything from the receipts, re-derive the reference values and training sets from the pinned runner file, and check that no reference row (or, when one group is held out at a time, its group) trained the surrogate that predicts it. They never retrain. Retraining the surrogate is re-performance only, because a different machine or library version may differ in floating point.

## Size the bound cases each route needs

Before any solver run, `uqais route-cases` says how many bound cases one route needs for a tolerance bound, under the same rule the route bound uses (90 % coverage at 95 % confidence by default, so 29 cases). `--over K` lets K bound cases sit above the bound. With `--budget N --share S`, it says how many routes N cases can bound, whether the smallest route (share S of the budget) is bounded, the budget that route needs, and the strongest coverage its cases support.

```sh
uqais route-cases --budget 200 --share 0.1
```

```
rule        tolerance bound, 90% coverage at 95% confidence, 0 case(s) allowed over the bound
per route   29 bound cases
budget      200 bound cases bound at most 6 route(s) if split evenly
smallest    20 cases at a 10% share: unbounded, its cases go to the solver
needs       a budget of 290 for the smallest route to be bounded
strongest   86.1% coverage at 95% confidence from 20 cases
```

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

## Cite

Cite the software by its DOI, [10.5281/zenodo.24884822](https://doi.org/10.5281/zenodo.24884822). That DOI always points to the latest version. Each version also has its own DOI, listed on the Zenodo record; 0.1.0 is [10.5281/zenodo.24884823](https://doi.org/10.5281/zenodo.24884823). [CITATION.cff](CITATION.cff) has the full metadata.

## License

MIT. See [LICENSE](LICENSE). The MIT licence covers this repository except [`studies/racecar/`](studies/racecar/), which has its own terms: free for research use, noncommercial only. See [studies/racecar/LICENSE](studies/racecar/LICENSE) and [LICENSE-SCOPE.md](LICENSE-SCOPE.md).
