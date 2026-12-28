# CRM drag replay · plan, and the part that runs today

**Parked after the MVP. Free, no new CFD, no spending.** This is the test plan for the
descriptive replay that the [ONERA CRM review](../onera-crm.md) left open. It also holds
the results of every step that could run on the [NASA Test 197 files](../nasa-ntf197/README.md)
alone. Written 27 December 2026 against main at `42fb29c`.

**What ran today.** The whole replay script ran end to end on 255 NASA tunnel points
used as a stand-in case table. At 1, 5 and 7 drag counts every method sent every
kept-back point back to the reference in all 500 cuts. The stand-in surrogate is good to
3.3 counts (90th percentile) at or inside 3 degrees, but that band holds about 21 bound
cases and one route needs 36. The same shortage is likely on ONERA's list. One small
file on 4 January settles it before any large download.

**What did not run.** The replay itself. It needs ONERA's drag values, and ONERA's
repository is down until 4 January 2027 with its licence terms unread.

The rehearsal numbers describe a small surrogate of tunnel data against tunnel data.
They say nothing about ONERA's solver, a surrogate of it, or the aircraft.

## What the method is asked

On ONERA's 312 public cases, with one drag surrogate fitted on half of them and frozen:

1. Which of the other cases can the surrogate answer within the tolerance of ONERA's
   own drag value, and which must go back to the solver?
2. Does the router that UQAIS derives from the declaration send fewer cases back than
   one table over the whole training box?

This is the question the [DrivAerNet++ study](../../../studies/drivaernet/README.md)
asked of cars, moved to one aircraft shape across Mach, angle and pressure. The 156
competition test cases stay sealed and are never read.

The review proposed keeping only the cases within ±3 degrees. This plan keeps every
public case and lets the router cut at 3 and 10 degrees. The sizing below shows the
inner band alone is unlikely to hold a route.

## What is declared before any answer (steps 1 to 3)

Each entry names where it comes from. Nothing here was tuned on a result.

| Item | Value | Source |
| --- | --- | --- |
| Quantity | Drag coefficient CD of the wing, body, pylons and nacelles. One count is 0.0001 | [ONERA CRM review](../onera-crm.md) |
| Error | Absolute, surrogate minus reference, in counts | [v0.7](../../protocols/uqais-v0.7.md) step 1 |
| Coverage and confidence | 90% at 95% | README, "Size the bound cases each route needs" |
| Selection rule | v0.6 fill-in, with the one-entry table kept as a candidate | [steps 4 to 7 runner](../../../studies/rq1-throwaway/steps4to7/run.py) |
| Surrogate | The repository's small Gaussian process, settings copied unchanged. Inputs Mach, angle and log pressure | `fit_gp` in [build.py](../../../studies/rq1-throwaway/build.py) |
| Table's range | Least and greatest value of each input over the training cases | [DrivAerNet++ registration](../../../studies/drivaernet/prereg.md) |
| Angle bands the router may cut on | At or inside 3 degrees. Over 3 and under 10. 10 and over | Peter et al., [arXiv 2505.06265](https://arxiv.org/abs/2505.06265), sections 2.4 and 3 |
| Mach or pressure cuts | None | No source read here gives one |
| Surrogate's share of the cases | Half, by hash order | Sizing below |
| Method pool parts | 35% build, 40% bound, the rest kept back, halves up | [Shared split spec](../../shared-split-spec.md) and the DrivAerNet++ registration |
| Cuts | One recorded cut (rep 0) and 500 more for the headline | DrivAerNet++ registration |
| Reference quality screen | Per-case drag standard deviation over the last 20% of iterations below 0.0001 | Peter et al., section 2.4, which calls this reachable at moderate angles, and the screen the [ONERA CRM review](../onera-crm.md) proposed. It is ONERA's observation, not a validated limit |

### Tolerance

| Tolerance | Role | Source |
| ---: | --- | --- |
| 1 count | Primary if the release gives the solver's own drag per case | "Industry's goal is ±1 drag count": Morrison, Kleb and Vassberg, [Observations on CFD Verification and Validation from the AIAA Drag Prediction Workshops](https://ntrs.nasa.gov/api/citations/20140007308/downloads/20140007308.pdf), section II. Also ONERA's convergence figure above |
| 5 counts | Primary if drag has to be summed from the released surface fields | Peter et al., section 2.6: summing the interpolated fields differs from solver output by 0.0001 to 0.0005. A tighter tolerance would sit under what the reference itself resolves |
| 7 counts | Reported | Same NASA paper, section III.A: about 7 counts between grids with far-field integration, one solver, DPW-IV |
| 20 counts | Reported | Same section: about 20 counts between grids with near-field integration |

The primary is fixed by what the release holds. Nobody picks it after seeing errors.
The two papers were read through a reader pass. Check the quoted lines at source before
this plan is registered.

## The steps, and where each gets its data

| Step | What happens | Needs ONERA | Ran today on NASA files |
| --- | --- | --- | --- |
| 1 Identify | Quantity, error, tolerance, coverage, population | No | Yes. Tables above |
| 2 Characterize | List the public cases. Count them by angle band. Split by hash | Case list | Sizing only. Tunnel envelope listed |
| 3 Screen | A case that misses the quality screen is marked unresolved. It trains nothing, joins no part and is counted by angle band beside every result. It is never scored as a pass or a miss | Per-case drag standard deviation | No. The tunnel table has no such figure |
| 4 Estimate | Fit the surrogate on its half. Freeze it. Compute each pool case's error | Drag per case | Rehearsed on tunnel points |
| 5 Route | Derive the router from the declaration on build cases | Same | Rehearsed |
| 6 Bound | Bound each route on bound cases. Keep the table as a candidate. Check on kept-back cases | Same | Rehearsed |
| 7 Total | Count cases sent to the solver by method. Report bound plus numerical error | ONERA gives no numerical error bound, so the total stays open | Rehearsed. Total not assessed |
| 8 Watch | Not run. A planned grid has no stream of requests to window ([v0.11](../../protocols/uqais-v0.11.md)) | | Not run |
| Physical link | Compare ONERA drag with the tunnel at Mach 0.85, chord Reynolds number five million | ONERA drag at that block, its angles and its reference area | Tunnel side ready. Comparison not run |

## What counts as a pass

| Check | Rule | Source |
| --- | --- | --- |
| Gates | Licence allows the use. Drag per case exists with a stated convention. Every screened or missing case is counted and shown. Any gate missed stops the replay and is reported | [ONERA CRM review](../onera-crm.md), "Conditions for reconsideration" |
| Payoff | At the primary tolerance, the median count that fill-in sends to the solver over 500 cuts is at least 10% below the 95% table's median. No table referrals means no possible saving | DrivAerNet++ registration |
| Never worse | In no cut does fill-in send more judged cases to the solver than its own 97.5% table candidate. A breach is a code fault | v0.6 rule in the runner |
| Coverage | Reported on kept-back cases at the 90% target. No pass limit | README default |

A tie or a loss on payoff is a finding. It is recorded with the counts and the reason.

## What cannot be claimed

- **No bound for future requests.** The cases are a planned grid. Cutting it again does
  not make fresh draws from any request law. Results describe these listed cases only.
- **No independent audit.** Step 6 already uses the kept-back cases for its check, and
  the list is too small to hold a separate audit pool. Kept-back coverage is descriptive.
- **No physical accuracy.** Agreement with ONERA's solver is not agreement with the
  aircraft. The tunnel comparison is unrun, and tunnel drag itself moves 2.3 to 6.7
  counts with the wall correction chosen ([characterization](../nasa-ntf197/characterization.md)).
- **No numerical accuracy.** ONERA's per-case scatter is its own figure. No
  discretization error bound exists across the grid.
- **Drag only.** Nothing about pressure or friction fields, lift or moment.
- **One shape, one small surrogate.** Nothing about another model or geometry.
- **Nothing about the sealed test cases.**

## Sizing · ran today

[sizing.csv](results/sizing.csv) applies the repository's own case rule
(`uqais.route_bound`). Under v0.6 the table needs 36 bound cases. A derived route needs
36, 42, 46 or 49 as the router's half of the miss chance is shared over 1 to 4 pieces.

| Roster | Cases | Surrogate share | Method pool | Build | Bound | Kept back | Table can be bounded | Table and a second route both fit |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| ONERA public | 312 | 1/2 | 156 | 55 | 62 | 39 | Yes | No |
| ONERA public | 312 | 2/3 | 104 | 36 | 42 | 26 | Yes | No |
| NASA rehearsal | 255 | 1/2 | 127 | 44 | 51 | 32 | Yes | No |
| NASA rehearsal | 255 | 2/3 | 85 | 30 | 34 | 21 | No | No |

- **Why half.** At two thirds, mirroring the challenge's own eight-to-four split, the
  pool holds 42 bound cases. That covers the table and leaves no room for any route
  beside it. Half leaves 62. This is a default from the case rule, open to change before
  the ONERA case list is read.
- **A band needs about 90 pool cases to hold one route** (36 bound cases at a 40% share).
- **ONERA's moderate-angle band probably falls short.** The paper gives 12 angles per
  Mach over ±8 to ±15 degrees and does not print them. If they are evenly spaced, 2 to 4
  of every 12 sit at or inside 3 degrees. That is 52 to 104 of the 312 public cases and
  26 to 52 in a half pool. This is an inference. The case list settles it.
- **So the likely outcome is a tie.** Unless the surrogate holds a wide band of angles
  within tolerance, every method sends every case to the solver, as in the rehearsal.

## Rehearsal on the tunnel table · ran today

[replay.py](replay.py) is the replay script. Today it ran on a stand-in table: every
point of the 11 series 12 wing/body/pylon/nacelle sweeps, trips on, tail off, in NASA's
TWICS columns (`MWALL`, `AWALL`, `CDWALL`). The runs and their ranges are in
[tunnel-envelope.csv](results/tunnel-envelope.csv). All sit near chord Reynolds number
five million, so pressure is not an input here. Tunnel points in one sweep are not
separate solver runs. Treat the numbers as a check of the wiring.

128 points trained the surrogate and 127 formed the method pool (44 build, 51 bound,
32 kept back). Fitted kernel: `1.2**2 * RBF(length_scale=[1.55, 0.792]) + WhiteKernel(noise_level=5.93e-05)`.

| Angle band | Pool points | Median error (counts) | 90th percentile | Largest | Bound cases per cut, least to most |
| --- | ---: | ---: | ---: | ---: | --- |
| At or inside 3° | 51 | 1.84 | 3.35 | 39.37 | 14 to 28, median 21 |
| Over 3° and under 10° | 66 | 2.84 | 15.35 | 35.31 | 19 to 34, median 26 |
| 10° and over | 10 | 6.12 | 25.61 | 25.61 | 0 to 9, median 4 |

The 39-count point is Run 69 at −2.87°, at the corner of the training box.

Cuts of 500 in which a method kept at least one of the 32 kept-back points on the
surrogate, with the mean count it sent back to the reference:

| Tolerance | Fill-in | Table at 95% | Table at 97.5% | CART at 95% | Fill-in against the 95% table: fewer, same, more |
| ---: | --- | --- | --- | --- | --- |
| 1 count | 0 cuts, 32.00 | 0, 32.00 | 0, 32.00 | 0, 32.00 | 0, 500, 0 |
| 5 counts | 0, 32.00 | 0, 32.00 | 0, 32.00 | 2, 31.95 | 0, 500, 0 |
| 7 counts | 0, 32.00 | 0, 32.00 | 0, 32.00 | 5, 31.86 | 0, 500, 0 |
| 20 counts | 36, 29.82 | 163, 22.11 | 35, 29.88 | 9, 31.72 | 1, 370, 129 |

- **Payoff: not met at any tolerance.** Every median is 32 of 32.
- **Never worse: held.** Zero breaches in 2,000 cut and tolerance pairs.
- **Why nothing was kept at 5 and 7 counts.** In the recorded cut the band at or inside
  3 degrees passed on build cases. Across cuts it had 14 to 28 bound cases against the
  36 a route needs. The next band was over tolerance itself, so no merge could add
  cases. The method refused for lack of cases, which is its rule.
- **At 20 counts** the 95% table kept points more often than fill-in, because fill-in
  holds its table to 97.5%. Where points were kept, median kept-back coverage was 90.3%
  for fill-in (under 90% in 12 of 36 cuts) and 90.6% for the 95% table (52 of 163).

[Summary and the recorded cut](results/nasa-rehearsal.json) ·
[per-cut ledger](results/nasa-rehearsal-recuts.csv) ·
[stand-in table with predictions](results/nasa-rehearsal-cases.csv)

## Tunnel side of the physical link · ready, not compared

Run 74 and its repeats 79 and 81 sit at Mach 0.85 and chord Reynolds number five
million, which the [review](../onera-crm.md) matches to ONERA's Mach 0.85 block at
200,000 Pa. Run 74 spans −2.85° to 12.45°. Between-run drag scatter there is 0.779
counts at lift coefficient 0.5 ([characterization](../nasa-ntf197/characterization.md)).
Use the TWICS columns unless ONERA's set-up says otherwise, and never mix conventions.
NASA's CRM site says its presented data use TWICS. That line was read in the
27 December review of this folder and not rechecked here.
With a 1 to 5 count tolerance, the 2.3 to 6.7 count gap between wall corrections is
larger than the tolerance. A tunnel comparison at that tolerance would not be decisive
either way. Report it as a separate term and add it to nothing.

## What the 4 January look must settle

In this order. Stop at the first no.

1. **Licence.** Read the release terms and the V2 README. The review found CC BY-ND 4.0
   named. Settle whether a per-case table of our predictions and errors counts as an
   adaptation that may not be shared. Until then keep every ONERA-derived file out of
   the repository (`--out` outside the checkout) and commit summary counts only.
2. **The case list.** Open only the small split file
   (`describe_train_test_repartition_with_weights.csv`). Record the 13 Mach values, the
   angles, the pressures and which cases are public. Count public cases per angle band.
   If no band can reach about 90 pool cases, say so before any large download.
3. **Exact angle ties.** Note any case at exactly ±3° or ±10°. The script keeps ONERA's
   closed edges.
4. **Drag per case.** Find whether the release holds the solver's own drag for the
   public cases, in which file, with which reference area and axes. If drag exists only
   as surface fields, find whether cell areas come with them. The challenge inputs carry
   normals, and the review found no areas. No drag per case means no replay.
5. **The quality figure.** Confirm `std_drag` is the drag standard deviation over the
   last 20% of iterations, per case, and in CD units.
6. **Restricted file.** Confirm which file is restricted and that the replay needs none
   of it.
7. **Mach 0.85 block.** Record its angles and the stagnation temperature, so chord
   Reynolds number at 200,000 Pa can be checked against the tunnel's five million.

Then build a case table (`case_id, mach, alpha, p0_pa, cd`) for the public cases and run
the last command below. No other step is left.

## Reproduce

From the repository root with Python 3.12 or later. Today's results used NumPy 2.5.3,
SciPy 1.18.1 and scikit-learn 1.10.0.

```sh
python -m pip install -e . scikit-learn
cd docs/future-industrial-examples/crm-replay
python -B replay.py                     # redo sizing and rehearsal, compare with results/
python -B -m unittest -v test_replay
python -B replay.py --cases /path/outside/checkout/onera-public.csv --out /path/outside/checkout/crm-out --label onera
```

The check replays steps 5 to 7 from the saved predictions, so every count must match.
It also refits the surrogate and prints how far the new predictions sit from the saved
ones. On the machine that wrote the results the gap was zero. Credit NASA Langley Research Center for the
Test 197 data. No NASA endorsement is implied.
