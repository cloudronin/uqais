# Engineering commands

From a Python 3.12+ checkout, install with `python -m pip install '.[runners]'`.
Use `uqais families` to inspect the registered PhysMAP runners. Each runner must match its pinned source digest.
The examples below use paths relative to the repository root. For a new signed run use your own issuer key pair, and choose unused output paths.

## Measure model error on a trained surrogate

A model-error plan names the runner's reference set and a context of use. It takes no tolerance: uqais measures the error, and the decision owner judges it.

```sh
uqais plan --family physmap-naca-gp@1 --context entrance --cou examples/model-error/cou-entrance.json --out plan.json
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
uqais plan --family physmap-naca-entrance@1 --cou examples/surrogate/cou-fully-developed.json --seed 20261204 --out plan.json
uqais run plan.json --out run
uqais certify plan.json run --signing-key issuer.key --out bundle
uqais verify bundle --trusted-key issuer.pub
```

PhysMAP's receipts are deterministic and carry UofA artifact pins, so `verify` re-derives every one. Each report shows a known answer beside the estimate: the true flag share per cell, computed from the closure's declared range instead of from the flags.
