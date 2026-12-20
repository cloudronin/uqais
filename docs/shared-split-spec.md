# Spec: one shared split for every method, and the repo refactor for the surrogate track

Status: ready for a build session · Written 2026-12-20 · Owner: Vishnu Vettrivel

First session: "UQAIS real test · Fix the split for every method before any test data is touched", Sun Dec 20, 9:00 to 10:00 AM PT.

## What this protects

One question: **can a reader believe a test or holdout result was not tuned on the cases it is judged on?** Every rule below serves that question. Where a line is only tidiness, it says so and is marked as a default.

The answer has to be structural. The split is fixed by a rule nobody picks, committed and hashed before any test case is scored, and the code that scores a method refuses to show it kept-back answers until the method's own decisions are written down.

## Decisions this spec builds in (Vishnu's, Dec 19, 2026)

| Decision | His words or source |
|---|---|
| One shared split for every method: the derived router, the one-entry table, the tree-based learner, the learned error predictor, the random search control, the Luminary rebuild and the random-runs reference all use the same build, bound and kept-back cases | Proposal "What UQAIS is: one proposal", accepted Dec 19 |
| Dev = NACA pipe and DrivAerML. Test = cold plate, SuperWing with AeroTransformer, CarBench. Holdout = race car | Proposal split table |
| The race car carries the bound claim and the head-to-head with the Luminary rebuild. Public sources are case studies, not bound evidence | "the rest of the cases act as case studies to demonstrate the method works not for bounds" |
| Race car shapes are algorithmic. Check shapes sit inside the training region, at its edge and outside it. Generator settings and seed are fixed before the Jan 30 freeze; shapes are generated and run only after it | "the race car build is algorithmic so i can generate as many shapes as i want" |
| Check-set size comes from a power check for a 10% gap | Jan 10, 1:30 PM race car session |
| A win is judged on test and holdout only | Proposal, pass rules |
| A bounded route needs at least 29 bound cases (90% coverage at 95% confidence). Fewer means the route is unbounded and goes to the solver | Dec 19 defaults, "anything we put down is a guess" |
| Inside each surrogate, three parts: **build** (set guard thresholds, draw routes), **bound** (learn each route's bound), **kept-back** (scored once, route by route). No case in two parts. The surrogate's own training cases are in none of them | Proposal, "Within each surrogate" |

## Defaults set here, yours to change

These are guesses fixed before scoring. Change any of them before the split is committed; after that, a change is a new split version.

| Default | Value | Why this value |
|---|---|---|
| DrivAerML part sizes | 50 build, 60 bound, 35 kept-back, stratified by the authors' in-range and out-of-range labels: in-range 17, 20, 11; out-of-range 33, 40, 24 | Your guess, confirmed against the data: the 145 held-out cars are 48 in range and 97 out of range (`studies/drivaerml/split.json`, branch `study/drivaerml-domain-check`), and 50 + 60 + 35 = 145. Corrected in one way: stratified, so both kinds of car land in every part |
| Public sources other than DrivAerML | Each case falls in build with chance 0.35, bound 0.40, kept-back 0.25, by a per-case hash (rule below) | Same shape as the DrivAerML guess |
| Race car build and bound pool | Reuse the Dec 6 plan's held-out cases (48 `test_in`, 40 `test_out` in `design.csv`) plus 48 new edge cases. Within each stratum, the first third by hash order go to build, the rest to bound: build 45, bound 91 | 91 bound cases allow up to three routes of 29. Cost: 48 CFD runs on top of the Dec 6 plan of 280, plus the check set |
| Race car strata | Inside: every parameter in the central 80% of its training range. Edge: one parameter within 10% of its range of a training limit, on either side; the rest inside. Outside: front ride height in its out-of-range band (15 to 25 mm), the rest inside the training box | Inside and outside follow the Dec 6 plan; the edge band width is a guess |
| NAFEMS sessions that touch test data (cold plate Dec 20 10 AM, AeroTransformer Dec 21 11 AM) | Cold plate: report only the aggregate R² and RMSE over the 400 runs, never per-case errors. AeroTransformer: run the one wing from the **build** part | Keeps kept-back answers unseen before the Feb 6 frozen run, at no cost to the NAFEMS work |
| Dev kept-back cases | May be reused as search fitness | Dev is already seen. That is why dev numbers are never reported as evidence |

## Two kinds of split rule

**Fixed lists**, where every case is known today (DrivAerML, the pipe, the race car). Sort the cases in each stratum by `SHA-256(salt + source + ":" + case_id)`, then cut by the quotas. Exact sizes. Nobody picks a case.

**Per-case hash**, where the case list is not pinned yet (cold plate, SuperWing, CarBench, generated variants). Compute `u = int(SHA-256(salt + source + ":" + case_id)[:16], 16) / 2**64`. `u < 0.35` is build, `u < 0.75` is bound, the rest kept-back. A case's part depends only on its own ID. So the rule can be committed now, before the ID list arrives, and adding or dropping cases later never moves another case.

Salt for both: `uqais-split-v1:`. Where cases share a group (all flow conditions of one SuperWing wing; all variants scoring the same solver case), hash the **group ID**, so a group lands in one part.

## Files to commit

All under `studies/splits/`, in one commit, before 10:00 AM on Dec 20 for the cold plate at least (order below).

| File | What it holds |
|---|---|
| `README.md` | This spec's rules in one page, and the commands |
| `rules.json` | Version `split-v1`, salt, part names, the per-case fractions, the 29-case route minimum, the stratum definitions, the date |
| `<source>.json` | One per source: `pipe`, `drivaerml`, `coldplate`, `superwing`, `carbench`, `racecar` |
| `racecar-holdout.json` | Generator settings and seed for the check shapes (below). No shapes |
| `touched.jsonl` | Append-only log of every time a test or holdout case's answer is read before its scheduled run |
| `MANIFEST.sha256` | `sha256sum` of every file above except `touched.jsonl` and itself |

Code (new): `src/uqais/splits.py` with `derive`, `check`, `load` and `log_touch`, and `tests/test_splits.py`. Command: `python -m uqais.splits check`.

### `<source>.json` format

```json
{
  "version": "split-v1",
  "source": "drivaerml",
  "role": "dev",
  "evidence": "case_study",
  "unit": "car",
  "group_key": null,
  "rule": "fixed_lists",
  "universe": {
    "description": "held-out cars of the authors' geometry split",
    "pinned_from": "studies/drivaerml/split.json at commit d112e63",
    "sha256": "..."
  },
  "excluded_training_ids_sha256": "...",
  "strata": {"in_range": {"build": 17, "bound": 20, "kept_back": 11},
             "out_of_range": {"build": 33, "bound": 40, "kept_back": 24}},
  "parts": {"build": ["run_..."], "bound": ["run_..."], "kept_back": ["run_..."]},
  "status": "materialized",
  "seen_before_split": "all 145 errors were read in the Dec 11 guard study; kept-back is not blind"
}
```

For a per-case-hash source with no ID list yet, `rule` is `"per_case_hash"`, `parts` is empty, `status` is `"rule_only"`, and `universe.description` says what will be listed. The session that first downloads the IDs materializes the lists by running `derive`; `check` then confirms every listed case sits where the rule puts it.

## How each source is split

| Source | Role, evidence | Cases (unit) | Excluded as training | Strata | Rule | Due before |
|---|---|---|---|---|---|---|
| Cold plate (Univ. of Arkansas, 2,000 Fluent runs) | Test, case study | Runs 1601 to 2000 for sure; runs 101 to 1600 only if Investigation item I1 shows the maker's model never trained or tuned on them | Runs 1 to 100 | None | Per-case hash | **Dec 20, 10:00 AM** |
| SuperWing with AeroTransformer | Test, case study | The published 10% test split, plus the 288 CRMpert wings as a separate stratum, by wing shape | The 90% training split; CRMpert too if I2 shows the checkpoint was fine-tuned on it | `in_envelope`, `crmpert` | Per-case hash on wing ID | Dec 21, 11:00 AM |
| CarBench on DrivAerNet++ | Test, case study | The 1,154 test cars; one split shared by all nine models | 5,819 training cars; the 1,148 validation cars if any model used them to pick a checkpoint | None | Per-case hash on car ID | Dec 21, 9:00 AM check fills the IDs or drops CarBench |
| DrivAerML, his own DoMINO | Dev, case study | 145 held-out cars | 339 training cars | Authors' `in_range` 48, `out_of_range` 97 | Fixed lists, 50/60/35 | Dec 21, 4:00 PM (Baselines 1) |
| NACA pipe, PhysMAP Gaussian process | Dev, case study | 45 entrance rows | 40 fully developed rows | By Reynolds number, 9 rows each: 3 build, 4 bound, 2 kept-back | Fixed lists: 15, 20, 10 | Dec 21, 4:00 PM |
| Generated variants (Jan 1 to 7) | Dev, case study | Each variant's rows it never trained on | Each variant's training rows | As its parent source | Per-case hash, salt `uqais-split-v1:variant:<parent>:` | Jan 7, 2:30 PM |
| Race car | Holdout, bound claim and Luminary head-to-head | Build and bound: 48 `test_in` + 40 `test_out` + 48 new edge cases. Check: new shapes, after the freeze | 192 `train` cases of `design.csv` | Inside, edge, outside | Fixed lists for build and bound; check shapes by stream (below) | Before Feb 1 (first batch check) |

Two notes the build session should write into the files:

- **The pipe cannot carry a bound.** 20 bound cases is under 29, so every pipe route prints as unbounded. It still shows the unbounded path and the derivation. That is its job as a case study.
- **DrivAerML's kept-back cars are not blind.** The new split is drawn fresh and does not reuse the Dec 11 halves of 72 and 73. Record the overlap with those halves in the file.

### Race car check shapes: what goes in `racecar-holdout.json`

Nothing is generated now. The file fixes only what makes the shapes reproducible and unpickable.

- **Seed**, derived, not chosen: `int(SHA-256("uqais-racecar-holdout-v1")[:8], 16)`. Each stratum uses `seed + k` for k = 0, 1, 2.
- **Sampler**: scrambled Sobol (`scipy.stats.qmc.Sobol`, `scramble=True`), one stream per stratum, scaled to that stratum's bounds. Use the first N points in stream order. Pin the scipy version (`1.18.1`, as the README does).
- **Stream length**: 256 per stratum, fixed now. The Jan 10 power check sets N; it takes the first N of each stream and cannot pick shapes.
- **Strata bounds**: inside, edge and outside as in the defaults table, taken from `carscript/dims.py` `PARAMS` at the commit named in the file. Edge rotates the shifted parameter in stream order across the parameters that have room (I6).
- **Replacement**: a shape the preflight rejects on validity is replaced by the next unused point of the same stream, as `design.py` does for its reserve. Rejections are logged.
- **Pins**: the commit of `design.py` and `carscript/` (branch `study/racecar-h0`, head `d97272b` today), and the generator script's own SHA-256.
- **Gate**: the generator refuses to write shapes unless `studies/splits/freeze.json` exists with the procedure's freeze commit and a date on or after 2027-01-30.

## Hashing and freeze checks

1. Commit `studies/splits/` with `MANIFEST.sha256`. Put the manifest's own SHA-256 into `SPLITS_V1_SHA256` in `src/uqais/splits.py`. A test compares the two, so any later edit to a split shows as a failing test and a visible diff.
2. Push, open the PR, and hand Vishnu the tag command: `git tag -a splits-v1 -m "Shared split v1" <sha> && git push origin splits-v1`. Sessions cannot push tags.
3. Every later scoring run prints the manifest hash and the split version at the top of its output, and refuses to run if they differ from `SPLITS_V1_SHA256`.
4. A later session proves nothing moved with: `python -m uqais.splits check` and `git log --format='%H %ad' -- studies/splits/`. After the split commit, the only allowed changes are appends to `touched.jsonl` and the materializing commits for `rule_only` sources, which `check` confirms follow the rule.
5. **Predictions before answers.** `uqais.splits.load(source, part="kept_back")` returns inputs only. The answers come from `score(source, predictions_path)`, which requires a predictions file with a decision for every kept-back case (route, sent to solver or not, bound), hashes it, writes the hash to the result, and only then joins the answers. Build and bound parts return answers freely.
6. **Touch log.** Any read of a test or holdout answer outside `score` goes through `log_touch(source, part, case_ids or count, purpose)`. The Dec 20 cold plate and Dec 21 AeroTransformer sessions each add one line.

## Tests that must pass

| Test | What it checks |
|---|---|
| `test_no_case_in_two_parts` | Every source, every part pair |
| `test_no_training_case_in_any_part` | Against each source's training list (or its hash) |
| `test_rederive_matches_committed` | `derive` reproduces every materialized file byte for byte |
| `test_manifest_and_pin` | `MANIFEST.sha256` matches the files; `SPLITS_V1_SHA256` matches the manifest |
| `test_per_case_rule_is_stable` | Adding or dropping cases never moves an existing case |
| `test_quotas` | DrivAerML 50/60/35 with the strata above; pipe 15/20/10; race car bound at least 87 |
| `test_kept_back_answers_gated` | `load(..., "kept_back")` has no answers; `score` refuses without a complete predictions file |
| `test_holdout_generator_gated` | The race car check-shape generator refuses without `freeze.json` |
| `test_seed_is_derived` | The seed equals the hash of the fixed string |
| existing suite | `python -m unittest` still passes; no demo under `examples/` changes |

## Done-gate

- [ ] `studies/splits/` committed and pushed, with `coldplate.json` in it **before 10:00 AM Dec 20**.
- [ ] `python -m uqais.splits check` and `python -m unittest` pass.
- [ ] PR open with the manifest hash and every investigation-item finding in its description; tag command handed over.
- [ ] Commit hash ready for tracker row 274.
- [ ] Any source still `rule_only` is listed in the PR with the session that will fill it.

## Hours (paired with Claude Code)

| Piece | Estimate | Must land by |
|---|---|---|
| `rules.json`, `coldplate.json`, manifest, minimal `check` | 0.5 h | Dec 20, 10:00 AM |
| DrivAerML, pipe, SuperWing and CarBench files | 0.5 h | Dec 21, 9:00 AM |
| Race car build/bound lists and `racecar-holdout.json` | 0.5 h | Before Feb 1 |
| `load` gating, `score` stub, touch log, all tests | 0.75 h | Dec 21, 4:00 PM |
| Total | about 2.25 h | |

The calendar slot is 1 hour. That is not the real constraint: only the cold plate has to land before 10:00 AM Dec 20. Everything else can finish in the same sitting or before the session that first reads it, as the last column shows.

## Investigation items: confirm first, record in the PR

| Item | What to confirm | If it fails |
|---|---|---|
| I1 | Cold plate: which runs trained or tuned the maker's POD-NN (the card names runs 1 to 100 and tests on 1601 to 2000); the dataset's case-ID naming; a file listing to pin by SHA-256 | Use runs 1601 to 2000 only |
| I2 | SuperWing: where the published split file lives and its hash; whether the released AeroTransformer checkpoint was fine-tuned on CRMpert | If fine-tuned, CRMpert is excluded as training |
| I3 | CarBench: split files and held-out truth are public (the Dec 21 check); whether any model used the validation cars to pick a checkpoint | Mark CarBench dropped in `carbench.json` |
| I4 | Pipe: the entrance row IDs from the pinned physmap runner file; whether any NACA rows exist beyond the 85 | Use the 45 rows |
| I5 | Race car: no `test_in` or `test_out` case of `design.csv` has been run or scored yet (the H0 gates used named cases) | List any that were in `touched.jsonl`; they keep their part, labeled |
| I6 | Race car: which parameters can go 10% past a training limit and still pass preflight and the legality audit (front flap max of 22° comes from D-102) | Drop that parameter from the edge rotation and record it |
| I7 | Race car folder licence (PolyForm Noncommercial and CC BY-NC) covers `racecar*.json`; add `.license` sidecars as `design.csv` has | Keep race car split files under `studies/racecar/` instead |
| I8 | Scrambled Sobol with a fixed seed gives the same points on the pinned scipy | Pin the version in `rules.json` and test it |

## Part 2: the repo against the surrogate track

The new track is the method that derives a router for an engineering surrogate and bounds each route, judged on solver runs against the error bound. The repo on `main` (`0def4ef`, v0.1.0) was built for the six-step framework across surrogates, ML models and agents.

### What already fits

| Piece | Where | Use in the new track |
|---|---|---|
| Declared quantity of interest and context of use | `src/uqais/contract.py` | The declared use that fixes the threshold by risk tier |
| Model error against independent reference, with training-row IDs and a contamination check | `src/uqais/validation.py`, `docs/model-error-method.md` | Template for per-case receipts with a part label |
| Signed bundles and `verify` through UofA | `src/uqais/cli.py`, `examples/model-error/` | The record a frozen run leaves |
| PhysMAP runners (closure flag and Gaussian process on NACA) | `contract.py` pins, `examples/surrogate/`, `examples/model-error/` | The pipe dev source; the closure flag is a default guard |
| DrivAerML pipeline, frozen split with hashed selection and `--check`, guard candidates | Branches `study/drivaerml-e0` (PR #15) and `study/drivaerml-domain-check` (no PR) | Dev source; `freeze_split.py` is the pattern `uqais.splits` copies |
| Race car generator, CFD and design plan | Branch `study/racecar-h0` (PR #19) | The holdout |
| Claims ledger | `studies/claims-ledger.md` | Prior art rows for the new claim |

### What no longer serves it (agent track and the old six steps)

Nothing here is deleted. It moves out of the headline and into a lower-priority area.

| Piece | Where |
|---|---|
| Live-agent runs and VetoWorld cleanup | `src/uqais/live.py`, `src/uqais/cleanup.py`, `examples/cleanup/`, `examples/agents/`, `tests/test_live.py`, `tests/test_cleanup.py` |
| Agent task-population design (36 × 157) and τ-bench inventory | `src/uqais/population.py` headline use, `src/uqais/bound.py`, `studies/designs.csv`, `studies/compare_designs.py`, `studies/compare_mcleod.R`, `studies/retail*`, `studies/task-candidates.md`, `studies/results.md` |
| Agent certification design | `docs/cli-design.md` |
| Six-step table, runner table, roadmap M1 to M3, agent sections | `README.md` |
| Packages F (SHIFT-Wing) and G (blood flow) | `docs/preprint-readiness-spec.md` |
| Open agent PRs | #20 action boundary, #21 Inspect and AuthZEN, #22 and #23 DAG verifiers |

`population.py` and `bound.py` keep working for the PhysMAP closure-flag demo; they are not the per-route bound.

### What is missing

No shared split, no case table across sources, no common interface for a method, no per-route bound, no scorer for the solver-runs curve, no variant generator, no search harness, no freeze gate.

### Refactor steps, in dependency order

| Step | What | Depends on | Lands in session | Estimate |
|---|---|---|---|---|
| R1 | `uqais.splits` and `studies/splits/` (Part 1) | Nothing | Dec 20, 9:00 AM | 2.25 h |
| R2 | Bring the study branches onto `main`: merge PR #15, rebase `study/drivaerml-domain-check` on it (they part at `a038bf5`), then PR #19. Until then R1 pins their files by commit | R1 not blocked | Dec 21 or 22, before Baselines 2 | 1 h |
| R3 | `uqais.cases`: one adapter per source that writes a common case table (`case_id, part, inputs…, qoi_reference, qoi_predicted, guard scores…`) | R1, R2 | Dec 21, 4:00 PM (Baselines 1) | 1.5 h |
| R4 | `uqais.methods`: one interface, `fit(build, bound)` then `decide(kept_back inputs)` returning route, sent to solver, bound. One-entry table and random reference first | R3 | Dec 21, 4:00 PM | 1 h |
| R5 | `uqais.route_bound`: per-route bound from bound cases, 29-case minimum, unbounded label | R3 | Dec 22, 3:00 PM (Baselines 2) | 1 h |
| R6 | `uqais.score`: predictions-before-answers scorer, the solver-runs curve per tier threshold, the 10% rule with a resampling interval | R4, R5 | Dec 26, 4:00 PM and Jan 2 | 1.5 h |
| R7 | Remaining baselines on R4: tree-based learner, learned error predictor, random search control, Luminary rebuild | R4 to R6 | Dec 22, Dec 26 | Inside those sessions |
| R8 | Variant generator under `studies/variants/`, using the variant split rule | R1, R3 | Jan 1, 4, 7 | Inside those sessions |
| R9 | Search harness that can only load dev parts; `freeze.json` writer | R6, R8 | Jan 16 | Inside that session |
| R10 | Park the agent track: move agent modules and studies under an `agents` area with imports kept working, mark PRs #20 to #23 as parked in the README, mark packages F and G superseded | R1 | Any time | 1 h |
| R11 | README and `CITATION.cff` rewrite around the router and per-route bound. The first line waits on the Dec 26 decision | Dec 26 decision | After Dec 26 | 0.5 h |

R3 to R6 total about 5 hours and sit inside baseline sessions that were sized for scoring, not for building the harness. Those sessions run tight.

## Out of scope for the build session

- Downloading any test answers beyond what the investigation items need.
- Generating or running any race car check shape.
- Changing the calendar, tracker, proposal or deck.
- Closing PRs, deleting branches or removing code.

## Amendment, 2026-12-20: the race car follows the race car experiment design

Vishnu adopted the [race car experiment design](race-car-experiment-design.md) on Dec 20, 2026, with four changes: at most two primary route claims, a hidden-variable region, CFD time per case measured before the Jan 10 sheet, and downforce area in m² as the quantity. This amendment changes the race car only.

**What does not change.** The public-source splits (pipe, DrivAerML, cold plate, SuperWing, CarBench), their rules, `rules.json` entries, the salt, the per-case fractions, `uqais.splits` and the scorer stay exactly as committed in split v1. Nothing already built has to be redone.

**What changes for the race car.**

| Item | Split v1 (committed) | Now |
|---|---|---|
| Zones | Inside, edge, outside | Inside, edge, below range, plus a hidden-variable region. "Outside" is the below-range band (front ride height 15 to 25 mm), so its cases keep their meaning |
| Edge | One parameter within 10% of a training limit, either side | Inside the box near a limit, because preflight check P1 refuses any value past a limit except front ride height (item I6). The number is Vishnu's to sign before the sheet |
| Sizes | 45 build, 91 bound, 48 new edge cases, 256-point stream per zone | **Wait on the Jan 10 feasibility sheet.** The sheet sizes training, build, bound, demos and the check for route coverage and paired savings together |
| Route claims | Up to three routes of 29 | At most two primary routes, named before Jan 10, α = 0.05/R per route |
| What the file records | Parts, strata, pins, seed rule | Also the signed use, quantity (downforce area, m²), units, threshold **T**, shape ranges per zone, mixture weights, grouping (sibling variants, repeated solves and mesh refinements stay identified and never count as separate check units) and every seed |
| Roles | Training, build, bound, kept-back | Also demos and pilot cases as their own roles, with who may see outcomes and when |

**The race car numbers in this spec that now wait on the Jan 10 sheet:** the 45 build and 91 bound cases, the 48 extra edge runs, the 256-point stream per zone, the "bound at least 87" quota test, and the "up to three routes of 29" note. Until the sheet, `studies/racecar/racecar.json` v1 stands as committed. No race car case has been run or scored (item I5), so re-cutting it is clean.

**How the race car file changes.** After the Jan 10 sheet and before any race car CFD for build, bound or check cases, commit a race-car-only version with the new zones, sizes and fields, its own manifest entry and a bumped pin. Record it as a dated change in `racecar.json`, not a silent edit. The check shapes are still drawn only after the Jan 30 freeze, from `racecar-holdout.json`. That file is not written yet (I6 and the hidden-variable setting are open).

**Budget fact behind the change.** For 80% power at a true coverage of 97%, a route needs 76 check cases at R = 1 and 100 at R = 2 (exact one-sided binomial, checked Dec 20). The only race car timing in the repo is development runs of about 2 hours each on the Mac mini; the H0.7 timing at the batch mesh has not run.
