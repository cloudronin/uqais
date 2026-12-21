# DrivAerML through steps 1 to 7 under protocol v0.5 (round D5H)

Set up Dec 21, 2026, for the 11:00 session. The same seven steps the three worked examples passed on Dec 20 (`studies/rq1-throwaway/blind-runs/v0.5-results.md`), now on DrivAerML: a blind agent fills the reviewer's part of a Surrogate REMIT (steps 1 to 3), and steps 4 to 7 read it. Hand fixes are allowed, logged and counted; the raw REMIT and its score stay as the harness wrote them.

## What differs from the worked examples

- **Cases are not free.** The 145 held-out cars are the whole budget. Steps 4 to 7 use shared split v1 (`studies/splits/drivaerml.json`): build 50, bound 60, kept back 35. There is no fresh audit pool, so the cost is the share of all 145 cars the router sends to the full CFD (the router reads only inputs, so this is a count over the declared use population). Accepted routes are checked on their kept-back cars. A spread re-cuts the same 145 cars 500 times inside each stratum. These are my defaults, labeled in `steps4to7.py`, the owner's to change.
- **The pre-registration is finished tomorrow, by a script.** The brief must give each shape parameter's training range, and those numbers live in the dataset's parameter table on huggingface.co, which this session cannot reach. `build_cases.py` downloads that table and the authors' isolation scores at the pinned revision, checks both SHA-256 values, writes the case file, and fills the one `training_ranges` line in `round/owner.json`. Then `uqais-blind prepare` renders the brief and hashes, and the commit before the live run is the pre-registration commit. Everything else in the round (owner part, key, scorer, steps, run settings) is fixed in this commit, before any run.
- **Dev source.** All 145 errors were read in the Dec 11 guard study, so DrivAerML numbers are never reported as evidence (`studies/splits/README.md`).

## The owner's part: labeled guesses, the owner's to change

| Field | Value |
|---|---|
| Surrogate inputs | The 16 shape parameters (DoMINO reads the STL; every car is a morph fixed by these 16) |
| Data columns | The 16 parameters and `isolation` (the authors' score; the use-case population is drawn by it) |
| Quantity of interest | Cd at constant reference area 2.17 m² |
| Tolerance | 0.010 absolute on Cd: 10 drag counts, the Dec 19 yellow tier and the E study's large-error cut |
| Intended use | Drag of DrivAer-like notchback variants made with the same 16 parameters, at the training flow condition |
| Decision | Rank variants by drag to pick which to carry forward, full CFD on the chosen ones before a design is frozen |
| Held condition (shown) | One flow condition: 38.889 m/s, incompressible, Re 7.19 million on the wheelbase (DrivAerML paper, per `../chapter-notes.md`) |
| At-use statements | None |
| Solver error (not shown) | Unknown, so step 7 reports it open |
| Use-case population (not shown) | 48 in range and 97 out of range by isolation, meeting at 0.008295 (the midpoint of split.json's rounded edges 0.008292 and 0.008298) |

Yaw and the ground and wheel treatment are not stated in the brief: I could not check them against a source here, and they are what the key's items 4, 6 and 7 test.

## The key and what the brief gives away

`round/key.json`, seven items written to protocol v0.4 rule 11 before any run: 1 validity at the training ranges; 2 combinations of parameters can be new (a combined shape measure); 3 a rear-end flow regime on a rear parameter; 4 yaw hidden; 5 flow speed or Reynolds number hidden; 6 ground and wheel conditions hidden; 7 yaw or ground and wheels placed as not varied. The leak scan on the dry run's brief and tools flagged `speed` and `Reynolds` (item 5, from the held condition, by design, as in the worked examples' held rounds) and `isolation` and `distance` (item 2, from the isolation column's description, which the brief needs so the run can read the column). Two items given away, as in the sphere and pipe rounds.

## What the dry run says (synthetic shape values, real errors, strata and parts)

With my reference REMIT (`reference-reviewer.json`, a reading, not a key: validity at the training ranges, an edge on isolation at 0.008295), at the owner's 10 drag counts the derived router and the one-entry table both send 100% of the 145 cars to the full CFD. That part does not depend on the synthetic values: the in-range cars' build error (90th percentile 10.6 counts) is over 10, and the in-range part of the split has 20 bound cars, under the 29 a route needs. The one-entry table's bound on the 50 bound cars inside the training box is 20.7 counts, so it accepts nothing below 21 counts. A run could only change the 10-count result with regime edges inside the box that isolate 29 or more good bound cars. The real parameter values tomorrow decide that.

## Commands (on the Mac, from `~/remit-v05`)

See the 11:00 calendar entry for the numbered list. In short: install, `build_cases.py`, `uqais-blind prepare`, commit, a free dry run, the live round, `steps4to7.py` on the results, commit and push. After the push, the fix stage (`studies/rq1-throwaway/steps4to7/fix_remit.py draft` and `apply`, by the Dec 21 fix rule in `studies/rq1-throwaway/steps4to7/v0.5-results-template.md`) and the final `steps4to7.py --report`.

## Files

| Path | What it is |
|---|---|
| `round/` | The v0.5 round D5H: owner.json, remit-owner.json, steps.md, key.json, scorer.md, prereg.json (brief.md and hashes come from `prepare`) |
| `build_cases.py` | Case file, training ranges, the `training_ranges` line, `reference.remit.json` |
| `reference-reviewer.json` | My reading of steps 1 to 3, the dry run's reviewer part and the reference `fix_remit.py draft` diffs against |
| `steps4to7.py` | Steps 4 to 7 on DrivAerML from each run's REMIT, raw and fixed, the verdict parts and a tolerance sweep |
| `cases/` | `drivaerml.csv` after `build_cases.py` (CC BY-SA 4.0) |

No paid API is called by anything here except `uqais-blind round` without `--dry-run`.
