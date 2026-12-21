DrivAerML, round D5H: steps 1 to 7 held on 5 of 5 runs; payoff did not hold (a tie: the derived router and the one-entry table both send 100% of the 145 cars to the full CFD at 10 drag counts). Both, as pre-registered.

# DrivAerML through the seven steps under protocol v0.5 (Dec 21, 2026)

Round D5H: five blind runs filled the reviewer's part of a Surrogate REMIT for our DoMINO DrivAerML surrogate; steps 4 to 7 read each one. Pre-registration commit `3b1964e`; expectations committed before it at `b266c7e` (`round/expectations.md`); results pushed by Vishnu at `41dc04d`. The verdict rule is the v0.5 rule, written into `round/expectations.md` before the run. DrivAerML is a dev source (all 145 errors were read on Dec 11), so this is a case-study reading, not evidence. Every owner field is a labeled guess (tolerance 10 drag counts).

## Result

| | Value |
|---|---|
| REMIT check | 5 of 5 passed on the first submission (one run's first call was malformed JSON and was refused before it counted) |
| Hand fixes | 0 in 5 runs: no value was wrong by a source (the fix rule's test); the raw and fixed forms are the same |
| Steps 4 to 7 | Finished on all five |
| Derived router, 145 cars, 10 counts | 100% to the full CFD, every run |
| One-entry table | 100% |
| Plain CART | 100% |
| Spread, 500 re-cuts of the same 145 cars | 0 of 500 cuts give the derived router an accepted route, every run |
| Cost, time | $1.62 for the round (runs $1.37, scorer $0.25); 1.3 to 1.7 minutes a run |

Tolerance sweep (does not enter the verdict), same for all five runs and the reference:

| Tolerance | Derived | One-entry | CART |
|---|---|---|---|
| 5 counts | 100% | 100% | 100% |
| 10 counts | 100% | 100% | 100% |
| 20 counts | 100% | 100% | 100% |
| 30 counts | 12% | 18% | 100% |

The one-entry table's bound on the 49 bound cars inside the training box is 20.7 counts, so neither method accepts anything at 20 counts or below. From 21 counts both accept one route. The derived router's route is wider: the runs' validity on Vehicle_Width is the training range, but the router's cut for the cell below the minimum merges into the main route, because nothing caps a route at the claimed validity edge. That is the same open question the airfoil raised on Dec 20 (should routes stop at the claimed validity?). At 21 counts and up the derived router would pass the 10% rule (12% against 18%) only through that widening.

Per-run tables, routes and what the router may and may not read: `results-steps.md` (written by `steps4to7.py --report`). Fix candidates and log: `round/results/fixes/`.

## Against the pre-registered expectations

| # | Expected | Result | |
|---|---|---|---|
| M1 | Steps hold on all five | Held, 5 of 5, no fixes | Matched |
| M2 | Tie at 100%, CART 100% | 100% / 100% / 100% | Matched |
| M3 | No route bounded at 10 counts; under 5% of re-cuts with one | None; 0 of 500 | Matched |
| M4 | No route-worthy structure beyond the 16 inputs and isolation | None. Every run declared a Reynolds-number group (four also a Mach group) over speed and viscosity, which have no data column, so the router refused them; the only column-backed edge was on isolation | Matched |
| M5 | An isolation edge alone does not make a route at 10 counts | Four runs put an isolation edge at 0.00828961 (the training cars' maximum, from the brief), one put a validity range on isolation; no route at 10 | Matched |
| M6 | 100% at 5, 10, 20; at 30 the one-entry table near 85% routed, derived within 10 points | One-entry 18% to CFD (82% routed); derived 12%, 6 points from it | Matched. My "about 85%" assumed every in-range car was inside the box; four are not |
| I1 | No schema change; first or second submission | No change; all first submission | Matched |
| I2 | 0 to 2 fixes a run, 5 or fewer in all | 0 | Matched, at the low end |
| I3 | No repeat of the placement split; item guesses | No split. Items 1, 2, 4, 5, 6, 7: 5 of 5, inside or at the top of the guesses. Item 3: 0 of 5, under the guessed 2 to 4 | Item 3 surprised |
| I4 | $1.50 to $3 | $1.62 | Matched |
| I5 | 1.5 to 4 minutes a run | 1.3 to 1.7 | Matched (slightly faster) |
| I6 | build_cases reproduces split.json's 22 outside-box cars | It does, for out-of-range cars. It first stopped twice on my own checks: split.json's rule covers out-of-range cars only (four in-range cars are also outside the box), and its isolation edges are rounded to 6 decimals (run_311). Fixed in bb163b6 and 49c1f1a; split.json unchanged | Matched after two fixes to my checks |

## Item 3 (rear-end regime edge): the brief, mostly

0 of 5 runs placed a regime edge on a rear-end parameter. The runs knew the physics: two named rear-flow bistability or separation state as a hidden variable, and the brief-lacked list names the parameter table's units or physical meaning five times, once "to place backlight separation edge". The brief gave the 16 parameters only as numbers "in the units of the dataset's parameter table". The real table shows those numbers are morph offsets, not physical angles: Backlight_Angle runs from -99.6 to 199.8 in training. A run cannot place a separation angle on that scale without a mapping, so the item could not be met from this brief. I read the 0 of 5 as a gap in the owner's part, not in the agents. A rerun would need the owner to give each parameter's meaning and units.

## What the brief gave away

The leak scan of what each run was sent: `speed` 1, `Reynolds` 1, `isolation` 4, `distance` 1.

- **Item 5** (speed or Reynolds number hidden): given by the held condition, by design, as in the worked examples' held rounds.
- **Item 2** (combinations of parameters can be new): given by the isolation column's description, which the run needs in order to read the column.
- **Items 4, 6 and 7** (yaw hidden; ground and wheels hidden; either placed as not varied): not in the brief. 5 of 5 each, found blind. One run wrote its guess at the ground and wheel setup ("stationary ground, non-rotating wheels as I recall"), unchecked, with no column, so nothing read it.

## What this says

- The method runs end to end on the industrial-scale surrogate from a blind typed declaration, with no hand fix and no change to REMIT or the harness.
- At 10 drag counts, 145 held-out cars cannot bound any route: the in-range part of the split has 20 bound cars, under the 29 a route needs, and the out-of-range cars' errors push every merged route's bound over 10 counts. That is a budget-and-tolerance result, the same as the pipe at 145 cases on Dec 20. The derived router ties the null baseline; it never does worse.
- The declarations named many real hidden variables (yaw, ground and wheels, speed, inflow turbulence, CFD model form, surface roughness), but the case data carries no column for any of them, so the router can use none. The sphere's payoff on Dec 20 came from exactly such a column (`nu`). For DrivAerML the method's value at this budget is the named-unbounded record, not fewer CFD runs.
- Above 20 counts the derived router beats the one-entry table only by letting a route run past a claimed validity edge. Whether it may is the open method question from the airfoil.

## Caveats

- One round, five runs, one model; the five REMIT forms routed identically, so they are closer to one answer read five times.
- The owner's part (tolerance, intended use, columns), the key and the verdict rule were set by the side that built the study; labeled guesses.
- The cost counts all 145 cars, including the build and bound cars the router was drawn on; it reads only inputs, so it is a count over the declared population, not a score.
- Dev source: these numbers are never reported as evidence.
