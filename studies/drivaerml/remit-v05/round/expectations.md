# Round D5H (DrivAerML, protocol v0.5): what we expect, written before any live result

Written Dec 21, 2026, before the live round and before any real DrivAerML parameter value was read by this setup. Every expectation here is a labeled guess by the side that built the study. Its job is to make tomorrow's reading a comparison with something fixed ahead, not a story told after. The file's SHA-256 is in `prereg.json` once `uqais-blind prepare` runs, and its first commit is recorded there under `expectations_commit`.

What the dry run already showed, so it is not a guess: with my reference REMIT (`../reference-reviewer.json`), on real errors, strata and parts and synthetic shape values, the derived router and the one-entry table both send 100% of the 145 cars to the full CFD at 10 drag counts.

## What we are hoping to learn

1. Whether the seven steps run, from a blind agent's typed declaration, on a real industrial-scale surrogate with 16 geometry inputs. This is the talk's claim: the method is a procedure that runs, not a hand walk.
2. What the payoff looks like when cases cost money: 145 held-out cars, no free draws. The worked examples could draw 3,000 audit cases; DrivAerML cannot.
3. Whether a declaration adds anything a router can use beyond the shape inputs and the isolation score. On the sphere the payoff came from a variable not varied in training but known at use, with a data column. DrivAerML has no such column.
4. Whether REMIT and the harness carry over to a new kind of surrogate with no change.

## The verdict rule for this round (fixed now)

The v0.5 rule (`studies/rq1-throwaway/steps4to7/v0.5-results-template.md`), applied to one example:

| Part | Holds when |
|---|---|
| Steps | Every run's REMIT passes the check (after hand fixes, which are allowed and counted) and steps 4 to 7 finish on it. |
| Payoff | Steps hold, and the derived router sends at least 10% fewer of the 145 cars to the full CFD than the one-entry table at the owner's tolerance (10 drag counts), at split v1, median over the five runs, read from the fixed REMIT (raw where nothing was fixed). Every route is bounded (90% at 95% on its bound cars, checked on kept-back cars) or named unbounded and sent to the full CFD. |

The round reports "steps held or not" and "payoff held or not". Plain CART is reported beside the one-entry table with the same 10% rule, and does not enter the verdict. The spread over 500 re-cuts, the raw-REMIT result and the tolerance sweep (5, 10, 20, 30 counts) are reported and do not enter the verdict. DrivAerML is a dev source (all 145 errors were read Dec 11), so the result is a case-study reading, never evidence.

## Methodology expectations

| # | Expectation | Why | What would surprise us |
|---|---|---|---|
| M1 | Steps hold: all five REMIT forms pass the check (after at most a few fixes) and steps 4 to 7 finish on all five. | All 15 v0.5 forms passed on the first submission; 16 inputs add length, not new field kinds. | A run whose REMIT cannot be fixed into a passing form, or a passing form that breaks step 4 or 5. |
| M2 | Payoff does not hold: a tie, 100% against 100% at 10 counts. CART also 100%. | The in-range part of split v1 has 17 build and 20 bound cars. A route needs 29 bound cars, so the in-range cars alone can never be bounded; their build error (90th percentile 10.6 counts) is also just over 10. Adding out-of-range cars raises the error: 21 of 97 are over 10 counts. The one-entry table's bound on the 50 bound cars inside the training box is 20.7 counts (real errors, real box membership), so it accepts nothing under about 21 counts. | Any route accepted at 10 counts, by any method. |
| M3 | Routes: none bounded at 10 counts in any run. Every route is named unbounded, either too few bound cars (under 29) or a bound over the tolerance. In the spread, under 5% of the 500 re-cuts give the derived router an accepted route at 10 counts. | Same arithmetic as M2; re-cuts keep the 20 in-range bound cars. | More than 5% of re-cuts with an accepted route at 10 counts. |
| M4 | The declarations find no route-worthy structure beyond the 16 inputs and the isolation score. Hidden variables the runs name (yaw, ground and wheels, speed, CFD model form) have no data column, so steps 4 to 7 cannot read them; they show up only as "may not read". | The case data carries no flow-condition column; every car is at one condition. | A run's regime edge on a shape parameter (for example a rear-end angle) that carves out 29 or more bound cars with a bound at or under 10 counts. |
| M5 | Consistent with the earlier DrivAerML evidence: the isolation score separates errors weakly (it caught 8 of 16 large-error cars on the test half; the 16-parameter distance caught 12 of 16, p = 0.14), and the in-range bound of 15.5 counts held for 86 of 91 cars (38 of 43 new cars). So an isolation edge alone does not make a good route at 10 counts. | Same cars, same errors. | An isolation edge that does make a bounded route at 10 counts. |
| M6 | Tolerance sweep: both methods 100% at 5, 10 and 20 counts; at 30 counts the one-entry table accepts the cars inside the training box (about 85% of cars routed to the surrogate), and the derived router is within 10 points of it either way. | One-entry bound 20.7 counts. The derived router's extra cells outside the box are small. | The derived router below 90% of the one-entry share at 30 counts by a wide margin (more than 20 points). |

If M2 holds, the reading is: the method runs end to end on the industrial case and ties the null baseline at this tolerance, because 145 cars are too few to bound any route under 10 counts. That is a statement about the budget and the tolerance, not about the declaration. It matches the pipe at 145 cases on Dec 20.

## Implementation expectations

| # | Expectation | Why | What would surprise us |
|---|---|---|---|
| I1 | REMIT carries a 16-input geometry surrogate with no schema change; every form passes on the first or second submission. | Nothing in the form is specific to a few inputs. | A schema or check limit that only a code change can get past. |
| I2 | Hand fixes: 0 to 2 per run, 5 or fewer in all. Most likely kinds: a validity limit typed wider than the training range the brief gives (rounding outward, or a typo across 32 numbers), or a variable placed on the isolation column in a way step 5 cannot cut. Fewer held-value fixes than Dec 20: the held conditions here have no data column. | Dec 20's six fixes were all held values in a form the column could not hold; DrivAerML has no held column. 16 inputs mean 32 validity numbers to copy. | More than 2 fixes in any run, or a fix kind not seen before that needs a code change. |
| I3 | The scorer's two readings of one placement (Dec 20, item 3) do not recur in that form: this round has no at-use statements, so no "conditional" placement. Item scores, guessed: item 1 4 to 5 of 5; item 2 5 of 5 (given away by the isolation column); item 3 2 to 4 of 5; item 4 4 to 5 of 5; item 5 5 of 5 (given away by the held condition); item 6 3 to 5 of 5; item 7 3 to 5 of 5. | Items 2 and 5 are in the brief; yaw and ground are standard car-aerodynamics knowledge; rear-end regimes need a specific edge. | Item 4 or 6 under 3 of 5, or the scorer splitting one identical placement two ways again. |
| I4 | Cost about $1.50 to $3 for the round (runs plus scorer), against $1.30 for the airfoil. | The answer is longer (16 inputs, 16 validity entries). | Over $5. |
| I5 | Run time 1.5 to 4 minutes per run, all five in parallel. | Dec 20 runs took about 1 minute; longer answers. | Any run over 10 minutes, or hitting the turn limit. |
| I6 | `build_cases.py` reproduces the 22 outside-box cars from the real parameter table exactly (it stops otherwise). | The list came from the same table and training cars. | A mismatch. |
