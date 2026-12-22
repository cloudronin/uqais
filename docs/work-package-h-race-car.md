# Work package H: a race-car case built on our own dataset

Decided by Vishnu on 2026-12-05. This file sits beside the
[preprint-readiness spec](preprint-readiness-spec.md) and follows its rules. It is a
separate file only so that it does not collide with the open work on package E.
Fold it into the spec once E's pull request is merged.

## Why this exists

The car case (package E) uses someone else's dataset and someone else's CFD. That
leaves the CFD's own numerical error as "not assessed". A dataset we build gives
three things E cannot:

1. **Control.** We choose the CFD setup and every assumption, write them down, and
   can defend them.
2. **A measured numerical error.** With our own runs we can refine the mesh and
   measure how far the answer moves. That would make this the first case where all
   six framework steps carry a measured number.
3. **An audience.** People who work with race teams use surrogates to explore shapes
   nobody has tested. A race-car case speaks to them directly.

Vishnu also wants to learn race-car aerodynamics by running it. That is a stated
goal, not a side effect: the parameters below are chosen to match it.

## What this case is, and is not

**It is a demonstration of the method and the tool.** The claim is: given this CFD,
at this declared fidelity, here is how wrong the surrogate is, where, and what
nobody measured.

**It is not a result about race cars.** No drag or downforce number from this
package is a claim about any real car. The CFD needs a declared, modest fidelity
and a flow that looks plausible to a race engineer. It does not need to match a
wind tunnel. "CFD against reality" is labelled **not assessed**, and the report
says so first.

## The cleanroom rule

The geometry is a scripted car built to a **public rulebook**, not to anyone's
design.

- **Target:** the FIA Formula 1 Technical Regulations for the 2022 season (the
  ground-effect rules). They fix the outer boxes: wheelbase, widths, wing
  envelopes, floor dimensions, reference planes.
- **Allowed sources:** the regulation text; textbooks and papers on race-car
  aerodynamics; published force numbers from other people's studies, used only to
  check that our results are plausible.
- **Not allowed:** opening, measuring or tracing any other party's CAD or mesh (this
  includes the PERRINN designs and any third-party "reference volume" files);
  tracing photographs or drawings of a team's car; tuning the shape toward a named
  car.
- **Source log:** every dimension in the script cites the regulation article or the
  design choice it came from, in `studies/racecar/sources.md`. A dimension with no
  source is a bug.

Why 2022 and not 2017: the 2022 rules brought back shaped tunnels under the floor.
Downforce then depends strongly on how close the car runs to the ground. That gives
the case its story: train on normal ride heights, test lower.

## Rules that carry over from the spec

- Spend is **$0** until Vishnu approves a cap for H. Nothing is rented before that. The CFD runs on Vishnu's Mac mini at no cost.
- Every result is labelled measured, claimed or not assessed.
- The split is committed before any held-out case is scored.
- No API keys or `*.key` files in commits.
- Chapter notes go to `studies/racecar/chapter-notes.md` as the work lands.
- If stuck on a mechanical step, stop and report the blocker.

## H0. Gates, all at $0 on a laptop (investigation items)

None of these is settled. Each is a question to answer with evidence before any
paid work. Record the answers in `studies/racecar/gate-report.md`.

| Gate | Question | Stop if |
|---|---|---|
| H0.1 | Is the 2022 FIA technical regulation document public, and which issue do we pin? Does anything in its terms stop us publishing a car built to it? | We cannot publish shapes and results |
| H0.2 | Starting point for the script. `dharshanrajrd-cmyk/F1-CFD-OpenFOAM` builds an F1-style car in CadQuery. Its README says MIT but there is no LICENSE file, it reports no results, and it contradicts itself on ride height. Does it run? Is it worth adapting? | Never a stop. If it is thin, write our own script from the regulations. Default: write our own |
| H0.3 | Can the script produce a watertight surface for every sample across the planned parameter ranges, with an automated check and no hand repair? | Any variant needs hand repair |
| H0.4 | Does one case mesh and converge in OpenFOAM, steady RANS, k-omega SST, half-car, at a modest mesh? Moving ground and rotating wheels: decide and state the treatment | The case cannot be made to run unattended |
| H0.5 | Plausibility of that one case, judged by eye and by magnitude: downforce points down, there is a wake behind the wheels, the underfloor is doing work. Compare magnitudes with published ranges for open-wheel cars. This is a sanity check, not a validation | The flow is visibly wrong and cannot be fixed by a setup change |
| H0.6 | Mesh study on that one case: three mesh levels, report how drag and downforce move | **Never a stop.** An unsettled mesh is a finding. It becomes the measured numerical error |
| H0.7 | Time and price. Measured hours for one case on the Mac mini at the chosen mesh, times the planned number of cases. **Amended 2026-12-20:** measured before the January 10 feasibility sheet, which uses it. Separately, a price for surrogate training on a rented GPU (reuse E's measured numbers) | The dataset cannot finish by mid-March on the mini at any acceptable mesh, or the training price is above the cap Vishnu names |

## Where the CFD runs (decided 2026-12-06)

Vishnu's idle Mac mini runs the CFD, unattended, for as long as it takes. That makes
the CFD **$0**. The cost is calendar time, so H0.7 measures hours per case.

- The session reads the mini's chip, core count and memory itself and records them
  in the gate report. The mesh size is chosen to fit that memory with room to spare.
- First job on the mini, before any of our geometry exists: install OpenFOAM and
  time a standard tutorial case. That gives a real speed number on day one
  (investigation item: the install route on macOS, container or native build).
- The batch runner must resume after a restart without redoing finished cases, and
  must write one line per finished case to a log Vishnu can read.
- One case is re-run on a second machine and compared, so the dataset does not
  depend on one computer. A difference is reported, not hidden.
- If the finest mesh level of the H0.6 study does not fit in memory, the study
  stops at the largest level that does, and the report says so.

**The batch starts without waiting for Vishnu**, once all of these hold:

1. H0.1 to H0.6 are done and written up.
2. The parameter ranges, the sampling plan and the split are committed.
3. The first case passes the automated sanity checks: the solver converged,
   downforce points down, and drag and downforce fall inside the plausibility band
   written down in advance.

**Amended 2026-12-22 (labeled default, Vishnu can change it).** The base car misses the band's
downforce area and downforce-over-drag checks, and is accepted as it is: see the last entry of the
[gate report](../studies/racecar/gate-report.md). Condition 3 holds without those two checks. The
band itself is unchanged.

The session then sends Vishnu three pictures of the first case (pressure on the
surface, the underfloor, the wake) and the force numbers. He can stop the batch at
any time. Compute is free, so the batch does not wait for his reply.

**Still gated on Vishnu:** any rented GPU for training. That needs a priced plan and
a cap, as before.

## H1. Parameters and operating points

Chosen so that each one is something a race broadcast talks about. Final list and
ranges are set in H0.3, from what the script can vary cleanly.

| Parameter | What it is on the car |
|---|---|
| Front ride height | How low the nose runs |
| Rear ride height | With the front, this sets rake |
| Front wing flap angle | "Adding front wing" |
| Rear wing angle | High-downforce or low-drag trim |
| Floor edge and diffuser shape | Where most of the downforce is made |

Aim for five to eight parameters. More than that needs more cases than the budget
is likely to allow.

## H2. Dataset size and split

- Size is set by the price from H0.7. Planning figure: 200 to 300 cases. This is a
  guess until one case is priced.
- Sampling: a space-filling design over the declared ranges.
- **Two contexts of use**, as in package E:
  - **In range:** held-out cases inside the trained ride-height range.
  - **Out of range:** cases with ride height below anything in the training set.
- The split, the parameter ranges and the out-of-range rule are committed before any
  held-out case is scored.

**Amended 2026-12-20.** The held-out side of H2 now follows the
[race car experiment design](race-car-experiment-design.md): primary quantity downforce
area in m², four sampling regions (inside, edge, below range and a hidden-variable
region), at most two primary route claims, and sizes set by the January 10 feasibility
sheet. The two contexts of use above stay as the two signed demos. The check set is new
shapes drawn only after the January 30 freeze. The split itself is in
`studies/racecar/racecar.json`, amended as the [shared split spec](shared-split-spec.md) says.

## H3. Surrogate

Reuse package E's DoMINO scripts, guard and fixed-epoch rule. Do not start H3
before E's full run has finished and its scripts are merged.

**Paper.** Decided 2026-12-05: this case is a method case study and goes into the
uqais preprint as its centrepiece, not a separate dataset paper. If it is signed by
the preprint's full-draft session on 2027-04-10 it leads version 1. If not, version 1
posts on time without it and this case arrives as version 2. The dataset, script and
split are still released with a licence and a DOI.

## H4. uqais side

- All six steps reported. Numerical error is **measured** from the H0.6 mesh study.
- Model error measured in range and out of range.
- "CFD against reality": **not assessed**.
- Retrain-to-retrain variation: **not assessed** unless more than one training is
  run.
- Signed demos that verify from a clean install, as for A and E.

## Kill rules

1. The regulations cannot be used as a public basis for publishing (H0.1).
2. Variants need hand repair (H0.3).
3. The dataset cannot finish by mid-March on the Mac mini, or the training price is above the approved cap (H0.7).

**Amended 2026-12-20.** The experiment design adds a readiness gate on April 10, 2027. If the CFD batch or the surrogate misses it, the holdout is recorded as not run for version 1.

An unsettled mesh is not a kill rule. It is reported.

## Open decision for Vishnu

Where this case sits in the book:

- **It replaces the wing case (package F).** F is a stretch, its data is
  non-commercial, and its chapter is already conditional. The book stays at six
  cases and 19 chapters.
- **It is a seventh case.** The book keeps the aerospace example and grows by a
  chapter.

Not decided. Do not change the book plan or package F until he says.

## Out of scope

- Any claim about a real car or team.
- Matching the shape of any existing car.
- Transient or scale-resolving CFD.
- Wind-tunnel or track validation.

## H is done when

- The script, the source log and the gate report are merged.
- The dataset, its split and the CFD setup are published with a licence.
- Two signed demos (in range, out of range) verify from a clean install.
- `studies/racecar/chapter-notes.md` is merged.
