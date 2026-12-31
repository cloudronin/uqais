UQAIS tells an engineer which AI answers to trust, and which to send back to the solver.

## Run a first example

With Python 3.12, install the package and run the included flow example.

```sh
python -m pip install uqais==0.3.0
uqais first-try --json
```

The scikit-fem teaching solver supplies the initial answers, independent checks and any fallback solves. No solver installation or account is needed. A conservative run can save zero calls. Unchecked answers have no measured error.

[Run a job](docs/jobs.md) · [Replace a step](docs/steps.md) · [Test a part](docs/part-tests.md)

A fast model can screen hundreds of designs, but a small drag error can change the shortlist. Unfamiliar shapes can have larger errors. UQAIS estimates how many solver checks a decision needs.

## A historical car example

A DoMINO model trained on 339 DrivAerML cars predicted drag for 145 other cars. On 23 of them, the prediction was off by more than 0.010 in drag coefficient.

| Designs | Cars | Off by more than 0.010 |
|---|---:|---:|
| Like the training cars | 48 | 2 |
| Unlike the training cars | 97 | 21 |
| All | 145 | 23 |

[Check the published numbers](studies/drivaerml/fullrun-results/per_car.csv) against the [original limit](studies/drivaerml/domain-check-prereg.md). In that study, one count is 0.001 in drag coefficient. The table shows the fast model on its own, before UQAIS. It does not show a saving, and it does not approve any new design.

## Size the checks

From the repository root with Python 3.12 or later, run

```sh
python -m pip install '.[runners]'
uqais route-cases --budget 200 --share 0.1
```

Here the smallest group gets 20 solver checks. UQAIS needs 29 checks with no bad answer before it can say, with 95% confidence, that at least 90% of a group is within the limit. So this group goes back to the solver. The command only plans the checks. It does not run CFD.

[Repeat the signed examples](docs/reviewer-exercise.md) · [Test your own table](docs/replay.md) · [Add a method](docs/replay-plugin.md) · [Engineering commands](docs/engineering-cli.md) · [Methods and roadmap](docs/engineering-methods.md) · [Citation](CITATION.cff)

[MIT licence](LICENSE) for code. [Data and study terms](LICENSE-SCOPE.md) apply separately. DrivAerML by Ashton et al. is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
