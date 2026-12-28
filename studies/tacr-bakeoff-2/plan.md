# More datasets for TACR against UQAIS: plan

Written and committed before any surrogate was trained on these sets and before any score was computed. The commit time is
the time stamp. Asked for by the maintainer, December 27, 2026: more example datasets to compare the two.

**A clean test, with limits.** None of the twelve sets was scored in this project before. The planner had read the first
bake-off's scores and the fix trial's group results, but no result on these sets. Only inputs, group counts and the range of
each answer were looked at. The whole chain was debugged on made-up numbers (`demo_check.py`). Nothing changes after the
first score is read. Anything added later is marked.

## Methods, all frozen

| Name | What it is |
|---|---|
| uqais | UQAIS v0.6, `select_router`, imported and not edited |
| tacr | our rebuild, `../tacr-bakeoff/tacr.py`, not edited, scale trained on the surrogate's own training cases from its last hidden layer, as in the paper's fixed-surrogate set-up. The jointly trained form is not run: it moved under 1 point last time |
| plain | split conformal, one bound for all |
| table | UQAIS's one-entry table at 95% |
| fix-free, fix-inside | the two arms of `methods/fix2.py`, exactly as saved |
| fix-groups | `methods/fix3.py`, exactly as saved. `fixes.py` swaps only its loader lines in memory; `check_fixes.py` shows the same output as the script |

`bake2.py` is a copy of the first `bake.py` with the loader changed and the fix arms added.

## Sets

| Set | Field, truth | Cases | Groups and edges | Tolerance and its source |
|---|---|---|---|---|
| windsor | car body drag, high-fidelity flow solver (WindsorML, CC BY-SA) | 355 | ride height, thirds of its 10 to 200 mm range | 10 counts, **borrowed** from the DrivAerML study, same authors and quantity |
| ship | hull resistance, L2-Sea potential flow solver (DTMB 5415, CC BY 4.0) | 377 | Froude number, thirds of 0.25 to 0.41 | 3.5%: the data's own notes put this grid 3.5% from the next finer one on average |
| fan | fan blade efficiency, Rolls-Royce Hydra solver (shared with permission, no licence stated) | 1,406 | blade A, B, C | none: the unit of the answer is not published. Limit question only |
| wind | floating turbine tower-base fatigue load, NREL FAST (CC BY 4.0) | 50,000 | wind speed, equal-chance thirds | 26%: two standard deviations of the scatter between turbulence seeds, 0.13 for the tower, Thomsen 1998 |
| building | house energy use per area, EnergyPlus (Ali 2024, CC BY 4.0) | 49,298 | boiler or heat pump, efficiency edge at 1 | 5%: ASHRAE Guideline 14, bias limit for a calibrated model |
| bwr | reactor micro-core multiplication factor, core simulator (pyMAISE, CC BY 4.0) | 2,000 | control rod position, thirds of 0 to 47 | 300 pcm (0.003): target accuracy for a light-water small reactor, OECD NEA WPEC SG46 paper |
| rod | rod ejection peak power, PARCS (pyMAISE, CC BY 4.0) | 2,000 | rod worth over delayed neutron share, thirds of its range | none found. Limit question only |
| chf | critical heat flux in tubes, lab tests (NRC table behind the 2006 look-up table; public record, the mirror states no licence, so the file is not copied here) | 24,579 | pressure, thirds of 0.1 to 20 MPa | 10%: labs agreed "within 10 percent", NUREG/KM-0011 section 2.4 |
| methane | methane ignition delay, shock tube tests (ChemKED, CC BY 4.0) | see `sizes.txt` | pressure, thirds of its log range | 20%: two standard deviations, the database's most common stated value is 10% |
| column | concrete-filled steel tube strength, lab tests (Denavit database, CC BY 4.0) | 1,211 | short or long, length over diameter 4, the edge of the Eurocode 4 comparison paper | 24%: two standard deviations of test over Eurocode 4, 0.120 over 1,027 tests, J. Civil Eng. Manag. 2010 16(2) |
| concrete | concrete strength, lab tests (Yeh 1998, UCI, CC BY 4.0) | 1,030 | age: to 7 days, 8 to 28, over 28 | 14%: ASTM C39, most that two labs should differ |
| noise | airfoil noise level, NASA wind tunnel (UCI, CC BY 4.0) | 1,503 | angle, thirds of 0 to 22.2 degrees | 3 dB: error bar used for trailing-edge noise data in the BANC-III benchmark, DLR 2015 |

Rules used for every set. A tolerance is a number from the source. Where the source gives a standard deviation, the tolerance
is two of them, because a tolerance is a limit that nearly all cases should meet. Where the source gives a limit, it is used as
printed. A group edge is physical where there is one; otherwise thirds of the range. An answer with a percent tolerance, and the
rod set, is worked in log10. A positive input that spans more than 10 times enters as log10.

Cleaning, from inputs or the source's own notes only: 7 failed ship solves its notes list; methane entries whose temperature is
under 500 K, which are the gas before compression (all the compression machine entries). The heat flux set uses inlet conditions
only, because its outlet quality already contains the answer.

Left out, and why:
- LS89 turbine blade, RAE 2822, transonic airfoil shapes, op-amp, control-drum reactor, BISON fuel: no named variable that splits cases, only shape or coded numbers.
- NACA 2412 flapped airfoil: same solver and answer as our airfoil example.
- OpenFAST inflow set (300), yacht hulls (308), hydrogen combustor (175), powder bed stress (120), Hall thruster (440, no group): too few cases or no group.
- Centrifugal fan (504 runs): only 24 designs, 21 runs each, and the file does not say what differs between the 21.
- Alloy strength (MPEA): mixed processing and phases, and no sourced tolerance found.
- UCI energy efficiency: 12 building shapes only, and buildings are already in.
- Rectangular tube columns: a near copy of the round ones.
- Reinforced concrete beam repository: no licence.
- Closed-form sets in the as-data-sets collection: a formula, not a solver or a test.
- Sets on Zenodo, Hugging Face, Mendeley, Kaggle, UCI's own site: this machine cannot reach those hosts. Mirrors on GitHub were used where one exists.

## Two set-ups per set

1. **Same mix.** A random half trains the surrogate (at most 1,500). 30% is the method pool (at most 600). The rest is the test (at most 1,000).
2. **Gap.** The same split, but the last group's cases are taken out of the training half. Pool and test stay the same. This is what most of our old
   examples look like: use reaches past what the surrogate was trained on.

Surrogate: the first bake-off's small network (3 layers of 64, 200 epochs), seeds 42, 123, 456, 789, 1011, each with 100 deals of the remaining cases into pool
and test. 500 cuts. UQAIS and the fixes split the pool 35/40/25 into build, bound and kept back; the fixes certify on bound plus kept back, as they
do when test cases are fresh. TACR and plain calibrate on the whole pool.

UQAIS declaration: box = training range of each input, a case on the top edge counts as inside; one edge variable, the one in the table. All known at use.

## Questions, limits, scores

As in the first plan. Limit = 70th percentile of the surrogate's training answers (TACR's own rule); 50th and 90th also run. Tolerance as above.
The fixes answer only the tolerance question. Scores: share sent; wrong side and unsent over all cases; over tolerance among trusted; broken promises; every
group's rate.

## Verdict rule

- An arm counts only if its mean error is inside 10% (wrong and unsent for the limit, over tolerance among trusted for the tolerance) and it sends at most 99%.
- The winner sends the fewest. Within 1 point is a tie. If none counts, nobody wins.
- A **bad group** is one with at least one trusted case per cut on average and more than 10% of its trusted cases wrong. It does not change the winner but is always
  printed beside it.
- The headline count is TACR against UQAIS, new sets, same mix and gap shown apart. Old examples are counted apart, never mixed into the clean count without saying so.
- A gap that differs in sign between surrogate seeds is called unclear.

## Fixes on the old examples

`old_fixes.py` runs the three fix arms on the ten old examples (first 150 cuts, as in the trial). Not blind.

---

# Amendments, all made before any score was read

Dated December 28, 2026, UTC. The text above is the first plan (local commit 0c7247d), kept as it was except for one reworded sentence on who
asked. Where the amendments differ from it, they win.

## What had already run

Runs on the twelve sets had started under the first plan. They were stopped at 04:32 UTC. No output was opened. The log holds only set names, seed
numbers and the word "done". Outputs existed for windsor, ship, fan, wind, building, bwr and rod, in both set-ups. For chf two surrogate seeds had
run and nothing was saved. methane, column, concrete and noise had not started. All outputs were deleted unopened, wind included. Surrogates are never
saved. Wind is run again, from the same frozen code and seeds, after the pull request with this text is open.

## Amendment 1: the method gets a version

The arm called fix-groups is now UQAIS v0.12 candidate, `docs/protocols/uqais-v0.12.md`. The code is unchanged. The headline becomes TACR against
v0.12 on the tolerance question. TACR against v0.6 stays as the second line. v0.12 gives no bound, so the limit question stays TACR against v0.6.

## Amendment 2: one set this round

Only **wind** is scored, in both set-ups. The other eleven stay unscored, so that a later version can be tested on data nobody has scored.

Wind was picked from inputs and counts alone: an engineering simulation, 50,000 cases, a physical group and a published tolerance. Per cut, 390 certifying
cases fall in three wind groups, about 130 each, against the 39 a group needs when three are tried.

Two weak points, known before scoring:

- The tolerance comes from another machine. Thomsen 1998 gives a scatter of about 0.13 for the tower load of a 1.5 MW land turbine over ten-minute runs. The set is a
  floating turbine. No source for its own scatter was found.
- Each case is one ten-minute run with one draw of turbulence. Part of the error is that scatter, which no surrogate can predict.

The verdict rule stays. The verdict is for this set only. One set cannot say which method is better in general. Bad groups are printed for TACR, v0.12 and v0.6.
The fix-free, fix-inside, table and plain arms still run and are printed as background. The ten old examples are not rerun.

## The reserve

windsor, ship, fan, building, bwr, rod, chf, methane, column, concrete, noise. For each of these the inputs, the group counts and the range of the answer have been
looked at. No surrogate error and no method score has. fan and rod have no sourced tolerance yet, so they cannot test v0.12.

## After scoring

No change to v0.12 after the wind scores are read. A change makes a later version, tested on a set from the reserve.
