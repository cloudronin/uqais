# Steps 4 to 7 on the three worked examples (Dec 20, 2026)

The question: do steps 1 to 3 (the declarations) give steps 4 to 7 (Estimate, Route, Bound, Total) everything
they need, with nothing else from an expert? The owner's gate: if all seven steps can't run on these three,
they can't run on DrivAerML.

## The answer

The code runs all four steps end to end on all three examples, at both budgets. But the declarations did not
carry it alone. Eight things had to come from outside them; they are listed below under "Where automation
stopped". Two of them change the answer outright: whether the sphere's fluid is known at use, and whether
the pipe's wall condition is.

At DrivAerML's budget of 145 cases, the sphere and the airfoil reach a certified route in most draws. The pipe
almost never does, for the same reason DrivAerML doesn't: each of its clean routes holds only 10 to 20% of the
cases, so 60 bound cases give it about 5 to 12, never 29.

| Example (contract) | Budget | Derived router: certified routes | Sent to full calc (audit) | Best possible | One-entry table | Plain CART |
|---|---|---|---|---|---|---|
| Sphere, fluid known at use | plenty | 2 | 42% | 20% | 100% | 100% |
| Sphere, fluid known at use | 145 | 1 (465 of 500 draws certify one) | 44% | 20% | 100% (0 of 500) | 100% (0 of 500) |
| Sphere, fluid not known at use | both | 0 | 100% | 20% | 100% | 100% |
| Airfoil | plenty | 3 | 43% | 26% | 43% | 38% |
| Airfoil | 145 | 1 (434 of 500) | 43% | 26% | 43% (481 of 500) | 45% (80 of 500) |
| Pipe, wall condition known at use | plenty | 3 | 62% | 30% | 100% | 67% |
| Pipe, wall condition known at use | 145 | 0 (62 of 500) | 100% | 30% | 100% (0 of 500) | 100% (4 of 500) |
| Pipe, wall condition not known at use | plenty | 1 | 81% | 30% | 100% | 67% |
| Pipe, wall condition not known at use | 145 | 0 (17 of 500) | 100% | 30% | 100% | 100% |

"Sent to full calc" is the cost: the share of a fresh audit pool (3,000 cases; 1,000 for the airfoil) that the
method sends to the full calculation. "Best possible" sends only the cases whose true error is over the tolerance.
The 145-case rows are one fixed draw; the counts in brackets are how many of 500 more draws certify a route.

Against the one-entry table (the null baseline): the derived router wins on the sphere (44% against 100%), ties
on the airfoil, and wins on the pipe only with plenty of cases. Plain CART on the surrogate's own inputs beats
it with plenty of cases on the airfoil (38% against 43%) and on the pipe when the wall condition is unknown
(67% against 81%). It can't see the sphere's fluid, so it certifies nothing there.

## Does the bound hold?

`check_coverage.py` draws 1,000 fresh 145-case sets from the population (not subsets of one pool) and checks
every certified route on 20,000 fresh cases.

- Per draw, the promise holds: 2.4% (sphere) and 2.7% (pipe) of draws produce a certified route whose bound
  covers under 90%. The 95% confidence allows 5%.
- Among the routes that end up certified, the pipe's rate is 12%. A route is certified only when its bound came
  out under the tolerance, and on the pipe the true error sits close to the tolerance, so the certified ones are
  partly the lucky low draws. The confidence is about the draw, not about the routes you keep. This matters for
  how the bound claim is worded.
- In this check, no certified route ever had fewer than 90% of its cases inside the tolerance.

Certified routes did accept a few cases over the tolerance (pipe: 20 of 3,000 audit cases; airfoil: 2 of
1,000). That is the 10% the 90% coverage target leaves open, not a failure.

## Where automation stopped

Each is a place the code needed something the declarations did not give in a usable form.

1. **The declarations are prose.** The variable table parses by code (all 20 v0.3 replies). Regime edges,
   validity ranges, held values and group formulas are sentences with "about", and were typed into
   `contracts/` by hand. An extraction step (a person, or a model) is needed between step 3 and step 4.
2. **Names don't match data columns.** The runs call the sphere's fluid "nu", "rho", "fluid identity" or
   "fluid kinematic viscosity". Mapping a declared variable to a case column was done by hand.
3. **"Known at use" is conditional.** Runs write "known if the user states the fluid". The router needs yes
   or no. Read here as yes. On the sphere this one cell decides everything: known gives 44% to full calc,
   not known gives 100% (contract `sphere-fluid-unknown`, the reading of 1 run in 10).
4. **How close counts as "at the held condition" is not declared.** Guessed: within 10% of the held viscosity.
5. **Which tolerance to use is not settled.** Every declaration proposes its own: 5% for the sphere against
   Morrison, 0.02 to 0.05 in Cl for the airfoil. The template's `primary_tier` is empty in all of them. These
   runs use the owner's draft tolerances (10%, 0.1, 15%).
6. **The solver's numerical error has no number.** The airfoil runs name XFOIL's numerics as a hidden variable
   but give no value, so step 7 for the airfoil stops at "bound plus solver error, not declared". For the sphere
   and pipe the truth is a formula, so it is zero.
7. **The population to draw from is not in the declaration.** Step 6's guarantee needs random draws from each
   route's real population. Validity says where the surrogate was trained, not what cases arrive at use. The
   out-of-range families and the in-range to out-of-range mix (48 to 97, DrivAerML's) came from the build
   notes and the DrivAerML split, not from steps 1 to 3.
8. **The pipe has no blind declaration yet.** The v0.4 pipe rounds run tonight. This used the repo's own draft
   (end of `heat/note.md`), which does not say whether the wall condition is known at use. Both readings were
   run: 62% against 81% to full calc with plenty of cases.

## Reading the declarations from REMIT instead of by hand

The eight gaps above now each have a typed field in Surrogate REMIT, UofA's form for steps 1 to 3 (Range,
Edges, Missing inputs, Intended use, Tolerance). `forms/` holds the three examples as REMIT files, and
`run.py --forms` builds all five contracts from them with no hand step. The results in `results-from-forms/`
match `results/` on every route and number. `forms/fill-report.md` lists which fields today's declarations
could fill in a form code reads, and which a v0.5 round has to produce. See `forms/README.md`.

Group formulas are now evaluated in UofA's formula grammar (`uofa_cli.expr`) instead of Python's `eval`, so
`run.py` needs a uofa that has it.

## What the steps do here

- **4 Estimate:** per-case error against the truth, relative or absolute as the tolerance says.
- **5 Route:** the router may split only where the declaration lets it. A variable varied in training and known
  at use is cut at its declared regime and validity edges. A group (the sphere's Re = U D / nu) is cut the same
  way only if every variable it needs is known at use. A variable held in training but known at use becomes a
  guard at its held value. Anything not known at use is never split on. Each cell is a leaf. A leaf whose
  build-case 90th-percentile error is over the tolerance goes to the full calculation. A leaf under it but short
  of 29 bound cases merges with a neighbour one cut away, if the merge stays under the tolerance.
- **6 Bound:** the Wilks bound at 90% coverage and 95% confidence from the route's bound cases
  (`uqais.route_bound`). Under 29 cases: unbounded, to the full calculation, and the coverage its cases do
  support is printed. A bound over the tolerance: to the full calculation. Then a check on the route's kept-back
  cases.
- **7 Total:** the route bound plus the solver's numerical error. Cost is the share of cases on the full
  calculation.

Defaults that are mine, not the declarations' or the README's, are listed in `DEFAULTS` in `run.py`. The main
one: a leaf over the tolerance goes straight to the full calculation instead of merging, because merging a bad
leaf into a good one can hide it under the 90% target. The README allows either.

## Cases

`draw.py` rebuilds the three surrogates exactly as `build.py` does (checked against the committed tables) and
draws new random cases with fixed seeds (sphere 20261221, airfoil 20261222, pipe 20261223).

- **Method pool:** 1,450 cases per example, ten times DrivAerML's split v1 with the same strata and parts
  (in range 170 build, 200 bound, 110 kept back; out of range 330, 400, 240). That is the plenty budget.
- **145 budget:** a random subset with DrivAerML's exact counts (in range 17, 20, 11; out of range 33, 40, 24),
  seed 1, then 500 more draws with seeds 2 to 501.
- **Audit pool:** fresh cases the method never sees, same mix.
- **In range:** inside the training box and at the training condition. **Out of range:** split evenly between
  each example's known failures: sphere in water inside the box, and air outside the box; airfoil past
  10 degrees, and forced transition at any angle; pipe at uniform wall temperature inside the box, and heat flux
  outside the box.
- **Airfoil truth** is a fresh XFOIL 6.99 run per case (alpha swept from 0). 41 draws where XFOIL did not
  converge were replaced by new draws and counted: 20 in range, 20 forced transition, 1 past 10 degrees. That
  follows the declared truth limit, but it means the hardest cases are under-sampled.

## Files

| Path | What it is |
|---|---|
| `contracts/*.json` | What steps 4 to 7 read from steps 1 to 3, with where each field came from |
| `draw.py` | Draws the cases and their truth; writes `cases/<example>.csv` |
| `run.py` | Steps 4 to 7, the one-entry table and plain CART; writes `results/` |
| `check_coverage.py` | The fresh-draw check of the bound; writes `results/coverage-check.json` |
| `forms/` | The three examples as Surrogate REMIT, with where each field came from |
| `fill_report.py` | Writes `forms/fill-report.md`: what today's declarations can fill |
| `results-from-forms/` | `run.py --forms`: the same runs, contracts built from REMIT |
| `results/results.md` | Every route, budget and method, in tables |
| `results/<contract>.json` | The same, with every cell of every route |

## Commands

From the repo root, after `pip install -e .` and `pip install -r studies/rq1-throwaway/requirements.txt`:

```bash
python -I studies/rq1-throwaway/steps4to7/draw.py sphere pipe   # seconds
python -I studies/rq1-throwaway/steps4to7/draw.py airfoil        # needs xfoil on PATH; about 10 minutes on 4 cores
python -I studies/rq1-throwaway/steps4to7/run.py                 # about 30 seconds
python -I studies/rq1-throwaway/steps4to7/run.py --forms         # the same, contracts built from REMIT
python -I studies/rq1-throwaway/steps4to7/fill_report.py         # seconds
python studies/rq1-throwaway/steps4to7/check_coverage.py         # about 20 seconds
```

The committed `cases/*.csv` let `run.py` and the airfoil results rerun without XFOIL. Nothing here reads or
writes `studies/splits/`, the blind-run folders or their pre-registrations. No paid API was called.
