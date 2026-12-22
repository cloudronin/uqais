# RQ1 throwaway surrogates

Three small surrogates with known regime changes, built for the RQ1 hand-walk: walk the UQAIS procedure by
hand on each, tag each step "needs an expert" or "general", and see whether the expert part reduces to one
signed declaration (regime-defining groups, validity ranges, inputs the surrogate cannot see, tolerance)
with everything after it codeable.

They sit **outside the shared split**. Nothing here reads or writes `studies/splits/`, and none of these
cases is a dev, test or holdout case.

Nothing here walks the procedure or tags steps. Each note ends with a *draft* declaration as a starting
point, not a decision.

## The three examples

| Example | Truth | Surrogate sees | Hidden from it | Where it fails | Note |
|---|---|---|---|---|---|
| Sphere drag across the drag crisis | Morrison (2013) smooth-sphere Cd(Re) correlation | diameter, speed | the fluid (so Re), roughness, turbulence | Water at the same diameters and speeds as training: 25 of 64 cases over 10 %, worst +327 %, every one inside the training box and with a tight 2σ band | [sphere/note.md](sphere/note.md) |
| NACA 2412 lift through stall | XFOIL 6.99 viscous polars, Re 2×10⁵ to 3×10⁶, free and forced transition | angle of attack, Re | transition state | Past the 10° training edge: errors pass 0.1 in Cl from 11.75° to 13° depending on Re, up to 1.19. Forced transition inside the range barely matters (worst 0.11) | [airfoil/note.md](airfoil/note.md) |
| Pipe heat transfer, laminar to turbulent | Laminar 4.364 / 3.657, Gnielinski's earlier turbulent and transition rule (to Re 10⁴; the 2013 rule is in [pipe-re4000](pipe-re4000/results.md)) | Re, Pr | wall thermal condition, entry length | Uniform wall temperature inside the training box: all 27 laminar cases over 15 %, worst +34 %, none flagged | [heat/note.md](heat/note.md) |

Each surrogate is a Gaussian process (scikit-learn, RBF kernel with a noise term, no optimizer restarts, so
it is deterministic) trained on part of the range. Each table also carries two crude default checks, for
reference only:

- `inside_train_box`: are the visible inputs inside the training ranges?
- `gp_2sigma_over_tol`: is the surrogate's own 2σ band wider than the draft tolerance?

`missed_by_both_defaults` marks a case over the draft tolerance that neither check flags.

## Files

| Path | What it holds |
|---|---|
| `build.py` | Everything: truth, training, predictions, tables, figures, `summary.json` |
| `<example>/table.csv` | One row per case: inputs, hidden inputs (columns ending `_hidden`), true regime, truth, prediction, GP std, error, the two default checks |
| `<example>/note.md` | One page: true regimes and switches, what the surrogate sees, where errors are large, draft declaration |
| `<example>/<example>.png` | Truth against surrogate |
| `airfoil/polars/` | The XFOIL polars the airfoil truth comes from |
| `summary.json` | The numbers the notes quote |
| `declarations/` | The declaration template for the human steps 1 to 3 (Identify, Characterize, Screen), and one blank per example ([README](declarations/README.md)) |
| `blind-runs/` | Ten blind runs of steps 1 to 3 on the sphere example (two rounds), the transcript audit and the findings ([README](blind-runs/README.md)) |
| `pipe-re4000/` | The pipe rerun on Gnielinski's 2013 rule, transition ending at Re 4,000 ([results](pipe-re4000/results.md)) |
| `steps4to7/` | Steps 4 to 7 (Estimate, Route, Bound, Total) run from the declarations on all three examples, at two case budgets ([README](steps4to7/README.md)) |

Table groups: `train`, then one or two `test_*` groups per example, named for how they differ from training.

## The command

From the repo root:

```bash
python -m pip install -r studies/rq1-throwaway/requirements.txt
python -I studies/rq1-throwaway/build.py
```

That rebuilds every table, figure and `summary.json` in a few seconds, from the committed XFOIL polars.

- `python -I studies/rq1-throwaway/build.py --check` rebuilds into a temporary folder and compares the three
  tables with the committed ones (relative tolerance 10⁻³, for small library differences).
- `python -I studies/rq1-throwaway/build.py --rerun-xfoil` also reruns XFOIL (needs `xfoil` on PATH; about
  7 minutes). Some packaged XFOIL builds trap floating-point exceptions and crash on the first viscous point;
  where a C compiler is present the script loads a one-line shim that turns the trap off.

Built with Python 3.13, numpy 2.5, scikit-learn 1.10, XFOIL 6.99 (Debian package `xfoil 6.99.dfsg+1-3`).
