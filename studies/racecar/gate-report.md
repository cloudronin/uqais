<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Work package H: gate report

Answers to gates H0.1 to H0.7 of [the work package H spec](../../docs/work-package-h-race-car.md).
Every number carries one label: **measured** (we ran it and read the result), **claimed**
(someone else says so; we have not checked) or **not assessed**.

**Status, 2026-12-06 (updated after revision C):** H0.1–H0.3 pass. H0.5 has failed on four
whole-car runs:
- the original, CLA 0.58 m²;
- revision A, mesh only, 0.47;
- revision B, new shape, 0.21;
- revision C, tunnel mouths opened, −0.04.

Vishnu changed the plan: whole-car revisions stop until a known-answer case shows the CFD
setup is sound (step 1) and the floor alone works (step 2). **Step 1 passed:** the setup
reproduces the published downforce of a diffuser bluff body over a moving ground within 3 %
and its drag within 5 %. Step 2 is next. H0.6, H0.7 and the batch have not run, and no
variant runs before the nominal car passes H0.5.

**Licence (Vishnu, 2026-12-06):** free for research use, in this public repository with its
own terms. The software is under PolyForm Noncommercial 1.0.0; the data, documents and
pictures are under CC BY-NC 4.0 ([LICENSE](LICENSE)). For commercial use, contact
vishnu@uofa.net. The rest of uqais stays MIT. Nothing is released or tagged.

**First: nothing here is a claim about any real car.** The car is a scripted shape built to
the public 2022 rulebook. "CFD against reality" is **not assessed**.

## The machine (measured, 2026-12-06)

Read on the machine itself with `sysctl`, `system_profiler SPHardwareDataType`, `df -h` and `sw_vers`.

| Item | Value |
|---|---|
| Machine | Mac mini (Macmini9,1) |
| Chip | Apple M1 |
| Cores | 8: 4 performance, 4 efficiency |
| Memory | 8 GB (8,589,934,592 bytes) |
| Disk | 228 GiB APFS volume, **37 GiB free** at the start |
| OS | macOS 15.5 (24F74) |
| Sleep | system sleep 0 (disabled); disk sleep 10 min |

Two facts that shape everything below:

- **Memory is the binding limit.** 8 GB is shared with the OS and the desktop apps. At the
  start, about 3 GB was in use before any CFD ran.
- **Background CPU load matters.** See "Background load: before and after" below. The CFD
  runs on 6 processes, not 8.
- **Disk is tight.** 37 GiB free with a 15 GiB floor leaves about 22 GiB for runs and the
  dataset. The batch runner checks free space before every case and pauses below 15 GiB.

### Background load: before and after Dropbox and Google Drive were quit (measured)

Vishnu quit Dropbox and Google Drive on the mini on 2026-12-06, shortly before 00:48 local time, while
the H0.4 case was solving. Before: one `ps` sample at 00:04 and one at 00:35. After: `ps`
every 5 s for 30 s at 00:48, then `top` every 10 s for 60 s at 00:49 (top's CPU is per 10 s
interval; ps's is a decaying recent average, so the two are close but not identical).
100 % = one core.

| Process | Before (00:04) | Before (00:35) | After (00:48–00:50) |
|---|---|---|---|
| `fileproviderd` (file-provider daemon used by cloud-drive sync) | 117.5 % | 29.5 % | 0–92 % in the first 20 s after the quit, then 1–4 %; in 4 of 6 `top` intervals it was not among the top 12 processes; one interval at 31 % |
| `chronod` (macOS widget and timeline daemon) | not in top 10 | 97 % | **97–145 %, every interval** |
| `WindowServer` | 26 % | – | 18–26 %, 2.5 GB resident |
| simpleFoam (6 processes, H0.4 case) | – | about 80 % each | 45–82 % each |

What changed and what did not:

- **fileproviderd: fixed.** It dropped from about one core to near zero.
- **chronod: not fixed, and now the main competitor.** It uses about one core by itself, so
  the solver did not speed up: 2.44 s per iteration before the quit, 2.46 after (iterations
  250–450 of the H0.4 case). We have not touched `chronod`; it is a system process.
- **Memory:** `memory_pressure` reported 37 % free at the start (no CFD running) and 51 % free
  after the quit with the H0.4 solver holding about 2 GB. Swap in use: 3.5 GB of 4 GB.
  Measured available memory for the CFD is in H0.6.

H0.7 is timed on a case that **starts after** this change.

#### `killall chronod`, once, at Vishnu's request (00:51:58, H0.4 at iteration 514)

Just before: `chronod` at 199 % (about two cores), each simpleFoam process at about 45 %.
launchd restarted `chronod` at once (new PID); it had already restarted itself twice since
00:35. Solver rate, s per iteration, measured from the H0.4 log in 25-iteration windows:

| Window | Rate | State |
|---|---|---|
| iterations 425–500 | 2.04–2.88 (mean about 2.5) | before the kill, `chronod` 100–200 % |
| iterations 500–600 | 2.52–2.92 | kill at 514; for a few minutes the respawned `chronod` was still busy |
| iterations 600–675 | **1.96–2.12** | `chronod` idle and out of the top 10; each simpleFoam process 91–93 % |

So the kill helped: about **20 % faster** (about 2.5 to about 2.0 s per iteration). Vishnu
is also removing the widgets by hand.

**`fileproviderd` came back** at 82–90 % in every 10 s interval from 00:58 to 00:59,
although Dropbox and Google Drive were quit. Dropbox's file-provider extension (`garcon`)
was still running. We did not touch either. Taking both apps out of the login items and
restarting (Vishnu's plan) should remove it; the batch log records each case's solver rate
and the boot time, so the rate before and after that restart can be read straight from it.

## OpenFOAM install (measured)

| Item | Value |
|---|---|
| Route | Native Apple-silicon build: Homebrew cask `gerlero/openfoam/openfoam` (the `openfoam-app` project), no container, no VM |
| Version | OpenFOAM v2606 (openfoam.com line), app release 2.3.0 |
| Install time | 25 s (download and unpack; no compile) |
| Entry point | `openfoam -c '<command>'` runs a command inside the OpenFOAM environment |

Why native rather than Docker: Docker on macOS runs a Linux VM that takes a fixed slice of
the 8 GB. The native build gives the solver all the memory the OS can spare. The Docker
daemon was also not running.

### Speed number: the standard motorBike tutorial (measured)

`$FOAM_TUTORIALS/incompressible/simpleFoam/motorBike`, run unchanged with its `Allrun`
(6 MPI processes, as the tutorial ships).

| Stage | Wall time |
|---|---|
| snappyHexMesh (6 processes) | 57 s |
| simpleFoam, 500 iterations (6 processes) | 202 s |
| Whole `Allrun`, start to finish | **296 s** |
| Mesh size | 353,525 cells |
| Disk used by the finished case | 608 MB |

Derived speed: simpleFoam took **1.14 s per iteration per million cells** on 6 processes.
This is the number H0.7 starts from before our own case is timed.

## H0.1: the regulation is public; we pin Issue 13

**Answer: pass.** Stop condition ("we cannot publish shapes and results") does not hold.

- **Public:** the FIA publishes every issue of the 2022 Formula 1 Technical Regulations as a
  free PDF on fia.com, with no login (measured: fetched 2026-12-06 with a plain HTTP request).
  Issues listed: 1–6, 10, 12 and 13.
- **Pinned:** **Issue 13, 16 August 2022**, the last 2022 issue listed. URL and SHA-256 are in
  [sources.md](sources.md#the-pinned-regulation).
- **Terms:** every page carries "© 2022 Fédération Internationale de l'Automobile". The text
  contains no term about building to it or publishing designs built to it (measured: searched
  the full text for reproduction, permission, licence and copyright terms; the only licence
  terms concern competitors' components, Art. 17). We do not redistribute the PDF: we cite
  article numbers and use the coordinates we need, which are facts about a public envelope.
  The FIA website's terms-of-use page returned 404 when fetched. Whether this reading would
  satisfy a lawyer: **not assessed**.
- **Reference volumes:** Appendix 1 §1.6 says the FIA's CAD models of the reference volumes are
  available for teams to download. We did not use them; every coordinate came from the text.

## H0.2: starting point for the script

**Answer: write our own (the default).** Never a stop.

Measured from the GitHub API only (repository metadata, not its code):
`dharshanrajrd-cmyk/F1-CFD-OpenFOAM` has two files (`README.md`, `generate_f1_car.py`), two
commits on one day (2026-09-10), no LICENSE file (the licence endpoint returns 404, so the
README's "MIT" is not backed by a licence file) and no stars. Together with the spec's notes
(no results, contradictory ride height) it is too thin to adapt.

We deliberately **did not open its script**. It encodes someone else's car dimensions, and
reading it would put the cleanroom at risk for no gain.

## H0.3: watertight for every sample, no hand repair

**Answer: pass.** Script: [`carscript/`](carscript/). Check: `python -m carscript.check design.csv`.

How the script stays watertight by construction: every part is a closed solid (extrusions,
lofts, a revolved tyre) combined with exact boolean operations (`manifold3d`), following the
regulation's own extrude-and-trim method (Appendix 1 §1.3). The automated check then re-reads
each STL with an independent library (`trimesh`) and tests seven things per car (listed in
[`carscript/check.py`](carscript/check.py)): valid solid, watertight, consistent winding,
encloses a volume, one piece per part, body and wheels at least 10 mm apart, body at least 5 mm
off the ground, wheels exactly 8 mm into the ground.

| Run (measured, 2026-12-06) | Cars | Pass | Fail |
|---|---|---|---|
| Nominal car | 1 | 1 | 0 |
| Every corner of the full parameter box (training range joined with the out-of-range band): 2⁵ | 32 | 32 | 0 |
| Every case in the sampling plan, `design.csv` | 280 | 280 | 0 |
| **Total** | **313** | **313** | **0** |

Smallest body-to-wheel gap over all 313: 23.5 mm. Smallest body ground clearance: 20.4 mm
(lowest front ride height, 15 mm, measured at the front of the bib). Time for all 313: 97 s.
No hand repair at any point.

![The nominal car](figures/car_nominal.png)

*The nominal car (front ride height 40 mm, rear 95 mm, front flap 22°, rear flap 35°, diffuser
exit 215 mm). A scripted shape inside the 2022 envelopes, not a model of any real car.*

### The parameters (final list, spec H1)

Five parameters, each a design choice recorded in [sources.md](sources.md#the-varied-parameters-spec-h1):

| Parameter | Training range | Out-of-range band |
|---|---|---|
| Front ride height (mm) | 25 – 55 | 15 – 25 |
| Rear ride height (mm) | 60 – 130 | – |
| Front wing flap angle (°) | 12 – 22 (12 – 32 until 2026-12-08, D-102) | – |
| Rear wing flap angle (°) | 20 – 50 | – |
| Diffuser exit height (mm) | 150 – 280 | – |

### Sampling plan and split (spec H2), committed before any case runs

[`design.py`](design.py) writes [`design.csv`](design.csv): seed 20261206.

- 240 in-range cases from a Latin hypercube over the training box; a fixed random 48 of them
  (20 %) are the **in-range test set**, the other 192 are for training.
- 40 **out-of-range** cases: front ride height 15–25 mm, below every training case; the other
  four parameters are a Latin hypercube over their training ranges.
- The run order is a fixed shuffle, so a batch stopped early still covers all three groups.

Total 280, inside the spec's planning figure of 200–300. H0.7 checks that it fits the calendar.

## Preflight: what every variant must pass before its CFD

Asked for by Vishnu (2026-12-06): reject a bad variant before the expensive run and draw a new
one. Code: [`carscript/preflight.py`](carscript/preflight.py). Full check list, with the
lessons each check enforces: [lessons-checklist.md §D](lessons-checklist.md).

- **Stage 1 (geometry and rules, seconds):** the parameters, the build, gate H0.3, and the rules
  the five parameters can break. Those are the rear flap in RV-RW-PROFILES (A1-28), the front
  flap in RV-FW-PROFILES (A1-21, without the §21.7–21.8 trim of the low centre part), and the
  diffuser roof under A1-5.12. It also checks the floor gap in cells and that the car sits
  inside its refinement boxes.
- **Stage 2 (mesh, minutes; between snappyHexMesh and the solver):** snappy finished cleanly,
  checkMesh hard errors, skewed faces and non-orthogonality, no car patch lost, a memory
  estimate, and ground-layer coverage. The Allrun now runs as two phases (`./Allrun mesh`,
  `./Allrun solve`), so a rejected mesh costs no solver time.
- **Replacement:** a rejected case is replaced by the next unused case of the same pool in
  [`reserve.csv`](reserve.csv): 24 in-range cases and 8 out-of-range ones, drawn with their own
  seeds (SEED+2, SEED+3) and committed before any batch case. The replacement takes the
  rejected case's split, and both are logged. Three rejections in a row pause the batch.
- **Never a reason to reject:** expected forces. That would bias the dataset. Borderline items
  are warnings, kept with the case.

Stage 1 over every car, shape revision B, coarse mesh (h0 = 0.32 m), measured 2026-12-06
([`preflight-stage1.csv`](preflight-stage1.csv)):

| Cars | Pass | Rejected | With a warning |
|---|---|---|---|
| Nominal, 32 corners, 280 planned, 32 reserve: 345 | 345 | 0 | 25 |

**How many cars are planned: 280.** That is the CFD plan (192 train, 48 in-range test, 40
out-of-range test; design.csv). The other 65 here are checked but not planned for CFD:
- the nominal car;
- the 32 corners of the parameter box, which are a geometry stress test only;
- the 32 reserve cars, which are solved only when a planned car is rejected.

The H0.3 count of 313 is the same set without the reserve list, which did not exist yet.

- **Warnings:** all 25 are M1, a floor gap of 2.2–3.0 cells of the level-5 gap box. They fall on
  the 14 out-of-range test cases and 3 out-of-range reserve cases with the lowest front ride
  height, and on the 8 corners at 15 mm. This is expected for "lower than anything trained
  on". It is recorded, not rejected, since rejecting it would hollow out the out-of-range test.
- **Rule margins:** no vertex of either wing leaves its volume, at any flap angle. The diffuser
  roof stays 16–25 mm under the A1-5.12 line.
- **One fix found on the way:** on revision B, car c207 pinched at 32-bit STL precision where
  the front flap meets the nose. The D-60 nudge now moves the front wing by the same 0.7–1.4 mm
  as the suspension points, and c207 builds (sources.md D-60). Gate H0.3 on revision B is
  therefore 345 of 345.

Stage 2 runs inside each case (cfd/run_case.py). On revision A's mesh it passes with one
warning (1 highly skewed face; 1.79 million cells; memory estimate 3.4 GB).

## H0.4: one case, steady RANS, k-omega SST, half car

**Answer: the case runs unattended, but it does not converge under our rule.** Stop
condition ("cannot be made to run unattended") does not hold. Treatment of the ground and
wheels: moving ground plus rotating-wall wheels (D-46), checked on the saved surface
(tyre-bottom velocity matches the ground after the sign fix).

The nominal car, coarse mesh (h0 = 0.32 m), 3000 iterations, measured 2026-12-06:

| Item | Value |
|---|---|
| Cells | 1,487,564 (checkMesh: 1 highly skewed face, otherwise OK) |
| Mesh time (snappyHexMesh, 6 processes) | 222 s |
| Solve time, 3000 iterations | 6077 s (2.03 s per iteration on average; 2.0–2.9 depending on background load, see above) |
| Peak memory | simpleFoam 2.8 GB, snappyHexMesh 2.3 GB (sum of the 6 processes) |
| Final initial residuals | p 1.2e-2, Ux 6e-4, Uy 4.6e-3, Uz 2.7e-3, k 1.6e-3, omega 1.3e-4 |
| Downforce over the last 500 iterations | 871 N, standard deviation **20 %** of the mean (dominant period about 60 iterations) |
| Drag over the last 500 iterations | 1481 N, standard deviation 3.1 % |
| Kept dataset files | 11 MB |

The downforce swings by ±20 % and does not settle: a steady solver on a flow with an
unsteady separated region. Over the last 500 iterations the swing comes from the body, not
the wheels (standard deviation 172 N for the body, 16 N for the wheels, full car). Fitting the
pitching moment against the swing does not pin down where on the body it acts (R² = 0.15);
by eye the candidates are the airbox wake and the floor (H0.5).

## H0.5: plausibility. **FAILED. The work stops here for Vishnu's review.**

The band was written down in advance (D-30): CLA 1.0–6.0 m², CDA 0.5–2.0 m², CLA/CDA 1–5,
downforce pointing down. Measured, full car, mean of the last 500 iterations:

| Check | Value | Result |
|---|---|---|
| Downforce points down | +871 N | pass |
| CDA | 0.99 m² | pass |
| CLA | **0.58 m²** | **fail** (band starts at 1.0) |
| CLA/CDA | **0.59** | **fail** (band starts at 1) |
| Converged (scatter under 1 %) | **20 %** | **fail** |
| p residual under 1e-2 | 1.2e-2 | fail (marginal) |

Where the forces come from (pressure and shear integrated over regions of the final
surface, [`cfd/breakdown.py`](cfd/breakdown.py); its totals, 940 N downforce and 1508 N drag at
the last iteration, agree with the solver's own force output within the swing). *Corrected
2026-12-06: the wall-shear sign; see "Correction: the wall-shear sign" below.*

| Region | Downforce (N) | Drag (N) |
|---|---|---|
| Front wing | +1282 | 153 |
| Rear wing | +992 | 211 |
| Underfloor (faces seen from below) | +918 | 171 |
| Upper body (faces seen from above or the side) | **−1459** | 121 |
| Four wheels | −794 | 851 |
| Total | +940 | 1508 |

By eye (pictures below):

- **Working as expected:** downforce points down; the front wing's underside is in strong
  suction; there is a wake behind each wheel. The wheels' lift and drag (CL ≈ 0.46,
  CD ≈ 0.47 on their frontal area, measured) against published rotating wheels: **not
  assessed** (relabelled 2026-12-07). This line first said they were "of the size published"
  for Fackrell and Harvey (1975). The figures for that wheel that we have since read,
  second-hand in L-01, are CL 0.476 and CD 0.602 (**claimed**). Our drag is about 20 % lower, and
  our wheel differs in shape, hub and Reynolds number and sits on a car, so the comparison does
  not hold either way.
- **Visibly wrong 1: the closed airbox is a bluff hump.** On the symmetry plane a large region
  of lost total pressure starts at the airbox (x ≈ 2 m, the top of the body) and covers the
  engine cover and the rear wing. In the script the airbox is a closed bump (D-11: no inlet,
  no internal flow). The rear wing works in that wake, and the upper body makes 1450 N of lift.
- **Visibly wrong 2: the underfloor does little work.** The tunnels show only weak suction
  (Cp about −0.3 to −0.5). On this mesh the gap between the floor and the ground (40–90 mm)
  holds only 2–4 cells of 20 mm, because the ground is not a refined surface. The blunt front
  face of the bib (D-10) is a stagnation point (Cp ≈ +1).

**Can it be fixed by a setup change?** Probably, but **not assessed**: no fix has been run.
Two candidate changes, for Vishnu to decide:

1. **Mesh (a CFD setup change):** a refinement box in the floor-to-ground gap, so the
   tunnels get 8–10 cells across, not 2–4. Cost: roughly 0.4 million more cells on the
   coarse mesh.
2. **Shape (a change to our own design choices D-10 and D-11):** fair the airbox into the
   engine cover (a lower, longer hump, or an open inlet), and round the bib's front face.
   This changes the car after seeing a result, so it needs Vishnu's agreement first. It
   would not tune toward any real car; it removes two bluff shapes that our simplification
   introduced.

Neither change is a way to land inside the band by construction. The band stays as written.

**Memory, revised by this measurement:** simpleFoam used 1.9 GB per million cells, not the
1.2 GB estimated from a 60-iteration trial. The medium level (h0 = 0.25 m, about 3.1 million
cells) would need about 5.9 GB. That is near the limit of what this 8 GB machine has free,
so it may not fit; the fine level (about 6 million cells) does not fit.

**Not run, because H0.5 failed:** H0.6 (mesh study), H0.7 (timing for the batch), the batch.

![Surface pressure](figures/h04/surface.png)
![Underfloor](figures/h04/underfloor.png)
![Wake and symmetry plane](figures/h04/wake.png)

### H0.5 rerun, revision A: mesh only. **Fails the band.** (measured, 2026-12-06)

Vishnu's instruction: rerun with only the finer cell box in the floor-to-ground gap
(`gap5`, level 5, 10 mm cells up to Z = 0.15 m; D-44), nothing else changed. Same nominal car,
same shape, 3000 iterations, full-car values over the last 500 iterations:

| Item | H0.4 (original) | Revision A |
|---|---|---|
| Cells | 1,487,564 | 1,785,058 (checkMesh: 1 highly skewed face) |
| Mesh time | 222 s | 228 s |
| Solve time, 3000 iterations | 6077 s | 7338 s (2.45 s/iteration, 1.37 s per iteration per million cells; shared the CPU with the preflight run for part of the time, so this overstates the cost) |
| Peak memory | simpleFoam 2.8 GB | simpleFoam 3.2 GB, snappyHexMesh 2.8 GB |

| Check | H0.4 | Revision A | Result (revision A) |
|---|---|---|---|
| Downforce points down | +871 N | +705 N | pass |
| CDA | 0.99 m² | 1.01 m² | pass |
| CLA | 0.58 m² | **0.47 m²** | **fail** (band starts at 1.0) |
| CLA/CDA | 0.59 | **0.47** | **fail** |
| Converged (scatter under 1 %) | 20 % | **24 %** | **fail** |
| p residual under 1e-2 | 1.2e-2 | 1.2e-2 | fail (marginal) |
| Aero balance, front share (lessons A10; design target about 40 %, claimed) | not reported | **97 %** (front 685 N, rear 20 N) | reported only, not a gate |

Where the forces come from (`cfd/breakdown.py`, last iteration, full car, downforce positive;
corrected 2026-12-06 for the wall-shear sign):

| Region | H0.4 downforce (N) | Revision A downforce (N) | Revision A drag (N) |
|---|---|---|---|
| Front wing | +1282 | +1272 | 153 |
| Rear wing | +992 | +978 | 211 |
| Underfloor | +918 | **+541** | 225 |
| Upper body | −1459 | −1419 | 70 |
| Four wheels | −794 | −825 | 855 |
| Total | +940 | +548 | 1515 |

What it shows (pictures below):

- **The finer gap mesh did not rescue the floor; it took 377 N away.** With 4–9 cells across
  the gap instead of 2–4, the tunnels still show only weak suction (Cp about −0.2 to −0.4).
  The bib front is still a stagnation point. So the weak floor is the shape, not the mesh: the
  floor has no edge sealing, no fences, and a bluff entry (lessons A1–A3, A6).
- **The airbox wake is unchanged.** On the symmetry plane the lost total pressure starts at the
  airbox and covers the engine cover and rear wing, as in H0.4. The upper body still lifts
  by about 1400 N.
- **Almost all the downforce is at the front (97 %).** The rear axle carries about 20 N. The
  rear wing's load is cancelled by the lift of the rear body and rear wheels.
- **y+ (lessons B3, measured):** body mean 219 (in the 30–300 range); ground mean 842, max
  11,800. The ground has no prism layers here, so its wall function is far out of range.
  Revision B adds three ground layers (D-44).
- **Downforce still swings ±24 %,** almost all of it from the body (body 11 %, wheels 1.4 %).

Under Vishnu's corrected instruction, the next step is a shape revision: revision B, built
from these pictures and the literature checklist (sources.md D-51..D-65). Revision A's mesh
box stays in.

![Revision A: surface pressure](figures/h05a/surface.png)
![Revision A: underfloor](figures/h05a/underfloor.png)
![Revision A: wake and symmetry plane](figures/h05a/wake.png)

### H0.5 rerun, revision B: new shape. **Fails the band.** (measured, 2026-12-06)

Revision B is the first shape revision under Vishnu's corrected instruction. It changed the bib,
survival cell, airbox, cockpit, helmet, halo, mirrors, beam wing, brake drums, suspension,
floor edge, floor-edge wing, fences, sidepods and front wing (sources.md D-50..D-65). Same
nominal parameters, coarse mesh (h0 = 0.32 m), 3000 iterations, full-car values over the last
500 iterations.

**Mesh: two attempts rejected by the mesh gate before any solver time was spent.** Revision B
first asked for three prism layers on the ground (lessons B4).

| Try | Ground layers | Mesh gate | What failed |
|---|---|---|---|
| 1 | 3, sized relative to the local cell (52 mm stack) | **rejected** (S2) | 868 negative-volume cells, 5983 bad pyramids, non-orthogonality 179.9°, under the front wing and around the fences |
| 2 | 3, first layer 2 mm absolute | **rejected** (S1, S2) | 1 inverted face, 100 illegal faces; meshing took 1011 s |
| 3 | none | pass, 1 warning (S3: 10 highly skewed faces) | |

Ground layers are dropped (sources.md D-44, lessons B4). How well they form depends on the
ride height, so rejections would fall unevenly across the dataset.

| Item | Revision A | Revision B |
|---|---|---|
| Cells | 1,785,058 | 2,667,420 |
| Mesh time | 228 s | 396 s |
| Solve time, 3000 iterations | 7338 s | 10,903 s (3.63 s/iteration, 1.36 s per iteration per million cells, CPU not shared) |
| Peak memory | simpleFoam 3.2 GB | simpleFoam 3.9 GB, snappyHexMesh 3.7 GB |

| Check | Revision A | Revision B | Result (revision B) |
|---|---|---|---|
| Downforce points down | +705 N | +320 N | pass |
| CDA | 1.01 m² | 1.20 m² | pass |
| CLA | 0.47 m² | **0.21 m²** | **fail** (band starts at 1.0) |
| CLA/CDA | 0.47 | **0.18** | **fail** |
| Converged (scatter under 1 %) | 24 % | **34 %** | **fail** |
| p residual under 1e-2 | 1.2e-2 | 1.3e-2 | fail (marginal) |
| Aero balance, front share | 97 % | 58 % (front 186 N, rear 135 N) | reported only, not a gate |

Where the forces come from (`cfd/breakdown.py`, last iteration, full car; corrected
2026-12-06 for the wall-shear sign):

| Region | Revision A downforce (N) | Revision B downforce (N) | Revision B drag (N) |
|---|---|---|---|
| Front wing | +1272 | +952 | 111 |
| Rear wing | +978 | +610 | 152 |
| Underfloor | +541 | **+1295** | 403 |
| Upper body | −1419 | **−1908** | 144 |
| Four wheels | −825 | −658 | 967 |
| Total | +548 | +291 | 1777 |

What it shows:

- **The floor more than doubled its load, and the rest of the car lost more.** The new lift
  sits at the two axles (body lift by 0.4 m slices along X, measured): −417 N at the front
  axle and −455 N at the rear axle, up from −6 N and −117 N in revision A. Both are on
  up-facing surfaces. The undersides of the same slices gain +222 N and +365 N. These slices
  hold the brake drums and suspension members that revision B added. That those parts cause
  it is our **inference** from where the force sits.
- **Both wings lost load:** the front wing lost 320 N, the rear wing 368 N. Our
  **inference** is that the flatter outboard front flap (D-65) explains part of the front loss.
  At X = 3.7 m the inboard rear wing sits in low total pressure behind the airbox and helmet.
- **The tunnels are stalled, and so were revision A's.** This is the main finding. Extra
  planes were sampled from the kept solution after the run (`postProcess`, total pressure and
  velocity; pictures below). From X = 1.0 m to at least X = 2.5 m, each tunnel above the floor's
  reference plane is filled with air that has lost all its total pressure. The thin gap below
  carries the flow:

  | Plane (revision) | Inside the tunnel: Ux / U∞, Cp0 | Gap below: Ux / U∞, Cp0 |
  |---|---|---|
  | X = 1.0 m (A) | −0.03, −0.34 | 0.93, 0.56 |
  | X = 1.2 m (A) | 0.05, −0.09 | 0.71, 0.46 |
  | X = 1.0 m (B) | −0.01, −0.25 | 0.76, 0.44 |
  | X = 1.5 m (B) | −0.01, −0.14 | 0.26, 0.13 |
  | X = 2.5 m (B) | −0.07, −0.06 | 0.32, 0.19 |

  (Means over Y = 0.30–0.60 m. Tunnel: Z = 0.07–0.15 m. Gap: Z under 0.035 m.)
- **Cause: a script error, not an aerodynamic one.** Lines probed through the solid along X
  at Y = 0.15–0.55 m all hit a 30–35 mm-long wall at the floor's swept leading edge, the full
  height of the tunnel. The 70 mm skirt of D-09 had been built along the whole floor edge,
  including the swept front, so it crossed every tunnel inlet. Each tunnel was a pocket open
  only at the bottom. The same wall is in the original shape and in revision A, which
  explains the weak floor in all three runs.
- **y+ (measured):** body mean 188, ground mean 904 (no ground layers).
- **Downforce swings ±34 %.** A stalled underfloor is one likely source (**inference**).

![Revision B: surface pressure](figures/h05b/surface.png)
![Revision B: underfloor](figures/h05b/underfloor.png)
![Revision B: wake and symmetry plane](figures/h05b/wake.png)
![Revision B: total pressure on six planes](figures/h05b/diag_planes.png)
![Revision B: total pressure and in-plane velocity near the floor](figures/h05b/diag_floor.png)
![Revision A: the same near-floor planes, for comparison](figures/h05a/diag_floor.png)

### H0.5 rerun, revision C: tunnel mouths open. **Fails the band.** (measured, 2026-12-06)

One change, so that its effect can be read on its own: the skirt is built along the side edge
only, from XF = 960 mm (the end of the leading-edge sweep), and each tunnel's mouth is open
across the swept leading edge (sources.md D-66). Material is only removed from the floor.
Probes along the tunnels now hit only the fences. The nominal car passes gate H0.3.
Everything else from revision B stays, including the drums and suspension. Same nominal
parameters, coarse mesh (h0 = 0.32 m), 3000 iterations, full-car values over the last 500.

| Item | Revision B | Revision C |
|---|---|---|
| Cells | 2,667,420 | 2,676,446 (mesh gate: pass, 1 warning, 9 highly skewed faces) |
| Mesh time | 396 s | 469 s |
| Solve time, 3000 iterations | 10,903 s | 11,185 s (3.73 s/iteration, 1.39 s per iteration per million cells; post-processing of revision B shared the CPU for about 20 minutes) |
| Peak memory | simpleFoam 3.9 GB | simpleFoam 3.7 GB, snappyHexMesh 3.3 GB |

| Check | Revision B | Revision C | Result (revision C) |
|---|---|---|---|
| Downforce points down | +320 N | **−60 N** | **fail** |
| CDA | 1.20 m² | 1.19 m² | pass |
| CLA | 0.21 m² | **−0.04 m²** | **fail** (band starts at 1.0) |
| CLA/CDA | 0.18 | **−0.03** | **fail** |
| Converged (scatter under 1 %) | 34 % (109 N) | standard deviation 154 N about a mean near zero | **fail** |
| p residual under 1e-2 | 1.3e-2 | 1.8e-2 | fail |
| Aero balance | front 186 N, rear 135 N | front +32 N, rear −92 N | reported only |
| y+ (mean) | body 188, ground 904 | body 195, ground 779 | reported only |

Where the forces come from (`cfd/breakdown.py`, last iteration, full car, downforce positive;
corrected 2026-12-06 for the wall-shear sign):

| Region | Revision B downforce (N) | Revision C downforce (N) | Revision C drag (N) |
|---|---|---|---|
| Front wing | +952 | +960 | 112 |
| Rear wing | +610 | +709 | 166 |
| Underfloor | +1295 | **+344** | 507 |
| Upper body | −1908 | −1347 | −9 |
| Four wheels | −658 | −686 | 999 |
| Total | +291 | −21 | 1774 |

What it shows (measured unless labelled):

- **The fix did what it was meant to: the tunnels now carry air.** Same planes and the same
  averaging as revision B (Y = 0.30–0.60 m; tunnel Z = 0.07–0.15 m, gap below Z < 0.035 m):

  | Plane | B: tunnel Ux/U∞, Cp0, Cp | C: tunnel Ux/U∞, Cp0, Cp | C: gap below Ux/U∞, Cp |
  |---|---|---|---|
  | X = 0.8 m | 0.23, 0.59, +0.35 | 0.63, 0.62, +0.11 | 0.86, +0.08 |
  | X = 1.0 m | −0.01, −0.25, −0.27 | 0.60, 0.66, +0.19 | 0.87, +0.21 |
  | X = 1.2 m | 0.02, −0.16, −0.23 | 0.67, 0.73, +0.15 | 0.89, +0.19 |
  | X = 1.5 m | −0.01, −0.14, −0.17 | 0.83, 0.85, +0.07 | 0.92, +0.06 |
  | X = 2.5 m | −0.07, −0.06, −0.07 | 0.65, 0.63, +0.06 | 0.93, +0.06 |

- **But the floor lost three quarters of its load: +1295 N to +344 N.** The air under the floor
  moves *slower* than the free stream (Ux 0.6–0.9 U∞), so its static pressure is *above*
  ambient (Cp +0.06 to +0.21) along the whole tunnel. A floor that works runs its air faster
  than the free stream, at Cp below zero. By part (below), the tunnel walls and roof went from
  +408 N to −98 N.
- **What revision B's floor load actually was.** In revision B the closed pocket held slow,
  recirculating air at Cp −0.07 to −0.27, and that suction gave the +408 N on the pocket's
  roof. It was not tunnel flow. Revision B's floor number cannot be read as "a working floor
  minus something".
- **The diffuser is not pulling.** On the plane Y = 0.45 m, between X = 3.7 and 4.05 m and below
  Z = 0.3 m, 54 % of the sampled points have reversed flow (24 % in revision B). At Y = 0.15 m
  it is 9 %. That the outboard diffuser separates, perhaps in the rear tyre's wake, is our
  **inference** from these planes. It is not diagnosed.
- **The same setup gives the same wing and wheel loads in every run** (front wing 950–1280 N,
  wheels −660 to −830 N). The floor is the part that has moved between runs, in both directions.
- **Not done, by Vishnu's instruction:** no revision D design. Whole-car revisions stop here
  until the known-answer case (step 1) and the floor-alone loop (step 2) pass.

![Revision C: surface pressure](figures/h05c/surface.png)
![Revision C: underfloor](figures/h05c/underfloor.png)
![Revision C: wake and symmetry plane](figures/h05c/wake.png)
![Revision C: total pressure on six planes](figures/h05c/diag_planes.png)
![Revision C: total pressure and in-plane velocity near the floor](figures/h05c/diag_floor.png)

### All whole-car runs so far

| Run | What changed | Cells | CLA (m²) | CDA (m²) | Front wing (N) | Rear wing (N) | Underfloor (N) | Upper body (N) | Wheels (N) |
|---|---|---|---|---|---|---|---|---|---|
| H0.4 original | | 1.49 M | 0.58 | 0.99 | +1282 | +992 | +918 | −1459 | −794 |
| Revision A | mesh only: 10 mm cells in the floor-to-ground gap | 1.79 M | 0.47 | 1.01 | +1272 | +978 | +541 | −1419 | −825 |
| Revision B | 16 shape changes (D-50..D-65): bib, airbox, cockpit, helmet, halo, mirrors, beam wing, drums, suspension, floor edge, edge wing, fences, sidepods, front flap | 2.67 M | 0.21 | 1.20 | +952 | +610 | +1295 | −1908 | −658 |
| Revision C | one change: tunnel mouths opened (D-66) | 2.68 M | −0.04 | 1.19 | +960 | +709 | +344 | −1347 | −686 |
| Revision D | donor floor with keel tail, arms turned to the flow (D-70..D-81) | 2.17 M | 0.63 | 1.15 | +986 | +678 | +1283 | −1299 | −704 |
| h05d_nofw (isolation, not a revision) | revision D without the front wing (D-91), body-layer.md §3 | 2.01 M | 0.16 | 1.13 | +21 (nose tip) | +767 | +1457 | −1285 | −714 |
| Revision E, not kept | rear arms re-aligned, alone (D-92), body-layer.md §6 | 2.17 M | 0.66 | 1.14 | +985 | +678 | +1327 | −1305 | −700 |
| Revision F, not kept | B1, a longer, lower sidepod nose, alone on D (D-94), body-layer.md §7: whole car +52 N, the rule needs 100 N | 2.16 M | 0.66 | 1.14 | +992 | +657 | +1291 | −1233 | −711 |

CLA and CDA: solver forces, mean of the last 500 iterations (revision D: last 1000). Region forces: `cfd/breakdown.py`,
last iteration (revision D: fields averaged over the last 1000 iterations), corrected 2026-12-06 for the wall-shear sign (changes of 0–11 N per region). The skirt error of D-66 was present in H0.4, A and B, so their tunnels were
closed pockets.

## Change of plan (Vishnu, 2026-12-06, after revision C)

Four runs, each worse. No diagnosis so far has been confirmed, and a bad car cannot yet be told
apart from a bad CFD setup. Whole-car revisions stop. In order:

0. Close out revision C (above).
1. One known-answer case through the same setup, with its pass band written here before the
   run. If it fails, the setup is the problem: stop, tell Vishnu, do not touch the car.
2. Only if step 1 passes: the floor alone, with "the floor works" defined before the run, and
   a fast loop of one change per run.
3. Where the top-of-body lift sits, by region, from revision C. Report it; do not fix it yet.
4. A reviewer package in one folder under runs/. It is not sent to anyone.

**Stop rule:** one more whole-car revision (D) is allowed, only after steps 1 and 2 pass. After
D, no whole-car revision until the reviewer has given a diagnosis or Vishnu says otherwise.
Unchanged: the band as written; the shape unfrozen; no variant before the nominal car passes;
the cleanroom rule; $0; every case inside the mini's 8 GB.

### Step 3: where the top-of-body lift sits (revision C, measured)

Each surface face of the solved car is assigned to the scripted part whose own surface it lies
on: the parts are rebuilt from the script at the nominal parameters, placed as the car is, and
sampled every 6 mm. Surfaces made by a cut (the tunnels, the cockpit opening, the airbox inlet)
are labelled by the cut. Every car face found a part within 3 cm, except the tyres, which are
not scripted parts here. Totals agree with `cfd/breakdown.py` to the newton (−21 N, 1774 N;
corrected 2026-12-06 for the wall-shear sign, which moved each part's net by 0 to 5 N).
Code: [`cfd/parts_breakdown.py`](cfd/parts_breakdown.py). Full car, newtons, downforce positive
(so a negative number is lift); "up-facing" means faces whose outward normal points more than
17° above horizontal.

| Part | Net | Up-facing | Down-facing | Side | Revision B net |
|---|---|---|---|---|---|
| Sidepods | **−611** | −435 | −102 | −74 | −556 |
| Nose and survival cell | **−391** | −116 | −209 | −66 | −276 |
| Front suspension (6 members) | −191 | −411 | +220 | −1 | −172 |
| Airbox and engine cover | −114 | −104 | 0 | −9 | −132 |
| Rear suspension (6 members) | −94 | −394 | +300 | −1 | −54 |
| Helmet | −27 | −11 | −14 | −1 | −21 |
| Mirrors | −18 | −67 | +49 | −1 | −13 |
| Brake drums | −16 | −70 | +53 | +1 | +14 |
| Halo | +24 | −35 | +59 | 0 | +23 |
| Cockpit opening (cut) | +55 | +55 | 0 | −1 | +18 |
| Airbox inlet (cut) | 0 | +18 | −18 | 0 | +2 |
| **Top of body, sum** | **−1383** | | | | **−1166** |
| Tyres (for comparison) | −685 | −866 | +190 | −9 | −664 |

Along the car (net, newtons, per 0.5 m of X; recomputed 2026-12-06 by face centre, with the
corrected sign. The first version of this table came from a quick script that was not kept; with
the old sign, the kept script reproduces it only to within 16 N per bin, so the table is
replaced, not patched. Script: `scripts/parts_compare.py` in the reviewer package):

| Part | X −1.5–0 | 0–0.5 | 0.5–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.0 | 3.0–3.5 | 3.5–4.0 |
|---|---|---|---|---|---|---|---|---|---|
| Sidepods | | | | **−233** | −201 | −122 | −21 | −29 | −6 |
| Nose and survival cell | +64 | −68 | −14 | −61 | **−124** | −85 | −51 | −28 | −26 |
| Airbox and engine cover | | | | | −53 | −52 | −8 | −1 | −1 |
| Front suspension | −114 | −77 | | | | | | | |
| Rear suspension | | | | | | | | −49 | −45 |

What it shows:

- **The sidepods carry 44 % of the top-of-body lift, mostly on their top surface, and most of it
  in their front metre (X = 1.0–2.0 m).** That is where the faired sidepod nose of D-64 turns
  the flow over the shoulder.
- **The survival cell's lift is mostly on its underside (−209 N),** between X = 1.0 and 2.5 m:
  the keel strip between the two tunnels, which sees the same above-ambient pressure as the
  tunnels.
- **The airbox is no longer a large term (−114 N).** The blend of revision B removed the bluff
  hump's wake; the lift that remains on top of the car sits on the sidepods and the cell.
- **Each suspension member works like a small wing at an angle:** strong suction on its upper
  face (−400 N per axle) and pressure under it (+220 to +300 N). The net is −191 N at the front
  and −93 N at the rear.
- **Not done, by instruction:** no fix. Whether a top-of-body lift of about 1.4 kN is out of
  line for a body shape like this one in ground effect is **not assessed**. Our **inference**,
  not checked: a curved top surface in free air is expected to make suction. That would make
  the missing floor load the larger problem, not the top.

### Step 1: the known-answer case. Band written before the run; **passed** (2026-12-06)

**Case: the Southampton diffuser-equipped bluff body.** Vishnu supplied three documents:
- Senior's PhD thesis (2002);
- Ruhrmann and Zhang (2003);
- the Zhang, Toet and Zerihan review (2006).

The Senior and Zhang (2001) paper itself was not found; the thesis covers the same model and
data. Why this case, and the candidates not chosen: the previous version of this section, kept
in git (commit 47b1209).

**The published answer** (sources.md K-09), quoted in Senior §7.5 next to her own CFD:
- **Conditions:** h_r/d = 0.764 (h_r = 120 mm), moving ground, 20 m/s, Re = 1.8 × 10⁶.
- **Measured:** CL = −0.983 (downforce) ± 0.028 and CD = 0.314 ± 0.0038 (Senior App. A.1).
- **Senior's RANS:** FLUENT, Spalart-Allmaras, wall functions, a 650k-cell half model. It gave
  CL −0.878 (11 % low) and CD 0.311.
- **Flow type:** this height is in her "type A" flow, which is steady, symmetric and has no
  large separation on the ramp. It is the only regime she judged a steady half model fit to
  compute. Ruhrmann and Zhang report regions b to e as unsteady.

**The body:** scripted from the published dimensions (sources.md K-01..K-06,
[`cfd/known_answer.py`](cfd/known_answer.py)).
- **Read from the drawing:** the nose shape and the top-corner radius come from Senior's
  Fig. 4(b), whose labels are not legible in the scan.
- **Not published:** the side-plate thickness.

![Known-answer body](figures/known_answer/body.png)

**The setup:** the car's (K-12), through the same `write_case`. Only these change:
- the speed and turbulence intensity, which are the experiment's;
- the domain, which is the tunnel's test section;
- the positions of the refinement boxes.

The levels and the 10 mm cells under the body and in the diffuser are the car's.

**Pass band (fixed now, before any run):**

| Check | Pass if | Why this tolerance |
|---|---|---|
| CL at h_r/d = 0.764 | within ±15 % of −0.983, so between −0.836 and −1.130 | Our stated choice. A coarse, steady RANS with wall functions should land inside it; Senior's own, with another turbulence model, was 11 % low. A setup that misses underbody suction by a third or more cannot pass |
| CD at h_r/d = 0.764 | within ±20 % of 0.314, so between 0.251 and 0.377 | Our stated choice; RANS drag on a bluff base is less reliable than lift |
| Trend: CL at h_r/d = 0.382 (60 mm) | more downforce than at 0.764 | Senior §3.1: downforce increases "smoothly with decreasing height" from 0.764 to 0.382 (type A throughout). This checks that the setup gains suction as the gap closes, which is what the car's floor fails to do |
| Reported, not graded | centreline Cp at the diffuser inlet (published −1.529); the convergence of both runs under D-45 | |

The published curve between the two heights is only in a figure, so the 0.382 run is judged
on the trend, not on a number.

**If it fails, the setup is the problem:** the work stops and Vishnu is told. The car is not
touched.

#### Step 1 result: **PASS** (measured, 2026-12-06)

| Check | Published (measured) | This setup | Gap | Band | Result |
|---|---|---|---|---|---|
| CL at h_r/d = 0.764 (downforce) | 0.983 ± 0.028 | **0.954** | **−3.0 %** | ±15 % | **pass** |
| CD at h_r/d = 0.764 | 0.314 ± 0.0038 | **0.298** | **−5.0 %** | ±20 % | **pass** |
| Trend: CL at h_r/d = 0.382 | rises from 0.764 (§3.1) | **1.608**, up from 0.954 | | more than at 0.764 | **pass** |
| Centreline Cp, diffuser inlet, 0.764 (reported only) | −1.529 | −1.318 | 0.21 less suction | | reported |
| Senior's own RANS at 0.764 (context) | | CL 0.878 (−10.7 %), CD 0.311, inlet Cp −1.369 | | | |

| Run | Cells | Mesh | Solve, 3000 iterations | Converged (D-45) | Final p residual | y+ on the body (mean) |
|---|---|---|---|---|---|---|
| h_r = 120 mm | 174,711 (2 highly skewed faces) | 20 s | 557 s | yes: CL std 1e-8 of the mean | 1e-7 | 77 |
| h_r = 60 mm | 150,832 (2 highly skewed faces) | 19 s | 487 s | yes | 8e-8 | 78 |

What it shows:

- **The setup reproduces the published body's downforce within 3 % and drag within 5 %,**
  closer than the published RANS on the same body. The surface pressure follows the published
  shape along the underside: nose stagnation, suction under the nose, a flat region, the
  suction peak at the diffuser inlet, recovery along the ramp. The inlet peak is 14 % short
  of the measured value; Senior's CFD was 10 % short.
- **It gains suction as the gap closes:** CL rises by 69 % from 120 mm to 60 mm, and the inlet
  peak deepens from −1.32 to −2.02.
- **What this tests:** the solver, SST with these wall functions, the moving ground, 10 mm
  cells under a body and in a diffuser, the force integration, the half model and the
  doubling, in steady, attached ground-effect flow.
- **What it does not test:**
  - separated diffuser flow (Senior's regions b to e);
  - rotating wheels;
  - thin multi-element wings;
  - a body with a car's complexity.
- **One difference from the car stands out.** This case converges to residuals of 1e-7 with a
  steady force. On the car, the same setup never converges: p stalls at 1e-2, and downforce
  swings by ±20–34 % in every run. Our **inference**, not tested: the car's flow has separated
  or unsteady regions, which the outboard diffuser's reversed flow in revision C shows.
- **Mesh sensitivity (an extra run, not part of the band):** the 120 mm case on the medium
  mesh (h0 = 0.25 m; 308,324 cells; 17 min) gives CL 1.060 (+7.9 % against the measurement)
  and CD 0.325 (+3.4 %).
  - Coarse to medium moves CL by 11 %, so the coarse mesh's −3 % is partly luck of the mesh.
  - Both levels sit inside the band.
  - The H0.6 mesh study on the car should expect changes of this size.
- **By Vishnu's rule, step 2 (the floor alone) may now start.**

![Known-answer body, 120 mm: underside centreline Cp against the published inlet value](figures/known_answer/hr120_underside.png)
![Known-answer body, 60 mm](figures/known_answer/hr060_underside.png)

### Step 2: the floor alone. What "the floor works" means, written before any run (2026-12-06)

**The test piece:** the revision C floor and nothing else. That is the floor solid with its
bib, edge cut, tunnels (mouths open), two fences per side and floor-edge wing. There are no
wheels, no wings, no body above and no suspension. It sits at the nominal ride height and
rake: front 40 mm, rear 95 mm, 0.875°.
- **Setup:** the car's, through the same `write_case`: 50 m/s, the car's domain, the moving
  ground, and the car's refinement boxes in the floor region (floor4, gap5 at 10 mm, near3,
  the wake boxes), with level 7 at the fences and edge wing. The wing and contact-patch boxes
  are left out because those parts are absent.
- **The floor's top is open to the air here** (in the car the body covers most of it). So the
  force on the faces that look down, the "underside", is graded. The top is reported
  separately.

Its geometry, in the CFD frame (front axle x = 0, ground z = 0):

| | Inlet (x ≈ 0.55–1.0 m) | Throat (x ≈ 2.0–3.15 m) | Diffuser exit (x ≈ 4.05 m) |
|---|---|---|---|
| Tunnel roof above the ground | 230–200 mm | about 120–140 mm | about 317 mm |

The diffuser ramp is about 11° to the ground.

| # | The floor works when | Measured how | Source or reasoning |
|---|---|---|---|
| F1 | **The tunnel air goes forward the whole way:** on every sampled X plane in the tunnel (x = 0.8, 1.0, 1.2, 1.5, 2.5 m and in the diffuser), mean Ux > 0 and under 10 % of points reversed | the same planes and averaging as revision C (Y = 0.30–0.60 m) | A working underbody passes air from front to rear (Ruhrmann and Zhang 2003, intro). Revision B's stalled pocket is the failure case |
| F2 | **The air in the throat is faster than the free stream, so pressure under the floor is below ambient:** throat Ux/U∞ > 1 and Cp < 0 | the planes at x = 2.5 m, and the underside surface pressure from x = 2.0 to 3.15 m | Bernoulli. Step 1's body, measured and computed, runs its whole flat underside below ambient (Cp −0.3) with this setup. Revision C's tunnels ran at Cp +0.06 to +0.21, which is the failure |
| F3 | **The lowest pressure sits at the diffuser inlet:** the minimum underside Cp along the tunnel centre lies within ±0.3 m of x = 3.15 m | underside surface Cp along y = 0.45 m | Senior §3.1 and step 1: the suction peak is at the diffuser inlet |
| F4 | **The diffuser flow stays attached:** on the diffuser roof, faces with wall shear pointing upstream cover under 25 % of the roof's area, and the flow points downstream at the exit | wall shear on the roof faces, x = 3.15–4.05 m | Senior's type A, and Ruhrmann and Zhang on 10° diffusers: at most a closed bubble that reattaches before the exit. Ours is about 11° |
| F5 | **Downforce to beat: underside downforce ≥ 1850 N** (full floor, 50 m/s; CLA ≥ 1.23 m²) | the force on faces whose outward normal points down, doubled | Arithmetic: the band's floor is CLA 1.0 m² (1500 N). In revision C everything but the floor summed to −350 N (wings +1671, top of body −1336, wheels −685), so the floor must give at least 1850 N inside the car. Cross-check by **inference**: step 1's body loaded its planform at CLA/area 0.24 (120 mm) and 0.41 (60 mm). Our floor has 4.35 m² of planform and sits relatively lower (gap/length 0.02–0.03 against 0.09 and 0.05), so a floor that works like that body should reach 1.7 m² or more |

**The loop:** one change per run. Each run is logged with its reason, cells, minutes and
pictures. The loop ends when F1–F5 all pass. Only then may whole-car revision D be built,
once, with the floor as it ends here.

### Correction: the wall-shear sign (found 2026-12-06, before any donor result was read)

**What was wrong.** OpenFOAM's `wallShearStress` field is the stress the wall puts on the
fluid. It points *against* the flow next to the wall. Our scripts took it as the stress on the
body, pointing *with* the flow. So:
- the viscous part of every force we integrated from the surface had the wrong sign
  ([`cfd/breakdown.py`](cfd/breakdown.py), [`cfd/parts_breakdown.py`](cfd/parts_breakdown.py),
  [`cfd/floor_alone.py`](cfd/floor_alone.py));
- the floor grader's F4 counted forward-flowing faces as reversed, and the reverse.

**How it was found and checked (measured).** The surface integration was compared with the
solver's own force output (`forcesAll`, which does not use our sign) on three cases. With the
shear subtracted, the integration matches the solver; with it added, it does not:

| Case | Solver drag (N) | Surface, shear subtracted | Surface, shear added (old) |
|---|---|---|---|
| Revision C, whole car (last iteration) | 1811 | 1774 | 1602 |
| fa00, revision C floor alone | 287 | 293 (mean of last 500: 287) | about 115 lower |

**What changes (measured).**
- Downforce by region moves by 0 to 11 N; whole-car totals by 8 to 17 N. No conclusion drawn
  from downforce changes. Revision C's total by region is now −21 N (was −4 N).
- Drag by region rises by 8 to 61 N; whole-car totals by 115 to 172 N. The corrected totals sit
  closer to the solver's.
- CLA and CDA in every table come from the solver, so they do not change.
- The region tables above and in `chapter-notes.md`, and the step 3 part table, now show the
  corrected numbers. Where the text quotes a downforce by slice or by part, the change is under
  15 N and the text is unchanged except where noted.
- **F5's arithmetic:** with the corrected numbers, everything in revision C except the floor sums
  to −364 N (was −350 N), so the floor would need 1864 N inside the car. **The 1850 N mark is not
  changed** (Vishnu's instruction). The 14 N difference is reported here only.
- **F4's wording** ("wall shear pointing upstream") was written assuming the shear points with
  the flow. Its intent is unchanged: the flow next to the diffuser roof runs downstream, with
  reversed flow on under 25 % of the roof, and downstream at the exit. The grader now measures
  that intent with the corrected sign: reversed means wall shear τx > 0 in OpenFOAM's
  convention. This is a fix to the instrument, not to the criterion.

### Step 2, run fa00: the revision C floor alone, the baseline (measured, 2026-12-06)

Graded on F1–F5 as committed, with the corrected sign. 1,892,575 cells; mesh 3.0 min; solve
124.4 min for 3000 iterations (about 2.4 s per iteration with a Cycles render running beside it
for part of the solve, which slowed it; measured from the log). Downforce scatter over the last
500 iterations: 3.9 N.

| Criterion | Measured | Result |
|---|---|---|
| F1: forward the whole way, under 10 % reversed on every plane | x = 0.8 m: 10.1 % reversed (mean Ux/U∞ 0.64) | **fail** |
| F2: throat faster than U∞ and Cp < 0 | x = 2.5 m plane: Ux/U∞ 1.02, Cp −0.19. Underside throat mean Cp −0.18 | pass, narrowly (see the note below) |
| F3: lowest Cp within ±0.3 m of x = 3.15 | minimum Cp −1.52 at x = 3.26 m | pass |
| F4: diffuser attached | 2.1 % of the roof reversed; mean near-wall flow at the exit downstream | pass |
| F5: underside downforce ≥ 1850 N | **919 N** (solver total 651 N, drag 287 N) | **fail** |

**A mismatch between the written F1/F2 and the grader, settled before the donor result was
read.** The text of F2 names "the planes at x = 2.5 m"; F1 names x = 0.8, 1.0, 1.2, 1.5 and
2.5 m and the diffuser. The grader as first committed also sampled a plane at x = 3.0 m, inside
the throat, and graded F1 and F2 on it. The written text decides. The grader now grades F1 and
F2 on the planes the text names, and prints the stricter reading with the x = 3.0 m plane
alongside, marked "not graded". For fa00 the stricter reading fails F2 (x = 3.0 m: Ux/U∞ 0.86,
5 % reversed). Either way fa00 fails, on F1 and F5.

**Decision (Vishnu, 2026-12-06):** the written text governs: F2 is graded on the x = 2.5 m
plane only. The x = 3.0 m plane is printed on every run, marked "not graded". F1–F5 and the
1850 N mark are unchanged.

Pictures: [`figures/floor_alone/fa00_revC_underside.png`](figures/floor_alone/fa00_revC_underside.png),
[`figures/floor_alone/fa00_revC_planes.png`](figures/floor_alone/fa00_revC_planes.png). The
inlet stagnates (Cp +0.18 at x = 0.8–1.0 m); the suction peak at the diffuser inlet is real but
narrow, and the throat runs barely faster than the free stream. Our **inference**: this floor
loads half of what F5 asks for even with no car around it, so its shape, not the car's other
parts, is the first problem. As instructed, it is kept as the baseline and not repaired.

### Step 2A: the donor floor. Written before its run (2026-12-06)

**The instruction (Vishnu, 2026-12-06):** keep the revision C floor-alone run as the baseline,
stop repairing that floor and start from one known to work: the Southampton test body's
underside, at the car's floor length and width, inside the 2022 volumes. Grade it on F1–F5 as
committed above; F1–F5 and the 1850 N mark do not change.

**The test piece** (`carscript/donor_floor.py`, picture `figures/donor_floor/d00_geometry.png`):
- **Roof:** a flat roof 53 mm above the reference plane, from XF=2000 to the diffuser. Ahead
  of that, the inlet follows the lowest legal roof line (§5.4: 178 mm at XF=550).
- **Diffuser:** a 17° ramp from XF=3150 with its inlet rounded at R = 227 mm, up to XF=3763.
  From there to the exit at XR=450 it runs at 11.5° under the top limit. The exit roof is
  299 mm above the reference plane; the mean angle is 15.3°.
- **Keel:** RS-FLOOR-MID on Z=0, ending at XR=-550 with a straight tail up to the roof. Behind
  it the two tunnels merge into one diffuser.
- **Side plates:** the floor reaches Z=0 outboard of the §5.2 boundary along the whole tunnel,
  so the sides are sealed.
- **Not included:** fences, floor-edge wing, edge shelf cut and tunnel plan shaping. The bib
  is as in the car.
- **Placement and setup:** placed at the nominal ride height and rake (40/95 mm, 0.875°),
  with the same setup as the baseline floor-alone run (`python -m cfd.floor_alone run <case>
  --floor donor`).

**What the regulations do to the idea.** A single flat underside across the floor is not legal
in 2022:
- Art. 3.5.1(d) puts the keel strip (RS-FLOOR-MID, up to 270 mm each side of the centre line)
  on Z=0.
- Inside the §5.2 boundary, RV-FLOOR-BODY keeps the floor above the §5.4 line, which is 50 mm
  in the throat.

So the nearest legal form of the test body's flat underside is two flat-roofed channels at the
lowest legal roof, between the keel and the plates, merging into one diffuser behind the keel.
- §5.12 caps the floor's top at Z=310 at the exit, and §5.4 does not allow the ramp to start
  later and lower. Together they leave no room for a straight 17° ramp to the exit, hence the
  bend at XF=3763.
- Each tunnel in the throat is 300–330 mm wide (half-width 150–165 mm), close to the test
  body's d = 157 mm.

#### 2A item 1. Scaling: where the car's ride heights fall on the test body's downforce curve

The test body's measured curve (moving ground, 17° diffuser), all **measured** by Senior:
- **Type A (enhancement):** h_r/d from 0.764 down to 0.382; downforce rises as the body
  lowers.
- **Type B (plateau):** 0.382 to 0.210.
- **Maximum downforce:** at h_r/d = 0.210–0.217.
- **Type C:** a sharp drop below that (the flow switched at random between B and C at
  0.204–0.217), then a low, flat level (type D).

Ruhrmann and Zhang 2003 (**measured**, 5–20° diffusers) put the maximum at h_r/(d·θ) ≈ 0.7,
θ in radians; for 17° that is h_r/d ≈ 0.21.

Our analogue of h_r is the **roof-to-ground gap at the diffuser inlet** (XF=3150). With rake
it is 53 + hf + 0.875 (hr − hf) mm.

| Ride heights (front, rear) | Gap at diffuser inlet | (i) h/d, d = diffuser half-width 455 mm | (ii) h/(d·θ), θ = 17° | (iii) same diffuser area ratio: Senior h_r/d | (iv) h/d, d = floor half-width 790 mm |
|---|---|---|---|---|---|
| Nominal (40, 95) | 141 mm | 0.31 (type B) | 1.05 | 0.60 (type A) | 0.18 (past the drop) |
| Training, lowest corner (25, 60) | 109 mm | 0.24 (type B) | 0.80 | 0.46 (type A) | 0.14 (past the drop) |
| Training, highest corner (55, 130) | 174 mm | 0.38 (A/B edge) | 1.29 | 0.74 (type A) | 0.22 |
| Out of range, lowest (15, 60) | 107 mm | 0.24 (type B) | 0.80 | 0.46 (type A) | 0.14 (past the drop) |
| Out of range, highest (25, 130) | 170 mm | 0.37 (type B) | 1.26 | 0.72 (type A) | 0.22 |
| Drop-off on this reading | | at 96 mm | at 94 mm (0.7) | at about 37 mm | at 166 mm |

The committed sample (`design.csv`) spans 111–171 mm in training, 109–173 mm in the in-range
test and 109–168 mm in the out-of-range test.

**Which reading applies is not settled by the sources.** Both papers keep the body's width
and length fixed and vary only height (and angle), so they cannot say which length sets the
scale.
- **Our judgement (inference):**
  - (i)–(iii) are the relevant ones. The diffuser is bounded by the plates (±455 mm at its
    inlet); the flat strips outboard of the plates are not part of it, so (iv) uses the wrong
    width.
  - On (i) and (ii) every planned height sits on the plateau or at its top edge. None is past
    the drop-off, but the lowest cases are only 11–13 mm above it.
  - On (iii) every height sits in the enhancement region, well clear.
- **The front ride height barely moves the diffuser gap** (it enters at 0.125×). The
  out-of-range band (front 15–25 mm) therefore sits on the same part of the curve as training.
  Only a low **rear** ride height brings the diffuser near the drop-off.
- **Cautions:**
  - Ruhrmann and Zhang found the plateau and everything below it unsteady, with hysteresis
    near the maximum. A steady RANS answer near the lowest heights is less trustworthy than at
    nominal.
  - Senior suspected the underbody boundary layer in the drop at very low heights. Ours is
    relatively thinner: a flat-plate estimate gives about 39 mm at the diffuser inlet against
    a 107 mm gap, a ratio of 0.37, against about 18 mm and a 33 mm gap (0.55) on the test
    body at its maximum (**inference**).
  - The Reynolds number is about 8× Senior's.
- **The ranges are not moved** (they are committed, and the instruction says not to). 2C will
  check the low-rear corner directly.

#### 2A item 2. Legality: what the test piece must stay inside, and the check

| Article | Requirement | Donor floor | How checked |
|---|---|---|---|
| 3.5.1(a), App. 1 §5.1–5.20 | Floor Body inside RV-FLOOR-BODY | Inside; volume outside 0.0 L | Built by intersection with RV-FLOOR-BODY scripted from §5 (`carscript/rv_floor.py`); the trim removed 9.8 L of the raw shape, all outboard (§5.8 front plane, §5.14–5.17 floor-edge region); nothing in the tunnels or the diffuser |
| 3.5.1(b), App. 1 §2 | RS-FLOOR-PLAN obscured from below | Uncovered area 0 mm² (of 4.21 m²) | Plan projection against §2.1 less 10 mm (§2.2), trimmed by §2.3–2.4 |
| 3.5.1(c), App. 1 §4 | RS-FLOOR-REAR (triangle on Y=350) obscured from the side | Uncovered 0 mm² | Side projection |
| 3.5.1(d), App. 1 §3 | Floor on Z=0 over RS-FLOOR-MID | Off Z=0: 6 mm² of 1.05 m² (arc sampling) | Section at Z=0.5 mm |
| 3.4.1 | Nothing outboard of Y=1000 | Max Y 790 | Bounding box |
| 3.5.4 | Bib inside its region | Unchanged from the car (D-10, D-50) | As before |
| 3.5.1(e)–(h) | One continuous section per X/Y plane; tangent continuity, radii > 25 mm | **Not met for the radii and tangency** (sharp corners at plates, keel, sheet and the 11.5° bend), as in the car; one connected piece | Not scripted: a known simplification of the whole scripted car |
| 3.5.2, 3.5.3, 3.5.9 | Fences, floor-edge wing, plank | None in 2A; plank omitted (D-19) | – |

The scripted RV-FLOOR-BODY also showed **two compliance errors in the revision C car's floor**:
- **Planform:** the polyline runs up to 31 mm outside the §2.1e arc at the rear and stops up
  to 39 mm short of the §2.1g leading-edge arc (D-77).
- **Keel:** it joins RS-FLOOR-MID's points with straight lines, so 0.044 m² per side of
  RS-FLOOR-MID is not on Z=0 (D-78).

Both are listed for revision D below. Neither is fixed in the car now.

#### 2A item 3. Where each dimension comes from

| From the thesis (Senior 2002, logged as design choices) | From the rulebook (2022, Issue 13) | Our own choice |
|---|---|---|
| Ramp angle 17° (D-70) | Keel = RS-FLOOR-MID on Z=0 (A1-3.1, Art. 3.5.1d) | 3 mm margins under and over the legal lines (D-72) |
| Inlet radius = d/2 (D-71) | Lowest roof: §5.4 line, so a 50 mm throat and the ramp start at XR=-450 | d taken as the diffuser half-width, so R = 227 mm (D-71) |
| A flat roof close to the ground ahead of the diffuser (D-72) | Top limit §5.12, which ends the 17° ramp at XF=3763 and caps the exit | The 11.5° last part and its 8 mm sheet (D-73) |
| Side plates sealing the diffuser (D-75) | Plate position: outboard of the §5.2 boundary | Plates along the whole tunnel, not only the diffuser (Vishnu's "sealed sides"; D-75) |
| One diffuser between the plates; square base, sharp exit (D-74) | Planform §2.1, exit at XR=450, floor-edge region §5.14–5.17, front plane §5.8 | Keel tail ramp (D-76); 15 mm floor thickness (D-08); outer edge at 790 mm (D-09) |

**Grading:** F1–F5 exactly as committed. The grader also prints the same measures inside the
donor's own walls (between the keel and the plate), marked "diagnostics". The committed band
of Y = 0.30–0.60 m reaches past the donor's plate behind XF ≈ 1.67 m. The plate stands at
590 mm at XF=2000 and 455 mm at the diffuser inlet, so there the committed band also samples
the gap under the flat outboard floor. These diagnostics are
not part of the pass or fail.

**Order for 2B (only if 2A passes):** decided after the 2A result, one change per run.

**Candidates for revision D (not fixed now):**
- the suspension-arm lift (step 3): **logged as revision D item D-81 on 2026-12-07**, neutral
  suspension fairings (sources.md); no run until revision D;
- the sidepod-top lift (step 3);
- the planform outline (D-77);
- the keel arcs (D-78).

### Step 2A result: the donor floor, run fa_d00. **Passes F1–F5** (measured, 2026-12-06)

| Criterion (as committed) | fa00: revision C floor (baseline) | fa_d00: donor floor | Result for fa_d00 |
|---|---|---|---|
| F1: forward on every named plane, under 10 % reversed | 10.1 % reversed at x = 0.8 m | worst: 5.7 % at x = 3.9 m; mean Ux > 0 on all | **pass** |
| F2: x = 2.5 m plane Ux/U∞ > 1 and Cp < 0; underside throat Cp < 0 | 1.02, −0.19; −0.18 | **1.07, −0.32; −0.39** | **pass** |
| F3: lowest Cp within ±0.3 m of x = 3.15 m | −1.52 at x = 3.26 | −1.34 at x = 3.17 | **pass** |
| F4: under 25 % of the diffuser roof reversed; downstream at the exit | 2.1 %; downstream | 1.3 %; downstream | **pass** |
| F5: underside downforce ≥ 1850 N | 919 N | **1957 N** | **pass** (+107 N, 6 %) |
| Not graded: F1 and F2 with the x = 3.0 m plane | fail (0.86 U∞) | 1.05 U∞, Cp −0.51, 3 % reversed | would pass |
| Solver total downforce / drag (mean of last 500) | 651 N / 287 N | 1760 N / 374 N | |
| Downforce scatter (last 500) | 3.9 N | 10.0 N (0.6 %) | |
| Cells / mesh / solve | 1.89 M / 3.0 min / 124.4 min | 1.70 M / 3.6 min / 102.5 min | |

Full floor (half model doubled), 50 m/s, nominal ride height, the same setup as fa00 and step 1.
Final residuals: p 6.5e-5, U under 5e-5. Solve rate 2.05 s per iteration with nothing else
running. Max skewness 3.0. Pictures:
[`fa_d00_donor_underside.png`](figures/floor_alone/fa_d00_donor_underside.png),
[`fa_d00_donor_planes.png`](figures/floor_alone/fa_d00_donor_planes.png).

**The grading instrument.** The wall-shear sign fix (above) was made while this run was at
iteration 31, before any of its results were read. The run's own end-of-run grade still used
the old code, because the process had loaded it at the start. That grade failed F4 (98.7 %
"reversed", which was the sign error). It is kept in the reviewer package. The table above is
the regrade with the corrected grader.

What it shows (measured unless labelled):
- **The underside now runs faster than the free stream from x = 1.5 m to the diffuser inlet.**
  Ux/U∞ is 1.10 at x = 1.5 m, 1.07 at 2.5 m and 1.05 at 3.0 m. Cp runs −0.23 to −0.51. The
  revision C floor ran at 1.02 and −0.19 at best.
- **The suction peak sits at the diffuser inlet:** Cp −1.34 at x = 3.17 m on y = 0.45 m. That
  is the shape of step 1's known-answer body, scaled.
- **The inlet still stagnates a little:** Cp +0.30 at x = 0.8 m, Ux 0.83 U∞, with no reversed
  flow. It is the bluff front of the tunnels under the bib, as in revision C, but weaker.
- **Finding, not graded: the centre of the diffuser is separated.** Behind the end of the
  keel, the near-wall flow on the diffuser roof is reversed over y < 0.15–0.2 m, from
  x = 3.05 m to about 4.0 m (red in the underside picture; blue at y < 0.2 m on the
  x = 3.6 and 3.9 m planes). Measured inside the donor's own walls, 28 % of the diffuser roof
  is reversed; on the committed band (y = 0.30–0.60 m), 1.3 %. The committed band does not
  reach the centre, so F4 passes as written.
  - Our **inference** on the cause: the keel tail (D-76, our own choice). It climbs from
    Z = 0 at XR = −550 to the 53 mm roof at XR = −450, about 28°, far steeper than the 17°
    ramp beside it.
  - The test body has no keel, so the thesis gives no guide here.
  - It is not fixed. A change to the keel tail is not on 2B's list, so it needs Vishnu's
    decision.
- **The air over the floor's top separates at the leading edge** (blue above the floor at
  x = 0.8 and 1.2 m). In the car the body covers this surface. It is why the top and sides
  carry −199 N here.
- **Scaling check (2A item 1, written before the run):** the nominal ride height sits in the
  test body's plateau (h/d 0.31; the drop-off was put at 96 mm). The result agrees: no sign of
  a stall on the committed band.

**Next, as instructed: step 2B,** one change per run: tunnel shaping, fences, floor edge. Each
change is kept only if F1–F5 still pass. Nothing has run yet.

**Step 2B, proposed order (not run):**
1. **Floor edge** (the edge cut of D-61 and the edge wing of D-62). It is outboard of the plates, so it
   is the change least likely to disturb the tunnel. It answers whether the car's edge
   features hurt a floor that works.
2. **Fences** (two per side, D-63). They sit in the tunnel mouths, where revision C stagnated.
3. **Tunnel shaping** (revision C's tunnel roof and inlet line). This is the largest change,
   so it goes last, when the others are known.

Each run takes about 1 h 50 min on the mini, about 3 runs per 6 hours. The cover drafts render
first, then 2B, never at the same time.

### Step 2A follow-up: a gentler keel tail (run fa_d01). Written before the run (2026-12-06)

**The instruction (Vishnu, 2026-12-06):** one keel-tail run, the tail no steeper than the
diffuser ramp, confirmed legal; expectations written first. If it helps, it becomes the new
baseline; if not, revert. F4 is kept as written. The reversed-flow share across the full
diffuser width is printed on every run, marked "not graded". Step 2B is on hold.

**A geometry error found while designing this (measured).** fa_d00's keel did not have the tail
of D-76. The script added the tail's outline to the cavity, which was already empty there, so
the keel ended in a **square 53 mm step** at XF=3050. On the built solid, along y = 0, 100 and
140 mm, the underside is at Z=0 up to XF=3049 and at 53 mm from XF=3051. So fa_d00's centre
bubble sat behind a backward-facing step, not a 28° ramp. Our earlier inference ("about 28°")
was about a shape that was never built. fa_d00's results stand for the floor as built.

**The change (D-79):** behind XR=-550 the keel's underside leaves Z=0 on an arc of the
diffuser's own inlet radius (R = 227.5 mm) and then rises at 17°. Nothing else changes.
- It cannot leave Z=0 earlier: RS-FLOOR-MID must stay on Z=0 up to XF=3050 (Art. 3.5.1 d).
- At 17° it cannot catch the main roof, which starts 53 mm higher. It runs 22–33 mm under the
  roof as a centre ramp 300 mm wide and meets the roof within 4 mm at the exit.
- **Legal (measured):** Art. 3.5.1 (a) 0 L outside RV-FLOOR-BODY; (b) 0 mm² uncovered; (c)
  0 mm²; (d) 6 mm² of RS-FLOOR-MID off Z=0, the same as fa_d00. The rule trim removed the same
  9.8 L as before, so none of the tail.

**Not graded, new on every run:** the share of the diffuser roof with reversed near-wall flow,
over the full width (the centreline to the diffuser's outer wall) and in the centre
(y < 0.15 m). Regraded on the runs so far:

| | fa00 (revision C floor) | fa_d00 (donor, square step) |
|---|---|---|
| Diffuser reversed, full width | 1.5 % | 30 % |
| Diffuser reversed, centre y < 0.15 m | 0 % | 75 % |
| F4 as written (y = 0.15–0.70 m) | 2.1 % | 1.3 % |

**What we expect (written before the run):**
- The centre bubble shrinks: the centre share falls from 75 % to under 25 %, and the
  full-width share from 30 % to under 15 %.
- F5 does not drop: underside downforce at least 1937 N (fa_d00's 1957 N less twice its
  10 N scatter).
- F1–F4 still pass.

**Decision rule (written before the run):** the tail becomes the new baseline only if all
three hold: F1–F5 pass, the centre share at least halves (to 37 % or less), and the
underside is at least 1937 N. Otherwise fa_d00 stays the baseline and the tail is reverted
(the script keeps both: `DONOR` and `DONOR_T17`).

### Step 2A follow-up result: run fa_d01. **Keep rule met; the tail is the new baseline** (measured, 2026-12-06)

| Criterion (as committed) | fa_d00: donor, square step | fa_d01: donor, keel tail D-79 | Result for fa_d01 |
|---|---|---|---|
| F1: forward on every named plane, under 10 % reversed | worst 5.7 % at x = 3.9 m | worst 5.7 % at x = 3.9 m; mean Ux > 0 on all | **pass** |
| F2: x = 2.5 m plane Ux/U∞ > 1 and Cp < 0; underside throat Cp < 0 | 1.07, −0.32; −0.39 | **1.09, −0.40; −0.48** | **pass** |
| F3: lowest Cp within ±0.3 m of x = 3.15 m | −1.34 at x = 3.17 | −1.55 at x = 3.17 | **pass** |
| F4: under 25 % of the diffuser roof reversed; downstream at the exit | 1.3 %; downstream | 0.0 %; downstream | **pass** |
| F5: underside downforce ≥ 1850 N | 1957 N | **2187 N** | **pass** (+230 N on fa_d00, +12 %) |
| Keep rule: centre share (y < 0.15 m) ≤ 37 % | 75 % | **0 %** | **met** |
| Keep rule: underside ≥ 1937 N | | 2187 N | **met** |
| Not graded: diffuser reversed, full width | 30 % | 0 % | |
| Not graded: F1 and F2 with the x = 3.0 m plane | would pass | 1.08 U∞, Cp −0.64, 3.6 % reversed; would pass | |
| Solver total downforce / drag (mean of last 500) | 1760 N / 374 N | **1976 N / 355 N** | +216 N, −19 N |
| Downforce scatter (last 500) | 10.0 N | 0.01 N | |
| Cells / mesh / solve | 1.70 M / 3.6 min / 102.5 min | 1.69 M / 3.5 min / 92.0 min | |

Same setup as fa_d00 (full floor, half model doubled, 50 m/s, nominal ride height). Final
residuals: p 2.9e-7, U under 2e-8. Max skewness 3.0. Solve rate 1.84 s per iteration, nothing
else running. The run's own end-of-run grade used the current grader; the regrade agrees.
Pictures:
[`fa_d01_t17_underside.png`](figures/floor_alone/fa_d01_t17_underside.png),
[`fa_d01_t17_planes.png`](figures/floor_alone/fa_d01_t17_planes.png).

Against what we wrote before the run:
- **The centre bubble is gone, not just smaller.** We expected the centre share to fall to
  under 25 % and the full width to under 15 %. Both are 0 %. The check covers a real face set
  (0.142 m² of centre roof, about 11,000 faces). On every centre face the near-wall flow points
  downstream: the smallest −τx is +1.9 Pa, against −3.0 Pa in fa_d00.
- **F5 did not drop; it rose 230 N (12 %).** We had only predicted "no drop".
- **F1–F4 still pass.** F2 and F3 are both stronger.

What it shows (measured unless labelled):
- **The inflow is unchanged.** On the six inflow planes (x = 0.45–1.5 m), Ux, Cp and Cp0
  differ from fa_d00 by under 0.01, and the flow rate by under 0.8 %. The gain is made in the
  diffuser, not at the tunnel mouths.
- **The diffuser now recovers pressure in the centre.** The suction peak at the inlet deepens
  (Cp −1.34 to −1.55), and the throat runs faster (x = 2.5 m: 1.07 to 1.09 U∞).
- **The scatter fell from 10 N to 0.01 N.** Our inference: the square step shed an unsteady
  wake that kept the solution moving, and the ramp removed it.
- The inflow planes were sampled after the run, from its kept final fields. The run had loaded
  the runner before the sampling step was added.

**Decision (by the rule written before the run):** fa_d01 is the new floor-alone baseline,
`DONOR_T17` (D-79). fa_d00 is kept as the earlier result. Item 3 (front wing and front wheels)
runs on this floor.

### Step 2, item 3: the baseline floor with the front wing and front wheels. Written before the run (2026-12-06)

**The instruction (Vishnu, 2026-12-06):** hold step 2B. Run the baseline floor with the front
wing and the front wheels added, nothing else. Report how much underside downforce the floor
loses against the floor alone, and where the tunnel inflow changes.

**The test piece.**
- The baseline floor: fa_d01's if its keep rule holds, otherwise fa_d00's.
- The car's front wing, placed exactly as in the car. It is part of the same surface as the
  floor, as in the car, but it is not joined to anything: there is no nose.
- The right front tyre, as its own patch with the car's rotating-wall condition.
- Nothing else: no nose, survival cell, suspension, brake drum, sidepods or rear wheels.
- The setup is the floor-alone setup plus the car's own refinement boxes for the front wing
  (level 4) and the front contact patch (level 5).
- The car's front-wing nudge (at most 1.4 mm, to clear suspension members) is 0 here, because
  no members are present.

**What is measured (no pass mark; this is a measurement, not a gate):**
- Floor underside downforce, on floor faces only (x > 0.40 m, so the wing and the tyre are
  excluded), against the floor-alone run. The same F1–F5 numbers are printed, for information.
- Front-wing and front-tyre forces, separately.
- Tunnel inflow on six planes at x = 0.45, 0.6, 0.8, 1.0, 1.2 and 1.5 m, inside the tunnel's
  own band and under the roof: Ux, Uy, Uz, Cp, total pressure Cp0, reversed share and flow
  rate. The floor-alone run is sampled on the same planes from its kept final fields, so the two
  compare like for like.

**Our expectation (an inference, written down so it can be checked; not a gate):**
- The floor loses some underside downforce.
- The outboard part of the tunnel mouths (y above about 0.4 m, x = 0.6–1.2 m) sees lower total
  pressure from the front tyre's wake.
- The inboard part sees the front wing's downwash.

### Step 2, item 3 result: run fa_d01_front. **The floor loses 863 N of underside downforce (39 %)** (measured, 2026-12-06)

| Measure | fa_d01: floor alone (baseline) | fa_d01_front: + front wing + front tyre | Change |
|---|---|---|---|
| **Floor underside downforce** (floor faces only) | **2187 N** | **1324 N** | **−863 N (−39 %)** |
| Floor top and sides | −211 N | −305 N | −94 N |
| Floor total downforce / drag | 1976 N / 355 N | 1019 N / 247 N | −957 N / −108 N |
| Front wing downforce / drag | | 1174 N / 130 N | |
| Front tyre downforce / drag | | −330 N / 343 N | |
| All surfaces, final snapshot | 1976 N / 355 N | 1863 N / 719 N | |
| All surfaces, mean of last 500 (scatter) | 1976 N / 355 N (0.01 N) | 1880 N / 726 N (**91 N**) | |
| Tunnel flow rate at x = 0.45 m / 1.5 m (full car) | 12.1 / 4.7 m³/s | 7.7 / 3.7 m³/s | −36 % / −21 % |
| Throat at x = 2.5 m: Ux/U∞, Cp | 1.09, −0.40 | 0.85, −0.23 | slower, less suction |
| Suction peak at the diffuser inlet | −1.55 at x = 3.17 m | −1.09 at x = 3.17 m | |
| F1–F5, for information (no gate here) | all pass | F1 fails (30 % reversed at x = 0.8 m), F2 fails (0.85 U∞), F3 and F4 pass, F5 fails (1324 N) | |
| Diffuser reversed, centre and full width (not graded) | 0 %, 0 % | 0 %, 0 % | |
| Cells / mesh / solve | 1.69 M / 3.5 min / 92.0 min | 1.96 M / 4.4 min / 120.8 min | 2.42 s per iteration |

Same setup as fa_d01 plus the front wing and the right front tyre (rotating wall), with the
car's own refinement boxes for both. Max skewness 3.05. Pictures:
[`fa_d01_front_inflow_Cp0.png`](figures/floor_alone/fa_d01_front_inflow_Cp0.png) (total pressure on the six
inflow planes: floor alone, with the front end, and the difference),
[`fa_d01_front_underside.png`](figures/floor_alone/fa_d01_front_underside.png),
[`fa_d01_front_planes.png`](figures/floor_alone/fa_d01_front_planes.png).
On the tyre, the "reversed" colour of the near-wall picture means nothing: the wall itself moves.

**How sure the number is.** The face split comes from the final snapshot; the force history
is not split by face. The floor and wing share one patch, and that patch's downforce swings with a
standard deviation of 91 N over the last 500 iterations (range 2037–2387 N). The tyre's own
patch is steady (8 N). The final snapshot sits 9 N from the patch's 500-iteration mean. If all of
the swing were on the floor, the loss would lie within about 863 ± 180 N. It is real at any
point of the swing, but its third figure is not.

**A correction to the grader, made before this write-up.** The first split took every face
ahead of x = −0.25 m as front wing. The tyre reaches forward to x = −0.36 m, so its front face
was counted as wing: 1154 N and 245 N drag for the wing, −310 N and 227 N for the tyre. The
wing's faces end at x = −0.52 m and no face lies between −0.52 and −0.36 m, so the split now cuts at x = −0.44 m.
The tyre's corrected numbers match its own patch force (−330 N; 353 N mean drag). The floor's
numbers did not change. The first grade is kept as `floor_alone_grade_AS_RUN_first_split.json`.

**Where the tunnel inflow changes (measured, from the total-pressure maps):**
- **The outboard half of each tunnel mouth takes in dead air.** At x = 0.45–0.8 m, from
  about y = 0.40 m out to the plate and from the ground to the roof, total pressure falls from
  Cp0 = 1.0 to about 0 (−0.07 to 0.09 averaged over the outboard half). 56–63 % of that half has reversed flow.
- **The inboard half is untouched:** Cp0 0.98–1.01, no reversed flow, at every plane.
- **Downstream, the dead air mixes in but does not recover:** outboard Cp0 0.38 at x = 1.0 m,
  0.36 at 1.2 m and 0.54 at 1.5 m. Over the tunnel, mean Cp0 goes 0.48 → 0.77 from x = 0.45 to 1.5 m.
- **The outboard tunnel inlet edge now stagnates:** on y = 0.45 m the underside reaches Cp +0.38
  at x = 1.0 m.

**Where the downforce is lost (measured, underside faces by x):**

| x (m) | 0.37–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.15 | 3.15–4.05 (diffuser) | Sum |
|---|---|---|---|---|---|---|---|
| Change, N | +52 | −123 | −265 | −229 | −225 | −74 | −863 |
| of which inboard of y = 0.45 m | +26 | −73 | −156 | −151 | −191 | −68 | −613 |

The loss sits along the throat, and two thirds of it is inboard, where the air arriving at the
mouth was untouched. Our **inference**: the dead air blocks the outboard half of the mouth, so
less air enters, the whole tunnel runs slower, and the suction falls across the full width. The
diffuser itself still works (0 % reversed).

**Cause (inference, not measured):** mostly the front tyre's wake. The tyre ends at
x = 0.36 m and the floor starts at x = 0.43 m. The dead air at the mouth sits at y = 0.40–0.85 m,
low down, across from the tyre (y = 0.64–1.0 m) and spreading inboard of it along the ground. The
front wing's wake would show at the wing's height across the whole span, and it does not
show inboard. The wing's end plate (y ≈ 0.9 m) may add to it. Separating the two would take a run
with the tyre alone or the wing alone (about 2 h each). That is not run.

**Against our expectation (written before the run):**
- The floor loses downforce: yes, 39 %, more than we would have guessed.
- The outboard part of the mouths sees lower total pressure: yes, far lower (Cp0 ≈ 0, not just lower).
- The inboard part sees the front wing's downwash: **no.** Uz/U∞ in the tunnel at
  x = 0.45–0.8 m rises by 0.03–0.07 (upward, not down), and inboard total pressure is unchanged.

### Step 2, item 4: where to test the floor edge and fences. A proposal, not run (2026-12-06)

**Proposal: test them with the front end present, not on the floor alone.**

Reasons (each from a measurement above unless labelled):
1. **The front end is the largest effect on the floor that we know of:** −863 N underside,
   close to everything step 2A gained over revision C's floor (+1038 N) and almost four times
   what the keel tail gained (+230 N). Any edge or fence result
   measured without it is measured on a flow the car does not have.
2. **Both parts work in the region the front end changes.**
   - The fences (D-63) sit in the tunnel mouths. Alone, the mouths take in clean air
     (Cp0 = 1.0 over their whole width). With the front end, the outboard half is dead air.
     A fence's job on a floor is to steer that kind of air; alone, there is nothing for it to steer.
   - The floor edge (D-61 cut, D-62 edge wing) runs outboard of the plates. With the front
     end, the air there has Cp0 near 0 at x = 0.45–1.2 m. Alone, it has 1.0.
   - Our **inference**: a part could look harmful alone and helpful with the wake, or the
     other way round. The floor-alone answer would not carry over.
3. **The extra cost is moderate:** 1.96 M cells against 1.69 M, 2.4 s per iteration against
   1.8, about 2 h 5 min per run against 1 h 35 min. Memory: 56 % free while it ran.
4. **The catch: the front end makes the flow unsteady.** The patch's downforce swings by 91 N
   (sd) against 0.01 N alone. A change worth less than about 100–200 N cannot be told from a
   snapshot. Before any edge or fence run, three changes to the instrument, none to the car:
   - Put the front wing on its own patch, so the floor's force history is the floor's alone
     and its mean and scatter come from 500 iterations, not one snapshot.
   - Average the surface fields over the last 1000 iterations (OpenFOAM `fieldAverage`), so the
     face split and the planes are means too.
   - Write the keep rule before each run in units of that scatter: keep a change only if the
     floor's mean underside downforce rises by more than twice its standard deviation.
   This needs one rerun of fa_d01_front with the averaging, to give the new baseline and its
   scatter (about 2 h). It also shows how much the snapshot above differs from the mean.
5. **What the floor-alone case is still good for:** a quick check that a change builds,
   meshes and stays legal, and that it does not break the floor in clean air. It is not where a
   keep decision is made.

**Order, if approved:** the averaged rerun of the front-end baseline, then fences (they sit where
the dead air enters), then the floor edge. One change per run, each kept only by its pre-written
rule. Tunnel shaping stays last, as before. All of this is still on hold (step 2B) until Vishnu decides.

**What the front-end case still leaves out (design):** no nose, survival cell, suspension,
sidepods, rear wheels or rear wing. The full car's floor will see more than this. The front-end
case is a closer step, not the car.

### Step 2, item 3 follow-up: tyre only, then wing only. Written before the runs (2026-12-06)

**The instruction (Vishnu, 2026-12-06):** "do both diagnostic runs next (tyre only followed by
wing only) lets get to the root cause before we try anything else". The item 4 proposal and
step 2B stay on hold.

**The runs.** The baseline floor (`DONOR_T17`, D-79), as in fa_d01_front, with one front part each:
- **fa_d01_tyre:** the right front tyre only, the same solid, patch, rotating-wall condition and
  contact-patch box (level 5) as in fa_d01_front. The floor's surface file is byte-identical
  to fa_d01's.
- **fa_d01_wing:** the front wing only, the same solid and box (level 4) as in fa_d01_front.
  It is on its own surface `front_wing`, at the level it had inside `body` (5–6, feature edges
  6), so the floor's force history is the floor's alone.
- Everything else as fa_d01_front: 3000 iterations, h0 0.32, 50 m/s, the same planes.
- The case writer gained an optional `front_wing` surface (boundary conditions and a
  `forcesWing` record). Whole-car cases have no such surface and write as before. The
  `--front` case writes the same dictionaries as fa_d01_front.
- New in the grade, both runs: each patch's force history (mean and scatter of the last 500
  iterations). In both runs `body` is the floor alone, so the floor's underside snapshot can be
  checked against the floor's own mean.

**What we expect (inference, written before the runs):**
- **Tyre only:** most of the loss. The floor's underside downforce falls by at least two thirds
  of fa_d01_front's 863 N (to 1612 N or less). Total pressure in the outboard half of the
  mouth at x = 0.45–0.8 m is near 0, as in fa_d01_front.
- **Wing only:** a small loss, under one third of 863 N (underside 1899 N or more). Total pressure
  at the mouth stays above 0.8 across its width.
- The two losses need not add up to 863 N: the wing changes the air that reaches the tyre.

**Attribution rule (written before the runs).** Loss = fa_d01's 2187 N minus the run's floor
underside downforce. The share is that loss over fa_d01_front's 863 N.

| Tyre-only share | Wing-only share | Finding |
|---|---|---|
| ≥ 2/3 | ≤ 1/3 | the tyre is the main cause |
| ≤ 1/3 | ≥ 2/3 | the wing is the main cause |
| ≥ 1/3 | ≥ 1/3 | both contribute |
| < 1/3 | < 1/3 | neither alone: the loss comes from the two together |
| any other | | reported as measured, no finding |

Interaction = fa_d01_front's loss minus the sum of the two single losses, reported as measured.
If the floor's own force scatter in either run is larger than a tenth of 863 N (86 N), the
finding is labelled uncertain.

**Added on 2026-12-07, while fa_d01_tyre was solving (iteration 297) and before any of its results
were read: three checks on the tyre's own flow, from the papers in sources.md L-01 to L-03.** They
describe how our tyre behaves, so they are not part of the attribution rule above. They are
measured on fa_d01_tyre's final fields. The comparison with the papers is qualitative: their
wheels differ from ours in shape, scale, Reynolds number (0.5 million against our 2.4 million),
hub flow and blockage.
- **T1, jetting:** the highest Cp on the tyre's mid-plane (y = 0.82 m) within 30° ahead of the
  contact line. We expect above 1.0, which would show the squeeze at the contact line is
  resolved. The papers give 1.62–1.74 (L-02, Fackrell and Harvey's wheel).
- **T2, length of the reversed flow behind the tyre:** the furthest x on the tyre's mid-plane,
  below the axle height, where Ux < 0. L-03 reports about 0.75 D behind the axle, which would be
  0.54 m for our 720 mm tyre. The floor starts at 0.43 m.
- **T3, sideways flow at the ground toward the tunnel:** the mean Uy/U∞ at z < 0.05 m between the
  tyre's inner face (y = 0.64 m) and y = 0.40 m, at x = 0 to 0.43 m. Negative means toward the
  centreline, i.e. into the tunnel mouth's outboard half. L-02 describes flow leaving sideways
  from under the front of the wheel. We expect negative.

### Step 2, item 3 follow-up result, part 1: run fa_d01_tyre, floor + front tyre only (measured, 2026-12-07)

| Measure | fa_d01: floor alone | fa_d01_tyre: + front tyre only | fa_d01_front: + wing + tyre |
|---|---|---|---|
| **Floor underside downforce** (final snapshot) | **2187 N** | **1472 N (−715 N)** | 1324 N (−863 N) |
| Share of fa_d01_front's 863 N loss | | **83 %** | 100 % |
| Floor patch, mean of last 500 (scatter) | 1976 N (0.01 N) | 1303 N (**165 N**; range 963–1605 N) | (floor and wing shared one patch) |
| Floor top and sides (snapshot) | −211 N | −119 N | −305 N |
| Front tyre downforce / drag, mean of last 500 (scatter) | | −300 N / 405 N (17 N) | −330 N / 353 N (8 N) |
| All surfaces, mean of last 500 (scatter) | 1976 N / 355 N (0.01 N) | 1003 N / 680 N (164 N) | 1880 N / 726 N (91 N) |
| Tunnel flow rate at x = 0.45 m / 1.5 m (full car) | 12.1 / 4.7 m³/s | 9.4 / 3.6 m³/s | 7.7 / 3.7 m³/s |
| Throat at x = 2.5 m: Ux/U∞, Cp | 1.09, −0.40 | 0.91, −0.23 | 0.85, −0.23 |
| Suction peak at the diffuser inlet | −1.55 at x = 3.17 m | −1.10 at x = 3.17 m | −1.09 at x = 3.17 m |
| F1–F5, for information (no gate here) | all pass | F1, F3, F4 pass; F2 and F5 fail | F1, F2, F5 fail |
| Diffuser reversed, centre and full width (not graded) | 0 %, 0 % | 0 %, 0 % | 0 %, 0 % |
| Cells / mesh / solve | 1.69 M / 3.5 / 92.0 min | 1.73 M / 3.5 / 104.2 min (2.08 s per iteration) | 1.96 M / 4.4 / 120.8 min |

Same as fa_d01_front without the front wing: the same tyre solid, rotating wall and contact box.
Pictures: [`fa_d01_tyre_inflow_Cp0.png`](figures/floor_alone/fa_d01_tyre_inflow_Cp0.png),
[`fa_d01_tyre_underside.png`](figures/floor_alone/fa_d01_tyre_underside.png),
[`fa_d01_tyre_planes.png`](figures/floor_alone/fa_d01_tyre_planes.png). On the tyre, the
"reversed" colour means nothing: the wall itself moves.

**How sure the number is.** The floor has its own patch in this run. Its downforce swings
with a steady period of about 110 iterations and a standard deviation of 165 N, from the first
500 iterations to the last (means over 250-iteration windows: 1261–1440 N). Floor alone, it was
steady (0.01 N), so the tyre's wake makes the floor's flow swing. The final snapshot sits 49 N
above the patch's 500-iteration mean. If the whole offset were on the underside, the underside's
mean would be about 1423 N, a loss of about 764 N (89 %) (**inference**). The scatter is larger
than the 86 N written before the run, so **by that rule any finding that uses this run is
labelled uncertain**. For the tyre's share to fall below two thirds, the underside's mean would
have to be 1612 N or more: 140 N above the snapshot, within one standard deviation of the swing.

**Where the downforce is lost (measured, underside faces by x, change from fa_d01):**

| x (m) | 0.37–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.15 | 3.15–4.05 (diffuser) | Sum |
|---|---|---|---|---|---|---|---|
| fa_d01_tyre, N | +79 | −77 | −170 | −186 | −266 | −97 | −715 |
| of which inboard of y = 0.45 m | +69 | −37 | −104 | −114 | −201 | −86 | −473 |
| fa_d01_front (for comparison), N | +52 | −123 | −265 | −229 | −225 | −74 | −863 |

As with the wing present, the loss sits along the throat and the diffuser inlet, and two thirds
of it is inboard.

**Tunnel inflow (measured, total pressure Cp0 averaged over each half of the tunnel band;
reversed share in brackets):**

| x (m) | 0.45 | 0.6 | 0.8 | 1.0 | 1.2 | 1.5 |
|---|---|---|---|---|---|---|
| Tyre only: inboard half | 1.03 | 1.01 | 0.93 | 0.84 | 0.70 | 0.70 |
| Tyre only: outboard half | 0.25 (50 %) | 0.23 (35 %) | 0.67 | 0.78 | 0.62 | 0.58 |
| Wing + tyre: inboard half | 0.98 | 0.98 | 0.99 | 1.01 | 1.01 | 0.99 |
| Wing + tyre: outboard half | −0.07 (57 %) | −0.06 (63 %) | 0.09 (56 %) | 0.38 | 0.36 | 0.54 |

- The tyre alone puts dead air in the outboard half of the mouth, at the same place
  (y ≈ 0.45–0.85 m, ground to roof), but less dead than with the wing ahead of it (Cp0 0.25
  against −0.07).
- Downstream it differs: with the tyre alone, the low total pressure reaches the inboard half
  by x = 1.0 m (Cp0 0.84, then 0.70). With the wing ahead, the inboard half stayed at 0.98–1.01.
  Over the whole band, Cp0 at x = 1.5 m is 0.66 with the tyre alone and 0.77 with both.
- These are single snapshots of a flow that swings (above), so their second figure is not firm.

**The three tyre checks (written before the run's results were read; measured on the final
fields; the comparison with the papers is qualitative):**

| Check | Expected | Measured | Against expectation |
|---|---|---|---|
| T1: highest Cp on the tyre's mid-plane within 30° ahead of the contact line | above 1.0 (papers: 1.62–1.74) | **1.02**, at 16° from the bottom, 4° ahead of the contact line (60 faces) | met, barely; far below the papers |
| T2: furthest reversed flow behind the tyre on its mid-plane, below axle height | about 0.54 m (0.75 D, L-03) | **0.62 m** at the ground (z ≈ 0.02 m); 0.44 m at z ≈ 0.1 m; none at z ≈ 0.2 or 0.3 m | length of the size reported; the region is far flatter (only the lowest 0.1 m of the 0.35 m) |
| T3: mean Uy/U∞ at z < 0.05 m, y = 0.40–0.64 m, x = 0–0.43 m | negative (toward the tunnel) | **−0.16** (−0.17 to −0.15 over z = 0.01–0.04 m), with Ux/U∞ 0.39–0.44 | met |

- **T1, inference:** our model barely makes the pressure rise above 1 that marks the
  squeeze at the contact line, where the papers show 1.6–1.7. The contact patch's cells are
  level 5 (10 mm) and the model is steady. The jet that comes out of that squeeze is probably
  weaker in our model than in theirs.
- **T3, measured:** even so, the air near the ground between the tyre and the tunnel moves
  toward the centreline at a sixth of the free-stream speed, at about 40 % of the free-stream
  speed along x. That air feeds the outboard half of the mouth.
- **T2:** our reversed region is low and long, not the tall region the papers describe.
  L-02 says steady RANS does poorly in this region (**claimed**).

The finding, applying the rule written before the runs, is in part 2.

### Step 2, item 3 follow-up result, part 2: run fa_d01_wing, and the finding by the rule written before the runs (measured, 2026-12-07)

**Finding, by the rule:** tyre-only share 83 %, wing-only share 101 %. Both are at least a third,
so the row that applies is **"both contribute"**. It is **labelled uncertain**, because the floor's
force scatter in fa_d01_tyre (165 N) is larger than the 86 N set before the runs. **Interaction:**
863 − (715 + 876) = **−728 N**. The two single losses add up to 1591 N, nearly twice the loss with
both parts present. Either part alone costs the floor about as much as both together.

| Measure | fa_d01: floor alone | fa_d01_tyre: + tyre only | fa_d01_wing: + wing only | fa_d01_front: + wing + tyre |
|---|---|---|---|---|
| **Floor underside downforce** (final snapshot) | **2187 N** | **1472 N (−715 N)** | **1311 N (−876 N)** | **1324 N (−863 N)** |
| **Share of the 863 N** | | **83 %** | **101 %** | 100 % |
| Floor force scatter, last 500 iterations | 0.01 N | **165 N** | 21 N (final snapshot 7 N from the mean) | 91 N (floor and wing on one patch) |
| Floor top and sides (snapshot) | −211 N | −119 N | **−617 N** | −305 N |
| Floor total downforce / drag (snapshot) | 1976 N / 355 N | 1352 N / 269 N | 695 N / 327 N | 1019 N / 247 N |
| Front wing downforce / drag | | | 1543 N / 149 N | 1174 N / 130 N |
| Front tyre downforce / drag | | −300 N / 405 N | | −330 N / 353 N |
| All surfaces, mean of last 500 | 1976 N / 355 N | 1003 N / 680 N | 2244 N / 477 N | 1880 N / 726 N |
| Tunnel flow at x = 0.45 / 1.5 m (full car) | 12.1 / 4.7 m³/s | 9.4 / 3.6 m³/s | 11.3 / 4.5 m³/s | 7.7 / 3.7 m³/s |
| Tunnel total pressure Cp0, x = 0.45 m, inboard / outboard half | 1.00 / 1.00 | 1.03 / 0.25 | 1.00 / 0.98 | 0.98 / −0.07 |
| Tunnel static Cp at x = 0.45 / 0.8 m | 0.12 / 0.28 | −0.18 / 0.05 | **0.19 / 0.46** | −0.15 / 0.05 |
| Throat at x = 2.5 m: Ux/U∞, Cp | 1.09, −0.40 | 0.91, −0.23 | 1.05, −0.29 | 0.85, −0.23 |
| Suction peak at the diffuser inlet (x = 3.17 m) | −1.55 | −1.10 | −1.28 | −1.09 |
| F1–F5, for information (no gate here) | all pass | F2, F5 fail | F5 fails | F1, F2, F5 fail |
| Diffuser reversed, centre and full width (not graded) | 0 %, 0 % | 0 %, 0 % | 0 %, 0 % | 0 %, 0 % |
| Cells / mesh / solve | 1.69 M / 3.5 / 92.0 min | 1.73 M / 3.5 / 104.2 min | 1.93 M / 4.2 / 119.5 min (2.39 s per iteration) | 1.96 M / 4.4 / 120.8 min |

fa_d01_wing is the baseline floor with the front wing on its own surface, in the same place and at
the same refinement as in fa_d01_front. Checked on the output surfaces: the wing's wetted area
(1.1917 m², half model) and the floor's (5.3976 m²) are the same in both runs. The floor's force is
steady from iteration 500 on. Pictures:
[`fa_d01_wing_inflow_Cp0.png`](figures/floor_alone/fa_d01_wing_inflow_Cp0.png),
[`fa_d01_wing_underside.png`](figures/floor_alone/fa_d01_wing_underside.png),
[`fa_d01_wing_planes.png`](figures/floor_alone/fa_d01_wing_planes.png).

**Where the wing-only loss is (measured, underside faces by x, change from fa_d01):**

| x (m) | 0.37–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.15 | 3.15–4.05 (diffuser) | Sum |
|---|---|---|---|---|---|---|---|
| fa_d01_wing, N | −114 | −179 | −116 | −112 | −195 | −160 | −876 |
| of which inboard of y = 0.45 m | −96 | −115 | −79 | −71 | −132 | −144 | −635 |
| fa_d01_tyre, N | +79 | −77 | −170 | −186 | −266 | −97 | −715 |

**Mean underside Cp by x (measured, area-weighted, floor faces only):**

| x (m) | 0.4–0.8 | 0.8–1.0 | 1.0–1.2 | 1.2–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.15 | 3.15–4.05 |
|---|---|---|---|---|---|---|---|---|
| Floor alone | +0.17 | +0.25 | +0.03 | −0.19 | −0.35 | −0.37 | −0.60 | −0.40 |
| Tyre only | −0.02 | +0.13 | +0.06 | −0.10 | −0.21 | −0.21 | −0.41 | −0.32 |
| Wing only | **+0.39** | **+0.46** | **+0.21** | −0.05 | −0.25 | −0.27 | −0.46 | −0.27 |
| Wing + tyre | +0.05 | +0.17 | +0.03 | −0.02 | −0.13 | −0.18 | −0.44 | −0.34 |

**What the runs show (measured):**
- **The tyre and the wing take downforce from the floor by different routes.**
  - The tyre puts air with lost total pressure into the outboard half of the mouth (Cp0 0.25,
    50 % reversed at x = 0.45 m), which spreads inboard by x = 1.0 m.
  - The wing leaves the total pressure in the tunnels intact (Cp0 0.98–1.00 in both halves at every
    plane, no reversed flow). Instead the static pressure under the front of the floor and in the
    mouths is higher (underside Cp +0.39 against +0.17 at x = 0.4–0.8 m), so the tunnels carry less
    air and run slower. The loss is spread along the whole length, diffuser included.
  - The wing also lifts the floor's top: −617 N on the top and sides against −211 N alone. Most of
    that change (−261 N) is at x = 1.0–1.5 m, where the wing's wake (Cp0 ≈ 0) passes over the floor's
    top at z ≈ 0.2–0.35 m.
- **With both parts, the effects do not add.** The combined run looks like neither single run:
  - the static pressure at the mouth is low, as with the tyre;
  - the inboard half keeps Cp0 ≈ 1 to x = 1.5 m, as with the wing alone, while the outboard half
    carries more dead air than with the tyre alone (Cp0 −0.07 against 0.25 at x = 0.45 m);
  - the floor's top loses less than with the wing alone (−305 N against −617 N);
  - the tyre cuts the wing's own downforce from 1543 N to 1174 N.

**Against our expectation (written before the runs):**
- Tyre only, loss at least two thirds of 863 N: **met** (83 %). Outboard mouth Cp0 near 0:
  **partly** (0.25; it was −0.07 with the wing ahead).
- Wing only, loss under one third: **wrong.** The loss is 101 %. Mouth Cp0 above 0.8 across its
  width: **met** (0.98–1.00). The loss does not come through the wing's wake entering the tunnels,
  which is what we were looking for.
- "The two losses need not add up to 863 N": true, and by far more than we allowed for.

**What this means (inference, not measured):**
- In this model the floor's loss has no single root cause that a subtraction can find. Removing
  either part alone leaves the floor 715–876 N down. Whichever part is present, the floor loses
  about the same, by a different route each time.
- How the wing raises the pressure at the front of the floor is not measured. One reading is that
  the air leaving the wing's underside, near the ground, slows down as it recovers pressure, and
  reaches the floor's mouth slower than the free stream. Testing it would need the static
  pressure along the ground between the wing and the floor in fa_d01 and fa_d01_wing. That
  pressure is in the saved fields, but we have not sampled it.
- Every number here is a single steady RANS solution at one mesh. The tyre run's floor swings by
  165 N, so its share has an error of about ±20 % of 863 N. The rule's row would not change unless
  the tyre's share fell below a third, which needs an underside 427 N (2.6 standard deviations)
  above the snapshot.

Nothing further has been run. Step 2B, the item 4 proposal and any change to the car wait for Vishnu.

### Tyre model against the papers: what would close the gap, and its cost on the mini. Not done (2026-12-07)

**The instruction (Vishnu, 2026-12-07):** "the contact-patch peak and the drag do not match the
papers. Say in the gate report what would have to change to close that gap, and what it would cost
on the mini. Do not do it yet."

**The gap (measured against claimed):**
- **Pressure peak ahead of the contact line:** Cp 1.02 (fa_d01_tyre). The papers give 1.62–1.74
  on Fackrell and Harvey's wheel (L-02, claimed).
- **Drag:** CD ≈ 0.47 on frontal area (whole car, the first run at H0.5). L-01 quotes 0.602 for that wheel
  (claimed, second-hand). Lift CL 0.46 against 0.476 is close.
- **Our tyre's mesh now (measured):**
  - surface cells about 12 mm (levels 4–5);
  - a level-5 box (10 mm) at the contact patch;
  - no prism layers;
  - wall y+ median 259, 5–95 % range 62–906, with standard wall functions;
  - steady RANS (k-omega SST), 8 mm squash, closed flat side faces with no hub cavities (D-05).

**First, what the papers' numbers can and cannot say:** they are for a different wheel. Its shape,
hub, Reynolds number (0.5 million against our 2.4 million) and setting (isolated, not on a car)
all differ. Matching them on our own tyre would prove nothing by itself. A fair test needs the
same wheel in both: a known-answer wheel case, like step 1 was for the diffuser.

| What would have to change | Why (inference unless labelled) | Cost on the mini (estimate) |
|---|---|---|
| **1. A known-answer wheel case first:** an isolated wheel built from published dimensions (Fackrell and Harvey's, from the paper's text, not from anyone's CAD), on a moving ground, at the experiment's Reynolds number. Grade our setup against the experiment's own pressure peak, lift and drag. | Shows whether our setup, not our wheel, is what misses the peak and the drag. We would need the 1975 source itself; L-01 and L-02 quote it second-hand. | 1.5–2.5 M cells (half wheel, symmetric about its mid-plane), 2–3 h per steady run; 3–4 runs with a mesh check: **about 10–12 h, $0.** |
| **2. Finer cells at the contact line:** a thin box ahead of and behind the contact line, 2.5 mm (level 7) or 1.25 mm (level 8), and the tyre surface at level 6. | The peak sits in the wedge of air a few millimetres high where the tyre meets the ground. Our 10 mm cells cannot hold it. L-02 shows it in resolved unsteady runs (claimed). | +0.2 M cells (level 7) to +0.8 M (level 8); +0.3–1 GB; each front-end run 2.5–3 h instead of 2 h. **Fits.** |
| **3. Prism layers on the tyre and the ground,** to y+ 30–100 for the wall functions. | 95 % of our tyre faces sit above y+ 62 and many above 300, beyond where wall functions are meant to work. The drag depends on where the flow leaves the tyre's shoulders. | +0.3–0.6 M cells. snappy's layer step often fails in the thin wedge at the contact patch: allow 1–2 h of trial. **Fits.** |
| **4. Resolving the wall instead** (y+ about 1, low-Re SST, as the resolved papers do). | Wall functions assume an attached boundary layer; the shoulders and the contact wedge are not that. | First cell about 10 µm, about 20 layers: 3–6 M cells around the tyre and the ground, 5–9 GB. **Does not fit the front-end case on 8 GB.** Possibly the isolated half-wheel alone. |
| **5. Unsteady flow** (URANS with pimpleFoam; DES would need a far finer mesh). | L-02 says steady RANS does poorly in the wheel's near wake (claimed). Our tyre run's floor force swings with a 110-iteration period, a sign of an unsteady wake that steady RANS cannot settle. | Time step about 2.5e-5 s (Courant 0.5 on 2.5 mm cells at 50 m/s); 0.3–0.5 s to settle plus 0.3 s to average, so 25,000–30,000 steps at 3–4 s each: **1–1.5 days per run.** DES: does not fit. |
| **6. The tyre's own shape:** hub cavities and the rim, the shoulder radius, and the contact patch (squash against a plinth). | L-03: hub and duct flow moves the wake inboard (claimed). Our closed faces (D-05) have none, and the shoulder and contact shape set where the flow separates. | A design change (D-05, D-03), small in cells. Each change needs a run with the wing and floor present: about 2 h each. |

**Order, if approved:** 1, then 2 and 3 on the wheel case, then 2 and 3 on the front end. Item 6
only after the wheel case shows the setup can match a known answer. Items 4 and 5 are beyond what
the mini does in a working day. Wall time for 1–3: about 1.5–2 days of runs, $0.

**What the gap could mean for the floor (inference, not assessed):** a weaker contact-line jet and
20 % less drag than the papers suggest our tyre's wake could be smaller than a real one's. If
so, the floor's loss behind it would be larger, not smaller. Nothing has been run for this.

## Step 2C: the floor behind the front wing and tyre. Written before the runs (2026-12-07)

**The instruction (Vishnu, 2026-12-07):** "Fences at the tunnel mouths, tested with the front wing
and front tyre in place. One change per run. Before each run, write what you expect and the keep
rule. Target: move the tyre wake outboard of the tunnel mouth. If the fences help, try the floor
edge next, same setup, same rules." Revision D waits until "the floor keeps at least 1900 N of
underside downforce behind the wing and tyre", or until Vishnu says otherwise. There is no limit on
the number of runs. The band, the stop rule and the $0 spend are unchanged.

**Setup for every run in this step** (the item 4 instrument, now built):
- The baseline floor (`DONOR_T17`, D-79) with the front wing and the right front tyre, as in
  fa_d01_front: 3000 iterations, h0 0.32, 50 m/s.
- The wing is on its own surface (`front_wing`, the level it had inside `body`), so the floor's
  force record (`forcesBody`) is the floor's alone. The case writer's `--front-sep` mode; the
  snappy dictionary is the same as fa_d01_front's apart from the surface's name.
- The fields p, U, total pressure and wall shear are averaged over the last 1000 iterations
  (OpenFOAM `fieldAverage`, `--avg 1000`). The surface split, the inflow planes and the force by x
  are taken from the averaged fields. Checked on a 4-iteration test before use: the mean fields are
  written and sampled.
- The floor's force record gives its 1000-iteration mean, its standard deviation, and the
  standard error of that mean from four batch means of 250 iterations. The swing seen so far has a
  period of about 110 iterations, so the batch means are close to independent.

**The keep rule, for every change (written before any change is run):**
- The measure is the floor's underside downforce, from the averaged fields.
- The gain is that measure minus the same measure on the current baseline.
- **Keep the change only if all three hold:**
  1. The gain is more than 100 N, and more than twice the combined standard error, √(se_baseline² + se_run²).
  2. The floor's total downforce (its force record's 1000-iteration mean) does not fall.
  3. The part stays inside its regulation volume and limits, checked numerically.
- **Why 100 N:** a new part changes the mesh around it, so smaller differences can come from the
  mesh alone; 100 N is also about a fifth of what is missing to the 1900 N target.
- A kept change becomes the new baseline for the next run. A change that fails the rule is
  dropped, and the next run starts from the same baseline.
- **Target:** 1900 N or more of underside downforce on the averaged fields, with the wing and the tyre present.
- F1–F5 and the not-graded diffuser shares are reported for information only.

**Run fa_e00: the averaged baseline (no change to the floor).** It reruns fa_d01_front with the
instrument above. **What we expect:** the averaged underside downforce is within 100 N of
fa_d01_front's snapshot (1324 N). The floor's own force swings with a standard deviation of
50–150 N, and the standard error of its mean is below 30 N. Not a keep decision: it is the
reference for the first fence.

**Run fa_e01: fence 1 (D-80). Written before the run.**
- **The change:** one fence per side. Its leading edge is at Y = 450 mm, at the front of
  RV-FLOOR-FENCE (XF = 700). It curves outboard, from 34° to 48° to X, and joins the plate's front
  end at XF = 960–975. It runs from 1 mm above the §5.8 plane (about 34 mm above the reference
  plane) up into the floor. Air arriving outboard of Y = 450 mm is turned outboard of the plate
  instead of entering the tunnel. Fence volume 0.63 L for both sides; the mesh settings are
  unchanged (the fence is meshed at the thin-part level, as the diffuser sheet is).
- **Legality, checked numerically before the run:** inside RV-FLOOR-FENCE (0.004 L trimmed),
  angle to X at most 48° (limit 50°), vertical (limit 25° to Z). The floor still has no side fence
  (Art. 3.5.2 c requires one fence that obscures RS-FLOOR-FENCE from the side). That gap is the
  floor's, from before this step; it is recorded here, not fixed.
- **What we expect (inference):**
  - Total pressure in the tunnel at x = 0.8–1.0 m rises: outboard-half Cp0 from about 0.1 to more
    than 0.5.
  - The mouth is narrower, so the flow through the tunnel at x = 1.5 m changes little, by less
    than 10 %.
  - The underside downforce rises by 150–400 N.
  - The risk is that the fence, at up to 48° to the flow, separates on its inboard face and the
    tunnel inlet behind it acts as a diffuser that loses total pressure. Then the gain could be
    small or negative.
- **Keep rule:** as written above, against fa_e00.

### Step 2C literature review: how others deal with the front wheel's wake at the tunnel inlets (2026-12-07, before fence 1 runs)

**The instruction (Vishnu, 2026-12-07):** "also review literature on this problem and see how the
industry has solved this first to identify candidate solutions". Sources are in sources.md,
L-04 to L-10. Everything they say is **claimed**. They were read as text for principles; no car's
pictures, drawings or dimensions were used. Fence 1 was taken out of the queue until this review
was written; the averaged baseline (fa_e00) kept running.

**What we can and could not read:**
- **Read:** three technical articles on the 2022 floors (L-04 to L-06), one open-access DES
  study of the front wing and wheel (L-07, read in full), and one abstract (L-08).
- **Not read:** the academic studies on wheels and diffusers, and on vortex generators in ground
  effect (L-09, L-10); their full texts returned HTTP 403. Only titles and search-engine summaries
  were seen; they are leads, not findings.
- No source we read quantifies how much floor downforce a fence or an edge recovers behind a front
  wheel.

**How the sources say the problem is handled (claimed):**
1. **Fences at the inlets do two jobs** (L-04, L-06):
   - they keep the wheel's low-energy air away from the inlet by turning it outboard (the
     outwash role, which the 2022 rules limit to 50°, and 40° for the side fence);
   - they make streamwise vortices that run into the tunnel, speed up the inlet air and lower the
     pressure there.
   The outermost fence's vortex is the main one, and the inner fences are placed to feed it
   (L-06).
2. **The floor's front outer corner is shaped to protect the inlet** (L-05, L-06):
   - a ramp or a lowered outer leading edge ahead of the tunnel raises the pressure outside, so
     more air is drawn into the inlet;
   - the outer fence is extended forward and made taller.
3. **The floor's side edge is sealed by vortices, not by skirts** (L-04, L-05): curls, ripples
   and edge wings make vortices along the side that keep outside air out of the low pressure
   underneath.
4. **The front wing sets where the wheel's wake goes** (L-07, L-08):
   - whether the wing's vortices pass inboard or outboard of the wheel changes the interaction;
   - more flap incidence pushed the wheel's lower wake inboard and lowered its energy at the
     underbody intake (L-07, DES, no underbody modelled);
   - a coherent vortex from the wing's lower edge is what keeps the wheel's wake out to the side.
5. **Leads not read (L-10):** wheels hurt a diffuser by blocking its inflow, by feeding their wake
   into it, and by weakening its vortices.

**How this maps onto what we measured (inference):**
- **The tyre's route** is dead air entering the outboard half of the mouth, fed at the ground by
  sideways flow toward the centreline (Uy/U∞ −0.16, check T3). That is the outwash fence's job
  (point 1) and the lowered outer leading edge's job (point 2).
- **The wing's route** is higher static pressure under the front of the floor, with clean total
  pressure. A fence's vortex that lowers the pressure at the inlet (point 1) and an outer ramp
  that draws more air in (point 2) both act on that.
- **What the floor alone cannot fix:** where the wing sends the wheel's wake (point 4). In our
  model that is a change to the wing, outside the floor. It is listed below, but not run without
  Vishnu's go-ahead, since it changes the car's front wing and so the whole car.

**Candidates, in the order they will be run, one change per run:**

| # | Candidate | Source (claimed) | Which route it targets | Our design (written before each run) |
|---|---|---|---|---|
| 1 | Outwash fence: leading edge at the wake's inner boundary, turning outboard to the plate | L-04, L-06 | tyre | D-80, run fa_e01 (already written) |
| 2 | Vortex fence: a fence at a small angle to the flow, whose lower edge sheds a streamwise vortex into the tunnel | L-04, L-06 (L-09 not read) | wing and tyre | inboard of the dead air, angled to put its vortex into the tunnel |
| 3 | Outer fence extended forward and taller, into the forward lobe of RV-FLOOR-FENCE (App. 1 §7.1 e–i) | L-06 | tyre | combined with whichever of 1–2 is kept |
| 4 | Two or three fences feeding one vortex | L-06 | both | after 2, if a vortex fence helps |
| 5 | Lowered outer leading edge or outer ramp ahead of the plate (floor edge, step 2 of the instruction) | L-05, L-06 | both | only if fences help, as instructed |
| 6 | Edge vortices along the plate (curl or edge wing, Art. 3.5.3) | L-04, L-05 | sealing | after 5 |
| 7 | Front wing: outboard flap incidence and the lower-edge vortex | L-07, L-08 | where the tyre's wake goes | **not run without Vishnu's go-ahead** (it changes the wing) |

The keep rule, the target (1900 N) and the setup are as written above, unchanged by this review.

#### Addendum: three papers Vishnu supplied (L-11 to L-13), read before fence 1's result (2026-12-07)

Vishnu found two of the studies that had returned HTTP 403 and sent a related third one. All
findings are **claimed** by their authors. The papers use a simple bluff body, plain cylinder wheels
and a stationary ground, so they are used for mechanisms, not numbers.

**What they add:**
1. **The mechanism we measured is the one they describe** (L-11, L-12):
   - a wheel beside the body weakens the diffuser's side vortices and the pressure drop along it;
   - its wake runs along the body and blocks the diffuser exit;
   - in the wind tunnel, wheels near the body pushed more air to the sides and less into the
     underbody.
   This matches our tyre route: sideways flow at the ground feeds dead air into the outboard mouth.
2. **Their main remedy is vortices** (L-11, L-12): "Vortex development is critical". Strong
   underbody vortices "wall off" the wheel's wake. They name strakes or vortex triggers. Under
   our rules, the only place for these at the inlet is the fence volume (Art. 3.5.2,
   RV-FLOOR-FENCE). So their remedy is our candidate 2, the vortex fence, which moves ahead of
   the floor-edge items.
3. **Plates that force freestream air in** (L-11) is the same idea as the outer ramp or lowered
   outer leading edge (candidate 5).
4. **Distance matters** (L-11): the loss fell from −24 % CL at 3 wheel thicknesses to almost
   none at 5. The analogue for us is moving the outer edge of the tunnel mouth inboard, away from
   the tyre, at the cost of inlet width. Added as candidate 8, a floor-edge item.
5. **Fully sealed sides may not be best at our diffuser angle** (L-11, citing George): for
   diffusers of 10° and more, the best skirt gap was above zero, because a gap lets the leeward
   edge vortices form. Our donor floor seals the tunnels along their full length (D-75, Vishnu's
   step 2A instruction) at a 17° diffuser. Added as candidate 9. It is **not run without Vishnu's
   go-ahead**, because it reverses his "sealed sides" instruction.
6. **How tall a vortex device should be** (L-13, airfoil, not ground effect):
   - the vortex forms on the device's leeward side and is strongest at its trailing edge;
   - its strength grows only as the logarithm of height, while drag keeps growing.
   For the vortex fence this means two things. Its trailing edge should end where we want the
   vortex, at the mouth. A fence much taller than the local boundary layer buys little extra
   vortex.
7. **A warning on our tool** (L-12): at a 13.5° diffuser, the same kind of steady RANS with wall
   functions missed a partial separation the experiment showed, and so over-predicted downforce.
   Our diffuser is at 17°. Any gain we measure is therefore **measured in our model**. Whether it
   would hold in a test is **not assessed**. Drag from this kind of model was 50–100 % off in
   L-11 and L-12, which agrees with our tyre drag gap.

**Revised candidate order** (fence 1 stays first because it is built and queued; one change per
run; keep rule unchanged):

| # | Candidate | Source (claimed) | Route | Note |
|---|---|---|---|---|
| 1 | Outwash fence | L-04, L-06 | tyre | D-80, run fa_e01 |
| 2 | Vortex fence, trailing edge at the mouth, low angle to the flow | L-04, L-06, L-11, L-12, L-13 | both | raised in priority by L-11/L-12 |
| 3 | Outer fence forward and taller (§7.1 lobe) | L-06 | tyre | with whichever of 1–2 is kept |
| 4 | Two or three fences feeding one vortex | L-06, L-11 | both | after 2, if a vortex fence helps |
| 5 | Lowered outer leading edge or outer ramp | L-05, L-06, L-11 | both | floor edge, only if fences help |
| 6 | Edge vortices along the plate (curl or edge wing, Art. 3.5.3) | L-04, L-05, L-11 | sealing | floor edge |
| 8 | Outer edge of the mouth moved inboard, away from the tyre | L-11 (distance) | tyre | floor edge; trades inlet width |
| 9 | Gap under the side plate so the edge vortex can form | L-11 (George) | sealing | go-ahead given 2026-12-07; D-82; floor alone first |
| 7 | Front wing flap incidence and lower-edge vortex | L-07, L-08 | where the wake goes | go-ahead given 2026-12-07; own keep rule below |

#### Go-ahead on the two held items (Vishnu, 2026-12-07), written before either runs

**The instruction:** "Go-ahead on both held items." The run order above stands.

**1. Gap under the side plate (candidate 9, D-82).** In Vishnu's words: "Check it stays legal.
Test it floor-alone first, since the edge vortex should form without the front end, then with the
wing and tyre in place."

- **What "sealed" means in our model (measured on the geometry, 2026-12-07):**
  - the side plates already stop at the reference plane (Z=0), not at the ground. That leaves
    40 mm of clearance at the front axle and about 95 mm at the exit (D-20, D-21, nominal rake);
  - from XF 2000 back to the exit the plate's lower edge is on Z=0;
  - along the diffuser, the rules' floor-edge trim (§5.14–5.17) leaves only a thin strip on Z=0:
    45 mm wide at XF 3400, 20 mm at XF 3700 and 9 mm at XF 4000.
  So a "gap" here means raising the plate's lower edge above Z=0. It cannot be lowered: Z=0 is
  the bottom of RV-FLOOR-BODY.
- **Design g01 (our choice):**
  - the lower edge is raised to Z=20 mm from XF 3150 (diffuser inlet) to the exit, outboard of the
    tunnel's outer wall; 1.7 L of material is removed;
  - ahead of the diffuser the plate stays on Z=0, because L-11 advises skirts where the wheels'
    blockage is large and vortices along the diffuser;
  - 20 mm is our choice: none of the papers gives a size. If it helps, the next step is 40 mm.
- **Legality (measured):** the Art. 3.5.1 checks give the same answers as the baseline floor:
  - (a) no volume outside RV-FLOOR-BODY;
  - (b) RS-FLOOR-PLAN fully covered from below;
  - (c) RS-FLOOR-REAR fully covered from the side;
  - (d) RS-FLOOR-MID uncovered on Z=0: the same 6 mm² as the baseline. The gap is far outboard of
    the keel.
  A test (`test_side_gap_variants_keep_art_3_5_1`) now holds every gap variant to these checks.
- **Runs:**
  - floor alone first: the baseline is the donor floor alone, run averaged (fa_e00f, the same
    floor as fa_d01, `--avg 1000`, no front end), then fa_g01f;
  - then with the wing and tyre, on whichever floor is the step 2C baseline at that time.
  The keep rule is the step 2C rule, applied to each pair. The with-front run follows only if the
  floor-alone run keeps.
- **What I expect (written before the run):**
  - floor alone: the plate's lower edge sheds a vortex into the diffuser's outer side, and the
    underside downforce in the diffuser bins (x 3.15–4.05 m) rises by 0–150 N;
  - it may well fall instead, because the strip on Z=0 is already narrow there and 20 mm extra
    clearance may only let outside air leak in. Low confidence;
  - the bins ahead of x 3.15 m should change by under 50 N.

**2. Front-wing changes (candidate 7).** "Allowed, one at a time. Keep rule for any wing change:
floor underside downforce plus front-wing downforce must go up together, not the floor alone.
Report both, and the front share."

- **Keep rule for a wing change** (replaces the floor-only rule for these runs):
  1. the sum, floor underside downforce (mean fields) plus front-wing downforce (1000-iteration
     mean), rises by more than max(100 N, 2√(se_b² + se_r²)), with each se the batch-means
     standard error of that sum;
  2. the floor patch's total downforce does not fall;
  3. the wing stays inside its regulation volumes and limits (Art. 3.9, Front Wing), checked as for the
     car.
  This reads "go up together" as the sum rising, so a change that buys floor downforce by losing
  more wing downforce is not kept. If Vishnu meant that each must rise on its own, item 1 becomes
  two conditions; this will be flagged in the first wing run's report.
- **Reported for every wing run:** floor underside, floor total, wing downforce, their sum, and
  the front share = wing / (wing + floor total). The front share is of this part-car only (no rear
  wing, no body). It is not the car's balance.
- **Order:** last, after the floor-edge items, as written above. The design of each wing change
  will be written before its run.

### Step 2C result: run fa_e00, the averaged baseline. **As expected; the reference for every step 2C change** (measured, 2026-12-07)

| Quantity | Expected | fa_e00 (mean of iterations 2001–3000) | fa_e00 snapshot (iteration 3000) | fa_d01_front snapshot |
|---|---|---|---|---|
| Floor underside downforce | within 100 N of 1324 N | **1335 N** | 1311 N | 1324 N |
| Floor top and sides | – | −314 N | −323 N | – |
| Floor total (force record) | – | 1020 N | – | – |
| Floor total: SD over the 1000 iterations | 50–150 N | 89 N | – | – |
| Floor total: SE of the mean (4 batch means) | under 30 N | 6.7 N | – | – |
| Floor total: the 4 batch means | – | 1005, 1018, 1021, 1037 N | – | – |
| Front wing downforce | – | 1170 N (SD 5 N) | – | – |
| Front tyre downforce | – | −322 N (SD 8 N) | – | – |
| Front share, wing ÷ (wing + floor total) | – | 53 % | – | – |
| Shortfall to the 1900 N target | – | **565 N** | – | – |

Underside by x (N), mean fields against the snapshot:

| x (m) | 0.37–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.15 | 3.15–4.05 |
|---|---|---|---|---|---|---|
| Mean | −28 | −16 | 136 | 228 | 618 | 396 |
| Snapshot | −11 | −111 | 169 | 246 | 608 | 409 |

At the tunnel mouth (mean fields, area-weighted inside the tunnel and below the roof):

| x (m) | Cp0 inboard of Y 0.45 m | Cp0 outboard | Ux/U inboard | Ux/U outboard |
|---|---|---|---|---|
| 0.80 | 0.86 | −0.04 | 0.82 | −0.04 |
| 1.00 | 0.90 | 0.27 | 0.84 | 0.27 |
| 1.20 | 0.88 | 0.43 | 0.88 | 0.50 |
| 1.50 | 0.83 | 0.54 | 0.93 | 0.71 |

- **All three expectations hold** (measured). The averaged underside is 11 N above fa_d01_front's
  snapshot, the swing's SD is 89 N, and the SE of the mean is 6.7 N.
- **The batch means drift upward by 32 N** across the window (1005 to 1037 N). The floor's force
  is close to settled, but not fully, at 3000 iterations. The SE from four batch means includes
  part of that drift. It is small against the 100 N floor of the keep rule. Every change run uses
  the same window, so the comparison is like for like.
- **The one bin the snapshot misreads is 1.0–1.5 m:** −111 N in the snapshot against −16 N in the
  mean. That is where the unsteady dead air at the mouth sits. This is why the keep rule uses
  averaged fields.
- **The outboard half of the mouth is dead** at x = 0.8 m: Cp0 −0.04, no net forward flow. It
  recovers only to 0.27 by x = 1.0 m. Inboard of Y = 0.45 m the air is nearly undisturbed
  (Cp0 0.86–0.90). This is the baseline against which fence 1's expectation (outboard Cp0 at
  x 0.8–1.0 to above 0.5) will be read.
- **Keep threshold for fa_e01:** max(100 N, 2√(6.7² + se_run²)), which will be 100 N unless the
  run's SE exceeds 50 N.
- F1, F2 and F5 fail and F3 and F4 pass, as in fa_d01_front (for information only).

### Step 2C result: run fa_e01, fence 1 (D-80). **Not kept: +22 N, under the 100 N threshold** (measured, 2026-12-07)

| Quantity (mean fields) | fa_e00 baseline | fa_e01 fence 1 | Change | Expected |
|---|---|---|---|---|
| Floor underside downforce | 1335 N | 1357 N | **+22 N** | +150 to +400 N |
| Floor total (force record, mean) | 1020 N | 1049 N | +28 N | – |
| Floor force SD / SE of mean | 89 / 6.7 N | 103 / 13.8 N | – | – |
| Keep threshold, max(100, 2√(6.7² + 13.8²)) | – | 100 N | – | – |
| Front wing / front tyre | 1170 / −322 N | 1170 / −323 N | 0 / −1 N | – |
| Floor drag | 244 N | 242 N | −2 N | – |
| Outboard-half Cp0 at the mouth, x 0.8 / 1.0 m | −0.04 / 0.27 | −0.02 / 0.29 | +0.02 / +0.02 | above 0.5 |
| Underside snapshot at iteration 3000 (not used) | 1311 N | 1480 N | +169 N | – |

- **Keep rule:** (1) fails, since +22 N is under 100 N; (2) holds, the floor total rose 28 N;
  (3) holds. **Fence 1 is dropped. fa_e00 stays the baseline.**
- **Every x bin moved by 1–6 N.** The fence changed nothing measurable along the floor.
- **The expectation was wrong, and the reason is measured.** A Cp0 map of the mouth at x = 0.8 m
  (mean fields, 2 cm × 5 cm bins) shows the dead air fills the whole height from the ground to
  the roof between Y 0.45 and 0.70 m. Its inner edge (Cp0 0.3–0.8) is already at Y 0.35–0.45 m.
  The same dead air is present at x = 0.45 m, ahead of the floor and ahead of RV-FLOOR-FENCE's
  front (XF ≈ 694 at Y 450). So the tyre's wake has spread about 0.2 m inboard of the tyre's inner
  face **before** it reaches the fence volume. Fence 1, at Y 0.45–0.69, stands inside the wake
  and turns air that is already dead. With fence 1 the map is the same to within ±0.1.
- **The snapshot would have misled.** At iteration 3000 the snapshot shows +169 N; the mean shows
  +22 N. Without the averaged fields this fence would have been kept.
- **What this means for the next candidates (inference):**
  - a fence inside RV-FLOOR-FENCE cannot reach where the wake forms. It can only act on the
    wake's inner edge (Y ≈ 0.35–0.45 m) or seal the mouth from it;
  - candidate 3 (fence forward and taller) is still behind the point where the wake has formed
    (the §7.4/7.5 cut keeps material near the ground behind XF 650);
  - the remedies that act on the wake's source are the front wing (candidate 7) and moving the
    mouth's outer edge inboard (candidate 8).

### Step 2C, run fa_e02: the vortex fence alone (D-83). Written before the run (2026-12-07)

- **The change from the baseline (fa_e00):** one fence per side from XF 700, Y 400 to XF 1000,
  Y 485, at 12° to 20° to X. Same plate, height and trim as fence 1. Fence 1 is not present
  (it was dropped). Inside RV-FLOOR-FENCE with nothing trimmed; angle ≤ 20° (limit 50°).
- **Why:** it sits on the inner edge of the wake measured in fa_e00 and fa_e01. It is at a low
  angle so its outboard face stays attached and its lower edge sheds a coherent vortex. Its
  trailing edge ends at the mouth.
- **What we expect (inference, low confidence):**
  - the vortex from its lower edge turns air under the edge outboard near the ground, but above
    its core it turns air inboard. It may therefore pull wake air inboard at the upper levels as
    much as it pushes it out below;
  - the underside changes by −100 to +150 N. A gain above 100 N is possible but less likely than
    not;
  - if it helps, the 0.37–1.5 m bins and the inboard-of-Y-0.45 share rise first;
  - outboard-half Cp0 at the mouth (x 0.8 m) moves by less than 0.2.
- **Keep rule:** as written for step 2C, against fa_e00 (1335 N, SE 6.7 N).

### Step 2C result: run fa_e02, the vortex fence (D-83). **Not kept: +5 N** (measured, 2026-12-07)

| Quantity (mean fields) | fa_e00 baseline | fa_e02 vortex fence | Change | Expected |
|---|---|---|---|---|
| Floor underside downforce | 1335 N | 1339 N | **+5 N** | −100 to +150 N |
| Floor total (force record, mean) | 1020 N | 1013 N | −7 N | – |
| Floor force SD / SE of mean | 89 / 6.7 N | 123 / 10.5 N | – | – |
| Front wing / front tyre | 1170 / −322 N | 1168 / −319 N | −1 / +2 N | – |
| Outboard-half Cp0 at the mouth, x 0.8 / 1.0 m | −0.04 / 0.27 | −0.01 / 0.23 | +0.03 / −0.04 | change under 0.2 |
| Underside snapshot at iteration 3000 (not used) | 1311 N | 1650 N | +339 N | – |

- **Keep rule:** (1) fails, since +5 N is under 100 N; (2) fails, the floor total fell 7 N;
  (3) holds. **Not kept. fa_e00 stays the baseline.**
- **Every x bin moved by under 8 N.** The expectation held: no measurable gain.
- **What the fence did at the mouth:** at x = 0.8 m it moved the wake's inner edge inboard above
  the fence's lower edge. At Y 0.40 m, Cp0 fell from 0.33–0.58 to 0.16–0.25 at z 0.08–0.18 m. It
  moved it outboard below, where Cp0 rose from 0.28–0.31 to 0.34–0.39 at z 0–0.06 m. This is the
  two-way turning written in the expectation. The two cancel.
- **The snapshot misled again:** +339 N at iteration 3000 against +5 N on the mean.

### Step 2C: the fences are done. What was run and what was not (2026-12-07)

| # | Candidate | Run | Result |
|---|---|---|---|
| 1 | Outwash fence, 34–48° (D-80) | fa_e01 | +22 N, not kept |
| 2 | Vortex fence, 12–20° (D-83) | fa_e02 | +5 N, not kept |
| 3 | Outer fence forward and taller | not run | It was to be combined with a kept fence 1 or 2; neither was kept. On its own it cannot reach the wake either: near the ground the §7.4/7.5 cut keeps it behind XF 650, and the wake is already full height across Y 0.40–0.75 m at x 0.45 m |
| 4 | Two or three fences feeding one vortex | not run | Conditional on 2 helping; it did not |

**The fences did not help**, so by the instruction ("If the fences help, try the floor edge
next") the floor-edge candidates 5, 6 and 8 are not run. Candidate 8, moving the mouth's outer
edge inboard and away from the tyre, is the one the measurements point to, because the dead air
enters through the outboard half of the mouth. It is listed for Vishnu's decision, not run. The
two items with Vishnu's go-ahead follow in the order written: the side-plate gap (9), then the
front wing (7).

### Step 2C, run fa_e00f: the floor alone, averaged (the baseline for the side-plate gap). Written before the run (2026-12-07)

- **What:** fa_d01's floor (`DONOR_T17`) alone, no wing and no tyre, with the averaged
  instrument (`--avg 1000`). No change to the floor.
- **What we expect:**
  - the averaged underside is within 30 N of fa_d01's 2187 N;
  - the floor's force is steady, as in fa_d01 (scatter 0.01 N), so its SD is under 5 N and the
    SE under 2 N.
- Not a keep decision; it is the reference for fa_g01f.

### Step 2C result: run fa_e00f, the floor alone, averaged. **As expected** (measured, 2026-12-07)

| Quantity | fa_d01 (snapshot instrument) | fa_e00f (averaged) | Expected |
|---|---|---|---|
| Floor underside downforce | 2187 N | **2187.2 N** | within 30 N of 2187 N |
| Floor total downforce | 1976 N | 1975.8 N | – |
| Floor drag | 355 N | 355.1 N | – |
| SD over the last 1000 iterations / SE of the mean | 0.01 N / – | 0.016 N / 0.008 N | SD < 5 N, SE < 2 N |
| Underside by x: 0.37–1.0 / 1.0–1.5 / 1.5–2.0 / 2.0–2.5 / 2.5–3.15 / 3.15–4.05 m | – | −117 / 123 / 414 / 436 / 853 / 477 N | – |

- Mesh 1,689,095 cells. Meshing took 3.4 min and the solve 93.7 min. The solve was slowed for a
  few minutes near its end while I sampled revision C's arms (revision D, below).
- The floor alone is steady, so for fa_g01f the noise threshold is the 100 N floor of the keep
  rule.

### Step 2C, run fa_g01f: the side-plate gap, floor alone (D-82). Written before the run (2026-12-07)

- **The change from fa_e00f:** the side plate's lower edge raised from Z=0 to Z=20 mm from XF
  3150 to the exit, outboard of the tunnel wall. Design, legality and expectation as written in
  "Go-ahead on the two held items" above. In short: diffuser bins (x 3.15–4.05 m) between −150 and
  +150 N, low confidence; the bins ahead of x 3.15 m change by under 50 N.
- **Keep rule:** the step 2C rule, against fa_e00f. If kept, the gap is next run with the wing and
  tyre, against fa_e00, under the same rule.

### Step 2C, fa_g01f result: the side-plate gap is dropped (measured, 2026-12-07)

| Quantity (floor alone, mean of the last 1000 iterations) | fa_e00f (reference) | fa_g01f (gap) | Change |
|---|---|---|---|
| Floor underside downforce | 2187.2 N | 2028.3 N | **−158.8 N** |
| Floor total downforce | 1975.8 N | 1813.4 N | **−162.4 N** |
| Drag | 355.1 N | 334.0 N | −21.1 N |
| SE of the mean (4 batches of 250) | 0.008 N | 0.006 N | – |
| Lowest Cp on the underside (F3), and where | −1.55 at x 3.17 m | −1.25 at x 3.14 m | weaker |
| Diffuser reversed area (F4) | 0.0 % | 3.9 % | – |
| F1 to F5 | all pass | all pass | – |
| Cells / mesh / solve | 1,689,095 / 3.4 / 93.7 min | 1,681,411 / 3.6 / 90.7 min | – |

- **Keep rule:** gain must exceed max(100 N, 2√(0.008² + 0.006²)) = 100 N, and the floor total must
  not fall. The underside fell by 159 N and the floor total by 162 N. **Not kept.** The expectation
  (−150 to +150 N in the diffuser bins) held at its lower end.
- **Reading (inference):** the gap lets air in under the plate where the diffuser is lowest in
  pressure, so the suction peak at the diffuser inlet weakens (−1.55 → −1.25) and a little
  reversed flow appears. The floor's sides do matter, but as a seal: opening them costs force.
- **What follows:** fa_g01 (the gap with the wing and tyre) is not run. Candidate 6 was to be
  written up only if the gap was kept; it is not. The plate stays closed to the ground.

### Step 2C finding: the wing's inwash carries the tyre's wake inboard (measured, 2026-12-07)

- **Wing only (fa_d01_wing, snapshot):** at x = 0.45 m, just behind where the tyre would be, the
  air near the ground flows inboard. Uy/U∞ is −0.20 to −0.31 at Y 0.60–0.80 m, z 0–0.12 m, and
  weaker further up and further in. This is the flow under the wing's tip vortex (endplate at
  Y 0.90 m).
- **Tyre only (fa_d01_tyre, snapshot):** at x = 0.45 m the wake's inner edge (Cp0 falling through
  0.5) is at Y 0.45–0.50 m, and its core is deep (Cp0 down to −0.68).
- **Wing and tyre (fa_e00, mean):** the inner edge is at Y 0.38–0.40 m at every height. The core
  is shallower (Cp0 ≈ −0.3) but wider.
- **Reading (inference):** the wing's inwash spreads the tyre's wake 5–10 cm further inboard,
  across the outboard half of the tunnel mouth. This links the two routes found in step 2 item 3:
  part of the "wing route" is the wing moving the tyre's wake. The interaction (−728 N) is
  consistent with this. Any wing change that cuts the inwash at the ground ahead of the tyre is
  the direct remedy. A floor change can only seal against it.

### Step 2C, run fa_w01: front wing, outboard flap flatter (D-84). Written before the run (2026-12-07)

- **Runs after** the side-plate gap pair (fa_e00f, fa_g01f, and fa_g01 with the front end if
  fa_g01f keeps).
- **The change from fa_e00:** the flap outboard of Y = ±400 mm runs 16° flatter than
  `fw_flap_angle` instead of 8° (D-65). That is 6° to the ground instead of 14°. Nothing else
  changes: the main plane, the endplate and the floor are the same.
- **Legality (checked):** the main plane and flap stay inside RV-FW-PROFILES as far as the text
  defines it (preflight R2: 0 vertices outside). `fw_flap_angle` is unchanged at 22°.
- **Why (claimed by L-07):** more flap incidence moved the wheel's wake inboard and lowered its
  energy at the underbody intake, so less incidence near the wheel should do the opposite. Our
  flap ends at Y 650. Ahead of the tyre (Y 640–1000) there is only the main plane, so this change
  reaches the tyre only through the wing's spanwise loading.
- **What we expect (inference, low confidence):**
  - the wing loses 40–120 N, because the outboard flap carries less;
  - the inwash at x = 0.45 m, Y 0.65–0.75 m near the ground falls by 0.02–0.08 U∞, since less
    loading near the tip means a weaker tip vortex;
  - there is a risk in the opposite direction: the loading step at the flap split (Y 400) grows.
    The vortex shed there turns ground air inboard below it, at Y ≈ 0.3–0.4 m, which could pull
    the wake's inner edge further in;
  - the floor underside changes by 0 to +200 N, and the sum by −120 to +150 N. A pass is
    possible but less likely than not.
- **Keep rule (the wing rule):** the sum, floor underside plus front-wing downforce, rises by more
  than max(100 N, 2√(se_b² + se_r²)); the floor total does not fall; the wing stays legal.
  Reported: floor underside, floor total, wing, sum, and front share = wing ÷ (wing + floor
  total), which is 53 % on fa_e00.

### Step 2C result: run fa_w01, outboard flap 16° flatter (D-84). **Not kept: the sum falls 12 N** (measured, 2026-12-07)

| Quantity (mean of the last 1000 of 3000 iterations) | fa_e00 baseline | fa_w01 | Change | Expected |
|---|---|---|---|---|
| Floor underside downforce | 1335 N | 1375 N | **+40 N** | 0 to +200 N |
| Front-wing downforce | 1170 N | 1119 N | **−51 N** | −40 to −120 N |
| **Sum, underside + wing** | **2505 N** | **2494 N** | **−12 N** | −120 to +150 N |
| Floor total (force record) / SE of mean | 1020 / 6.7 N | 1083 / 4.0 N | +63 N | must not fall: holds |
| Keep threshold, max(100, 2√(6.7² + 4.0²)) | | | 100 N | |
| Front share, wing ÷ (wing + floor total) | 53 % | 51 % | −2 points | |
| Front tyre downforce / drag | −322 / – N | −325 / 354 N | −3 N | |
| Wing drag | – | 118 N | | |
| Cells / mesh / solve | 2.02 M | 1.96 M / 4.3 / 125.6 min | | |

Sideways flow behind the tyre (mean fields, `sideways.py`):

| Plane | Edge, z 0–4 / 4–8 / 8–12 cm (m) | Inwash Y 0.60–0.80 | Inwash Y 0.40–0.60 |
|---|---|---|---|
| fa_e00, x = 0.45 | 0.395 / 0.395 / 0.405 | −0.106 | −0.075 |
| **fa_w01, x = 0.45** | **0.405 / 0.405 / 0.405** | −0.114 | −0.061 |
| fa_e00, x = 0.60 | 0.385 / 0.385 / 0.385 | −0.135 | −0.057 |
| **fa_w01, x = 0.60** | **0.395 / 0.395 / 0.395** | −0.122 | −0.034 |

- **Keep rule:** (1) fails, since the sum fell by 12 N against a threshold of +100 N; (2) holds;
  (3) holds. **D-84 is dropped. fa_e00 stays the baseline.**
- **What the change did:** it moved the wake's inner edge 1 cm outboard at both planes and in
  every height band (the measure's bin width, so it is marginal). It also weakened the inwash
  inboard (Y 0.40–0.60) by a fifth to two fifths. The floor gained 40 N, less than the 51 N the
  wing lost.
- **Every expectation was met, and none of them was enough.** Taking load off the outer flap
  moves the wake the right way, but by about 1 cm for each 50 N of wing load. Closing the 6–8 cm
  gap to the tyre-alone edge this way would cost the wing more than the floor gains.
- **fa_w02 (D-87, the main plane outboard of the flap) is not run yet.** The wheel layer found
  that the tyre's own wake is likely wrong (wheel-layer.md, W1: jets too weak, wake too narrow at
  the ground). Wing runs graded on that tyre may not carry over. fa_w02 waits for the wheel's W2
  verdict, as the queue note below says.

### Vishnu's decisions after fa_e02 (2026-12-07), and the run order they give

1. **Candidate 8 runs** (the mouth's outer edge moved inboard, away from the tyre). The "only if
   the fences help" line no longer applies, so the other floor-edge ideas (5, 6) may run too if
   the measurements point to them.
2. **The wing keep rule is confirmed as written:** the sum of floor underside and wing must rise
   by more than the noise threshold, and the floor total must not fall.
3. **The hold on the whole car is lifted.** After the two runs already queued (fa_e00f, fa_g01f),
   whole-car revision D runs as a measurement. It contains the donor floor with the keel tail,
   neutral suspension arms and both floor legality fixes, and nothing else. It is averaged the
   same way and reported against the band with the force breakdown. It is not the final car.
   Wing and floor work continue after it.
4. **The goal of the wing work** is to stop the wing pulling the tyre's wake inboard. The
   sideways flow behind the tyre is reported for every wing run (defined below).

**Run order:** fa_e00f → fa_g01f → **h05d (revision D)** → fa_g01 (the gap with the wing and tyre,
only if fa_g01f keeps) → fa_w01 (wing) → further wing changes, one at a time. Candidate 8 turned out
not to be buildable (next section).

#### Sideways flow behind the tyre: the measure for every wing run (defined before any wing run)

The measure is taken on the planes at x = 0.45 m and 0.60 m (the front axle is at x = 0; the
tyre's rear face is at x ≈ 0.37 m). It uses mean fields, and the script is `sideways.py` in the
reviewer package.

- **Wake edge (the primary measure):** the smallest Y at which Cp0 falls below 0.5, in 1 cm
  bins, for three height bands: z 0–4, 4–8 and 8–12 cm. "Stop the wing pulling the wake inboard"
  means this edge moves **outboard**, toward where the tyre alone puts it.
- **Inwash (secondary):** the area-mean Uy/U∞ over Y 0.60–0.80 m and over Y 0.40–0.60 m, both
  at z < 0.12 m. Negative means toward the centreline.
  - With the tyre present, the Y 0.60–0.80 band lies mostly inside the wake, where the
    velocity is low. A smaller number there can therefore mean a slower wake, not less
    turning, so it is read only together with the edge.

Values already measured (fa_d01_* are end-of-run snapshots; fa_e* are mean fields):

| Run | Plane | Edge, z 0–4 / 4–8 / 8–12 cm (m) | Inwash Y 0.60–0.80 | Inwash Y 0.40–0.60 |
|---|---|---|---|---|
| fa_d01_tyre (tyre only, snapshot) | 0.45 | 0.455 / 0.465 / 0.485 | −0.40 | −0.18 |
| fa_d01_tyre | 0.60 | 0.455 / 0.455 / 0.475 | −0.45 | −0.32 |
| fa_d01_wing (wing only, snapshot) | 0.45 | no wake | −0.27 | −0.11 |
| fa_d01_front (both, snapshot) | 0.45 | 0.405 / 0.405 / 0.415 | −0.08 | −0.01 |
| **fa_e00 (both, mean; the reference)** | **0.45** | **0.395 / 0.395 / 0.405** | **−0.11** | **−0.08** |
| fa_e00 | 0.60 | 0.385 / 0.385 / 0.385 | −0.14 | −0.06 |

- With the wing in place, the wake's edge sits 6–8 cm further inboard than with the tyre alone.
  This is the gap the wing work tries to close.
- The tyre alone also turns air inboard behind itself, and more strongly (−0.40). The wing does
  not cause all of the inwash. What the wing does is move where the wake's edge ends up.

### Candidate 8 and the other floor-edge ideas: the rules leave no room (checked, 2026-12-07)

Candidate 8 was to move the mouth's outer edge inboard, away from the tyre. Before writing its
run, I checked where floor material may go. Everything below is measured on the scripted rule
volumes (`rv_floor.py`).

- **The floor's leading edge is the §5.2f boundary.** RS-FLOOR-PLAN's leading edge (§2.1g) and
  the §5.2 region's front boundary (§5.2f) are the same arc, R 2000 mm from (XF 650, Y 0) to
  (XF 960, Y 685). Ahead of and outboard of it there is no floor planform: the space where the
  wake enters (Y 0.40–0.69 m, x 0.8–0.96 m) lies ahead of the floor's leading edge. Inboard of
  it, inside the §5.2 region, the floor must stay above the §5.4 line, which is the donor roof's
  line less 3 mm.
- **The trial build confirms it.** I filled the floor outboard of Y 400 ahead of XF 960, down to
  the ground, and trimmed it to RV-FLOOR-BODY. Only 0.15 L survived, as slivers within 25 mm of
  the roof. The variant was removed and not run.
- **Behind XF 960 the plate is already on the line.** The side plate stands 1 mm outboard of the
  §5.2 boundary (D-75). Inboard of that boundary nothing may go below the §5.4 line, so the
  tunnel's outer wall cannot move inboard there either.
- **So the mouth's outer edge already sits on the most inboard line the rules allow.**
  Candidate 8 cannot be built as floor. The only floor parts allowed in that space are fences
  (RV-FLOOR-FENCE), which were candidates 1 and 2 and did not help.
- **Candidate 5 (lowered outer leading edge) is also at its limit.** Outboard of the plate, from
  XF 1050 to 1250, the donor floor's underside already sits on the §5.8 plane (Z 25–31 mm,
  measured on the built floor), the lowest the volume allows. It cannot go lower.
- **Candidate 6 (edge vortices along the plate, by a curl or an edge wing under Art. 3.5.3)** is
  a sealing device, like the side-plate gap. The measurements so far point to the mouth, not
  the sides. It is written up only if fa_g01f shows that the sides matter, which means the gap
  is kept.

**What this leaves:** the wake has to be kept out before it reaches the mouth. That means the
front wing (Vishnu's point 4), or parts outside the floor's rules, which are not in scope. The
wing runs are now the main line of work.

### Whole-car revision D: what it is, and the check before it runs (2026-12-07). Written before the run

**What changes from revision C (three items, nothing else):**

| Item | Revision C | Revision D | Source |
|---|---|---|---|
| Floor | revision C floor with skirt, floor-edge wing and fences (D-08..D-66) | the donor floor with its keel tail (`DONOR_T17`, D-70..D-79), exactly as in the floor-alone runs; no floor-edge wing, no fences (the donor floor has none) | Vishnu, 2026-12-07 |
| Floor legality | planform up to 31 mm outside §2.1e, keel 0.044 m² per side off Z=0 | the donor floor uses RS-FLOOR-PLAN and RS-FLOOR-MID themselves (D-77, D-78); Art. 3.5.1 (a)–(d) checked (a 0, b 0, c 0, d 6 mm², as in every donor run) | D-77, D-78 |
| Suspension fairings | chord along X, projected normal to the load line (D-60) | each fairing turned about its load line to the measured flow angle, held inside Art. 3.14.1 h | D-81 |

- **The rest of the body is cut by the donor floor's own tunnel air**, as revision C's body was cut
  by its tunnels. This affects the chassis and sidepod bottoms, which reach below the donor roof.
  `diffuser_exit_height` has no effect in revision D, because the donor floor's exit is fixed by
  §5.12.
- **One script change with no change to the solid:** the donor floor's old keel-tail cavity piece
  (D-76's history) is left out for the whole car. The centre cavity already holds that air (the
  volume differs by 0.9 mm³). Its roof faces coincided with the main roof's and left pinched
  vertices, which the whole car's STL check rejects (`tail_cut=False`). The floor-alone runs keep
  it, so their geometry is unchanged.
- **Revision C is unchanged by the script edits:** with the revision set to C, the car rebuilds to
  the same volume and area (1.065103551 m³, 18.1988753 m²).

**The arms (D-81), measured in revision C's solution (h05c):** the flow angle is the mean of two
lines parallel to each load line, 30 mm ahead of the leading edge and 30 mm behind the trailing
edge, over the exposed span. Taking the mean cancels most of the member's own up- and downwash.
Incidence is the angle between the chord and the car's Z=0 plane, positive nose down.

| Member | Flow angle → needed incidence | Revision C incidence | Revision D incidence | Limit hit? |
|---|---|---|---|---|
| Front upper, front leg | 13.8° | −1.8° | 9.9° | yes (0 to 10° nose down) |
| Front upper, rear leg | 11.7° | −0.8° | 9.9° | yes |
| Front lower, front leg | 10.5° | −0.6° | 9.9° | yes |
| Front lower, rear leg | 9.3° | −1.1° | 9.3° | no |
| Front track rod | 9.0° | −0.9° | 9.0° | no |
| Front push rod | 7.7° | −3.1° | 7.7° | no |
| Rear upper, front leg | 3.6° | −0.9° | 3.6° | no |
| Rear upper, rear leg | −3.2° | −0.6° | −3.2° | no |
| Rear lower, front leg | 13.2° | −3.7° | 9.9° | yes (±10°) |
| Rear lower rear leg + driveshaft | 14.2° | −0.9° | 9.9° | yes |
| Rear toe link | −2.0° | −0.8° | −2.0° | no |
| Rear pull rod | 18.5° | −4.3° | 9.9° | yes |

- **Finding (measured): revision C's front fairings broke Art. 3.14.1 h.** All six sat 0.6–3.1°
  nose up, against a front range of 0–10° nose down. The cause: the chord was set along X in the
  ground frame, so the car's rake (0.87°) and each member's slope tipped the nose up. This is a
  third compliance error in revision C, after the planform (D-77) and the keel (D-78).
  Measured at the nominal ride heights (40 mm front, 95 mm rear). The legality ride height of
  Art. 10.1.4 is not modelled.
- **The air at the front arms rises at 8–14°.** It is climbing over the front tyre. Three
  front members need more nose-down than the rule allows and stop at 9.9°, so some of their lift
  remains. Three rear members also stop at 9.9°.
- Every member keeps its section, chord, thickness and the centroid on its load line (Art.
  3.14.1 c, e, g). The turn is about the load line, so the surface's normals stay normal to the
  load line (Art. 3.14.3). Checked in tests at nine ride-height corners. All twelve stay inside
  their drum at the cut.
- 0.1° of margin is kept inside each limit.

**What we expect (inference):**

| Quantity | Revision C (measured, h05c) | Revision D expectation | Why |
|---|---|---|---|
| Underfloor downforce (floor part, net) | +344 N | +700 to +1500 N | the donor floor gave 1335 N underside behind the wing and tyre alone (fa_e00), 1020 N net; in the car the sidepods, the rear tyre and the rear wing's upwash all act on it, in both directions |
| Front suspension (6 members) | −191 N | −60 to +10 N | three members stop at the limit |
| Rear suspension (6 members) | −94 N | −40 to +20 N | three members stop at the limit; the floor also moves the rear flow |
| Front wing / rear wing | +960 / +709 N | within ±150 N of these | unchanged parts |
| Total downforce | −21 to −60 N | **+600 to +1500 N** | the sum of the above, with the top of the body still at about −1100 N |
| CLA (band 1.0–6.0 m²) | −0.04 m² | **0.4–1.0 m²: most likely a fail** | q = 1500 Pa (as the run scripts use it) |
| CDA (band 0.5–2.0 m²) | 1.19 m² | 1.1–1.3 m²: pass | |
| CLA/CDA (band 1–5) | −0.03 | 0.3–0.9: **most likely a fail** | |

- **Neutral arms** (D-81) means each axle's six members are within ±25 N of zero. I expect the
  front axle to miss that, because three of its members are held at the limit.
- **Averaging:** fields averaged over the last 1000 of 3000 iterations (`--avg 1000`). Forces are
  the mean over the same 1000 iterations, and the SE comes from 4 batch means of 250. Part
  forces come from the averaged surface fields (`cfd/parts_breakdown.py`, the revision D parts).
- **Band:** unchanged (D-30). This is a measurement, not a gate, and there is no keep rule. The
  wing and floor work continue after it, whatever the result.

### Whole-car revision D result: run h05d. **Fails the band: CLA 0.63 m², as expected** (measured, 2026-12-07)

| Check | Band | Revision C (h05c) | Revision D (h05d) | Expected | Result |
|---|---|---|---|---|---|
| Total downforce | | −21 to −60 N | **+943 N** (SE 16 N; batch means 911–984) | +600 to +1500 N | as expected |
| CLA | 1.0–6.0 m² | −0.04 m² | **0.63 m²** | 0.4–1.0 m² (most likely a fail) | **fails** |
| CDA | 0.5–2.0 m² | 1.19 m² | **1.15 m²** (1725 N) | 1.1–1.3 m² | passes |
| CLA/CDA | 1–5 | −0.03 | **0.55** | 0.3–0.9 (most likely a fail) | **fails** |
| Front share of downforce | | | 51 % (492 N front, 464 N rear) | not predicted | reported |

Forces: the mean over the last 1000 of 2500 iterations, SE from 4 batch means of 250. Fields are
averaged over the same 1000 iterations. (Corrected the same evening: the pre-run note says 3000,
but `--avg 1000` without `--iters` keeps the whole-car default of 2500 (D-45); the run did 2500.) 2,172,244 cells; mesh 5.2 min, solve 120.5 min (2.89 s per
iteration on 6 processes); peak memory 3.5 GB. The downforce still moves 18 % (one standard
deviation) from one iteration to the next, so the solver's own "converged" checks fail; the
four batch means agree to within ±4 %. It is a measurement, not a gate, and it is not the final car.

**Force breakdown by part** (averaged fields, `cfd/parts_breakdown.py`; full car, newtons,
downforce positive; the parts sum to the solver's total, 943 N and 1725 N):

| Part | Revision C net | Revision D net | Up-facing | Down-facing | Side | Drag | Expected (D) |
|---|---|---|---|---|---|---|---|
| Floor (donor floor) | | **+1047** | +402 | +646 | −1 | 80 | |
| Tunnel walls and roof (cut) | | +179 | 0 | +179 | 0 | 39 | |
| Front wing | +960 | +880 | +239 | +643 | −1 | 84 | 810–1110: as expected |
| Rear wing, endplates, pylon | +709 | +689 | +166 | +523 | 0 | 166 | 559–859: as expected |
| Beam wing | | +60 | −53 | +113 | 0 | 18 | |
| Front suspension (6 members) | −191 | **−9** | −355 | +347 | −1 | 43 | −60 to +10: as expected |
| Rear suspension (6 members) | −94 | **−115** | −366 | +253 | −1 | 14 | −40 to +20: **not as expected** |
| Sidepods | −611 | −623 | −455 | −98 | −70 | 97 | |
| Nose and survival cell | −391 | −382 | −138 | −181 | −62 | 34 | |
| Airbox and engine cover | −114 | −113 | −104 | 0 | −9 | −6 | |
| Mirrors, helmet, halo, drums, cockpit and airbox cuts | +18 | +33 | | | | 173 | |
| **Top of body, sum (as in step 3)** | **−1383** | **−1209** | | | | | about −1100 |
| Tyres | −685 | −705 | −903 | +207 | −9 | 984 | |
| **Total** | **−21** | **+943** | | | | **1725** | |

By the region boxes used for every whole-car run (`cfd/breakdown.py`, here on the averaged fields):
front wing +986 N, rear wing +678 N, underfloor +1283 N, upper body −1299 N, wheels −704 N.

What it shows (measured unless marked):

- **The donor floor works in the car.** The underfloor gives +1283 N, against +344 N in
  revision C: the floor and its tunnels give +1226 N. That is close to the floor's own 1020 N net
  behind the wing and tyre alone (fa_e00), so the sidepods, the rear tyre and the rear wing
  together add about +200 N to it (inference: from the difference of two runs with different
  surroundings).
- **The front arms are neutral; the rear arms are not.** The front six sum to −9 N, inside the
  ±25 N of D-81, although three of them are held at the 10° limit. I expected the front to miss
  and the rear to pass; the reverse happened. The rear six sum to −115 N, 21 N worse than in
  revision C, outside both my expectation and ±25 N. Inference, not checked: the donor floor's
  diffuser draws the air under the rear arms upward more steeply than the h05c angles that D-81
  was set from, so the arms now sit at the wrong angle again. Measuring the angle in h05d and
  repeating D-81 once would show it.
- **The top of the body still lifts by 1.2 kN.** The sidepods (−623 N) and the survival cell
  (−382 N) are unchanged from revision C to within 12 N. The top-of-body sum gains 174 N; the
  front arms alone gain 182 N, and the rear arms lose 21 N.
- **The tyres lift by 705 N and make 984 N of the 1725 N drag (57 %).** That is the tyre model
  that the wheel layer (wheel-layer.md) is testing now. Whether the real figure is like this is
  **not assessed**.
- **The gap to the band's lower edge is about 560 N** (CLA 1.0 m² = 1500 N). The top-of-body lift
  (−1209 N) and the tyre lift (−705 N) are each larger than the gap.
- **Not done:** no change to revision D. The rear-arm angle, the top of the body and the tyre wait
  for Vishnu's decision; the wheel layer and the wing runs go on in the order below.


**Next whole-car runs (2026-12-07, on Vishnu's instruction "one change per run still holds"):**
h05e is revision E, the rear arms re-aligned (D-92) and nothing else. Its expectation and keep
rule are in body-layer.md §6, written before the run. B1 follows as revision F, its own run.
Both ran on 2026-12-08 and neither was kept (E: +24 N on the rear arms, the rule needed 40 N;
F: +52 N on the whole car, the rule needs 100 N). Revision D stays the base.

### The wheel layer (Vishnu, 2026-12-07): queue order

Vishnu's new task: a known-answer isolated wheel (Fackrell and Harvey's A2), steps W0 to W3,
written up in `wheel-layer.md`. It goes after revision D; no running solve is interrupted.

**Order chosen:** h05d (running) → fa_w01 (wing, already written and built) → the wheel runs as
soon as W0's pass band is committed → fa_w02 and later wing runs.

**Changed the same afternoon:** the band was committed (92e207e) while h05d was still solving,
so the order is now h05d → wh_w1 (wheel W1) → fa_w01 → further wheel and wing runs. The reason
for running the wheel before more wing runs (below) now applies to fa_w01 too.
- **Why fa_w01 first:** W0 cannot be finished yet. The measured values the pass band needs are
  in sources that refuse automated readers or are over the reader's size limit (wheel-layer.md).
  A wheel run before the band is committed is not allowed, so without fa_w01 the machine would
  sit idle after h05d.
- **Why the wheel before fa_w02:** if W3 changes the tyre's wake, wing results graded against
  today's tyre may not carry over. Every wing run after fa_w01 waits for the wheel's verdict,
  unless the wheel is still waiting on sources when fa_w01 finishes.

### Step 4: reviewer package (assembled; not sent)

`/Users/vishnu/racecar/runs/reviewer-package/` (85 MB, outside the repository). It holds:
- the revision C case files (without the mesh);
- the force histories for revisions A, B and C, and every case's summary;
- all pictures and cross-sections, with their data;
- surface fields for B and C;
- the breakdowns by region and by part;
- the table of all runs;
- the setup choices and simplifications;
- the post-processing scripts and the car script at the committed version.

The known-answer result is not in it yet; that folder holds a status note. Nothing has been
sent. Vishnu publishes the job post and invites the reviewer.

## Step 2C resumed: the front end (Vishnu, 2026-12-08)

Vishnu's instruction (2026-12-08): "go back to the front end. The floor makes 2187 N alone and
1226 N in the car, so about 960 N is lost to the wing and tyre ahead of it. That is the largest
lever. Run fa_w02 and fa_g01f, each with its pre-run. Then propose new legal candidates for
steering the tyre wake away from the tunnel mouths, ranked by expected gain, with the regulation
article for each. Hold B3 until then."

- **The wheel layer's verdict, for the wing runs:** the steady tyre makes a weak contact peak and
  a wake too narrow at the ground (wheel-layer.md, W3). No treatment we tried fixes that, so the
  car keeps its tyre treatment. Wing runs are graded on that tyre, and that is a stated limit:
  a wing change that moves the modelled wake may move the real wake by a different amount.
- **The sideways measure's script** is now in the repository (`cfd/sideways.py`). It reproduces
  fa_e00's and fa_w01's published values exactly. Before this, it lived only in a working
  folder, although the gate report said it was in the reviewer package. It is there now too.

### Step 2C, run fa_w02: front wing, main plane flatter outboard of the flap (D-87). Written before the run (2026-12-08)

- **The change from fa_e00 (one):** the main plane outboard of Y = ±650 mm, ahead of the tyre
  and outboard of the flap's end, runs at 0° instead of 4° (D-13), turned about the same leading
  edge. There is a 10 mm overlap at the split. Nothing else changes. Same floor (`donor_t17`),
  same tyre, the wing on its own patch, revision C dimensions, 3,000 iterations with the last
  1,000 averaged. The case files were written and compared with fa_e00's. The floor, tyre and
  refinement surfaces and every dictionary are byte-identical; only `front_wing.stl` differs.
- **Legality:** inside RV-FW-PROFILES (preflight R2 and the test written with D-87).
- **Why:** fa_w01 showed that taking load off the wing near the tyre moves the wake's inner edge
  outboard, by about 1 cm for each 50 N of wing load (flap, Y 400–650). The main plane's tip
  (Y 650–900) sits directly ahead of the tyre and feeds the tip vortex whose downwash turns
  ground air inboard (finding of 2026-12-07). Unloading it should weaken that vortex, with less
  wing load lost than the flap change cost, because only 250 mm of span changes.
- **What I expect (inference, low confidence):**

| Quantity | fa_e00 | Expect fa_w02 |
|---|---|---|
| Front-wing downforce | 1170 N | −20 to −80 N |
| Floor underside | 1335 N | 0 to +120 N |
| Sum, underside + wing | 2505 N | −60 to +100 N; a pass (over +100 N) unlikely |
| Wake's inner edge at x = 0.45 / 0.60 m (z 0–4 cm) | 0.395 / 0.385 m | 0 to +3 cm |
| Inwash Y 0.60–0.80, x = 0.45 | −0.106 | weaker by 0.00–0.04 |

- **Keep rule (the wing rule, confirmed by Vishnu):** the sum, floor underside plus front-wing
  downforce, rises by more than max(100 N, 2√(se_b² + se_r²)); the floor total does not fall;
  the wing stays legal. Reported as for fa_w01: floor underside, floor total, wing, sum, front
  share, tyre, and the sideways measure.
- **Cost and memory:** about 1.96 M cells (fa_w01: 1.96 M, 4.3 min mesh, 125.6 min solve), so
  about 2.2 h. Memory 3.0–3.6 GB (the car's 2.16 M cells peak at 3.6 GB); it fits on the mini.
  $0.

### Step 2C result: run fa_w02, main plane 0° outboard of Y ±650 (D-87). **Not a valid test: the run changed two things, because the built front wing is not the designed wing** (measured, 2026-12-08)

| Quantity (mean of the last 1000 of 3000 iterations) | fa_e00 baseline | fa_w02 | Change | Expected |
|---|---|---|---|---|
| Floor underside downforce | 1335 N | 1322 N | **−13 N** | 0 to +120 N |
| Front-wing downforce | 1170 N | 1490 N | **+320 N** | −20 to −80 N |
| **Sum, underside + wing** | **2505 N** | **2811 N** | **+306 N** | −60 to +100 N |
| Floor total (force record) / SE of mean | 1020 / 6.7 N | 967 / 5.3 N | **−54 N** | must not fall: **fails** |
| Keep threshold, max(100, 2√(6.7² + 5.3²)) | | | 100 N | |
| Front share, wing ÷ (wing + floor total) | 53 % | 61 % | +8 points | |
| Front tyre downforce / drag | −322 / 355 N | −296 / 369 N | +26 / +14 N | |
| Wing drag | 129 N | 147 N | +18 N | |
| Cells / mesh / solve | 1.96 M / 4.1 / – min | 1.96 M / 4.2 / 128.8 min | | |

Sideways flow behind the tyre (mean fields, `sideways.py`):

| Plane | Edge, z 0–4 / 4–8 / 8–12 cm (m) | Inwash Y 0.60–0.80 | Inwash Y 0.40–0.60 |
|---|---|---|---|
| fa_e00, x = 0.45 | 0.395 / 0.395 / 0.405 | −0.106 | −0.075 |
| **fa_w02, x = 0.45** | **0.365 / 0.355 / 0.365** | −0.075 | −0.068 |
| fa_e00, x = 0.60 | 0.385 / 0.385 / 0.385 | −0.135 | −0.057 |
| **fa_w02, x = 0.60** | **0.355 / 0.345 / 0.345** | −0.144 | −0.104 |

Wing downforce by span strip (pressure on the mean surface; it sums to the force record):

| Y (m) | 0–0.20 | 0.20–0.40 | 0.40–0.55 | 0.55–0.65 | 0.65–0.75 | 0.75–0.85 | 0.85–0.90 |
|---|---|---|---|---|---|---|---|
| fa_e00 | 342 | 314 | 207 | 125 | 85 | 70 | 27 |
| fa_w02 | 435 | 411 | 276 | 157 | 101 | 78 | 29 |

- **Every expectation missed, in the wrong direction.** The wing gained load everywhere, most of
  it inboard of the change (Y 0–0.55: +259 N), where nothing was meant to change. That is what
  led to the finding below.
- **The finding: the front wing's sweep is not built (measured).** `geometry.front_wing` sweeps
  the wing by moving each vertex aft by 0.385·|Y| (`fw_sweep`, A1-21.10). An extruded element
  has vertices only at its ends, so a piece that spans the centreline gets its two ends moved
  the same distance and stays straight. On the wing every run so far has used (fa_e00, every
  fa_* run, and the car itself through `build_car`), the mesh has vertices only at
  |Y| = 395, 405, 650, 900 and 912 mm. Measured on sections of the built solid at flap 22°:

| Y (mm) | Designed main-plane LE (XF) | Built main plane (XF) | Built flap (XF) | fa_w02 main plane (XF) |
|---|---|---|---|---|
| 0 | −1340 | −994 to −665 | −874 to −685 | −1092 to −759 |
| 200 | −1263 | −994 to −665 | −874 to −685 | −1092 to −759 |
| 500 | −1148 | −994 to −665 | −833 to −639 | −1092 to −759 |
| 640 | −1094 | −994 to −665 | −780 to −586 | −1092 to −759 |
| 800 | −1032 | −994 to −665 | – | −1032 to −702 |
| 890 | −998 | −994 to −665 | – | −998 to −668 |

  - The built main plane is straight, at the position the design gives only at its tip. At the
    centreline it sits 346 mm aft of the design. Inboard of Y 395 the flap is straight too. The
    flap overlaps the main plane by about 190 mm of chord, 10 mm above it, instead of sitting
    behind it in a 15 mm slot.
  - fa_w02 split the main plane at Y 650. That put vertices at 645/655, so the inboard piece
    moved 98 mm forward (towards the design) and the tip piece was swept as designed. So fa_w02
    changed the inboard main plane's position as well as the tip's angle. Its result does not
    measure D-87. The +320 N comes mostly from the inboard main plane uncovering the flap.
  - **The built wing is not legal.** Preflight R2 tests vertices only, and the built wing has none
    between |Y| 0 and 395. Points sampled densely on the surface (about 38,000 per wing): about
    1,000 lie outside RV-FW-PROFILES at flap 12°, 22° and 32°, all at |Y| < 195 mm. There the
    trailing edge (XF −665) is behind A1-21.10's plan line (XF −800 at Y 0). fa_w02's wing has
    754 points outside, at |Y| < 160 mm.
  - **The fix (not applied yet):** build the wing unswept, cut it at Y = 0, and shear each half
    (x + 0.385·Y on the right, x − 0.385·Y on the left). A shear maps flat faces to flat faces,
    so the result is exact, with no refinement needed. Sections of the fixed solid match the
    designed leading edge at every station above (−1340, −1263, −1148, −1094, −1032, −998). The
    flap lies behind the main plane with the designed 15 mm overlap. The dense check finds 0
    points outside at flap 12° and 22°. At flap 32° (the top of the training range, D-22) 965
    points lie outside, at |Y| < 195 mm. There the flap's trailing edge crosses XF −800, so
    the top of the flap range would be illegal with the fixed wing.
- **What still holds from fa_w02 (measured on this wing, not a test of D-87):** more wing load
  ahead of the tyre moved the wake's inner edge inboard by 3–4 cm at both planes. It also made
  the inwash inboard of the tyre (Y 0.40–0.60, x = 0.60) almost twice as strong. The floor
  total lost 54 N even though the wing gained 320 N. That agrees with fa_w01 in sign: wing
  load near the tyre moves the edge inboard. Here it was about 1 cm per 90 N, against about
  1 cm per 50 N in fa_w01.
- **Keep rule, as written:** (1) holds (+306 N against 100 N); (2) fails (floor total −54 N);
  (3) fails (the wing is outside RV-FW-PROFILES, as fa_e00's is). **Not kept. fa_e00 stays the
  baseline for now, but its wing carries the same fault.** Every result built on this wing is
  affected: the fa_* wing runs, the in-car floor (1226 N), the whole-car runs and the
  reviewer package. Those runs measured the wing as built, not the wing in sources.md (D-13,
  A1-21.10). From now on this is a stated limit on every result that includes the front wing.

### Step 2C: candidates for steering the tyre wake away from the tunnel mouths, ranked (2026-12-08)

Ranked by expected change in the sum (floor underside + wing). Every estimate is an inference
with low confidence. They are calibrated on fa_w01 (edge +1 cm, floor underside +40 N) and
fa_e01/fa_e02 (fences +22 N and +5 N). **The ranking assumes the fixed (swept) wing.** On that
wing the main plane sits up to 346 mm further forward at the centre, so the wake and the
sideways measure must be measured again before any number below means anything.

| Rank | Candidate | Article / volume | Idea | Expected Δ sum | Expected edge move |
|---|---|---|---|---|---|
| 1 | Endplate toed out (trailing edge outboard), up to 10° to X | Art. 3.9.2, RV-FW-EP (the surface may lie up to 10° to the X axis) | turns the air along its inner face outboard ahead of the tyre, without unloading the wing | −30 to +80 N | +1 to +3 cm |
| 2 | Outwash vane(s) in the wing tip | Art. 3.9.3, RV-FW-TIP (outboard of Y 900, below Z ≈ 200; up to 4 sections in planes through [Y, Z] = [900, 170]) | a vortex of the opposite sense to the main plane's tip vortex, low down, to cancel the inwash at Y 0.6–0.8 | −40 to +80 N | +1 to +4 cm |
| 3 | Main plane unloaded outboard of Y 650 (D-87 again, on the fixed wing) | Art. 3.9.1, RV-FW-PROFILES | less tip load, a weaker tip vortex | −80 to +60 N | +1 to +3 cm |
| 4 | Diveplane on the endplate | Art. 3.9.4, RV-FW-DP (XF −960 to −475, Y 900–1000, Z 200–350) | a vortex above the tyre's shoulder | −30 to +50 N | 0 to +2 cm |
| 5 | Floor fences, steeper | Art. 3.5.2 (≤ 50° to X; ≤ 40° for the fence over RS-FLOOR-FENCE) | turn the wake at the mouth | 0 to +40 N (measured +22, +5) | 0 to +1 cm |
| 6 | Floor edge wing, changed | Art. 3.5.3, RV-FLOOR-EDGE | too far aft to act at the mouth | 0 to +30 N | ~0 |
| 7 | Suspension fairings turned | Art. 3.14.1 h | already aligned with the flow (D-81) | 0 to +20 N | ~0 |
| – | Front brake-drum deflector, ±6° | Art. 3.13.5 | **not buildable:** it is defined by the FIA's RS-FWH-DEFL CAD, which the cleanroom rule excludes (D-59) | – | – |
| last | Side-plate gap with wing and tyre (fa_g01) | – | last resort, as Vishnu set | (fa_g01f: −159 N) | – |

- **Top candidate: the endplate toed out (Art. 3.9.2).** It acts where fa_w01 and fa_w02 show
  the trouble starts, ahead of and inboard of the tyre, and it does not take load off the wing,
  which is the trade that failed in fa_w01. It is one dimension (the toe angle), so the run
  changes one thing.
- **It is not run yet.** Run on the current wing, any wing change also moves the
  unswept pieces. fa_w02 showed this: a split anywhere in the main plane moves the inboard
  piece. The result would not be a one-change run, and it would be graded on an illegal
  wing. The order I propose: (a) fix the sweep, with a dense-surface test on R2; (b) re-run the
  baseline with the fixed wing (fa_e00s, about 2.2 h, its own pre-run); (c) the top candidate
  against fa_e00s. Steps (a) and (b) change the baseline that every wing and car result so far
  stands on, so they wait for Vishnu.

### Vishnu's decision (2026-12-08): "Fix and rebaseline"

- **Done (D-99):** `geometry.front_wing` now sweeps each half by an exact shear, and the
  dimension `fw_sweep_exact` (False) rebuilds the old wing for any earlier run. Preflight R2
  now tests points spread over every face (a 6 × 6 barycentric lattice per triangle) as well as
  the vertices. Two tests were added: the leading edge follows the A1-21.10 line at six span
  stations and the flap sits at the slot; R2 rejects the old wing and passes the fixed one.
  84 tests pass.
- **Found while doing it (measured), for B3 when it resumes:** on the fixed wing R2 passes up
  to a flap angle of **23.0°**. Above that, the flap's trailing edge crosses A1-21.10's plan
  line (XF −800 at Y 0). [Corrected 2026-12-08, D-102: the binding line is A1-21.1's Z 280 at
  the centreline, not the plan line, which keeps 40 mm to spare.] The nominal 22° passes with 1° of margin. The sampling plan's range
  for `fw_flap_angle` is 12–32° (D-22), so **126 of the 280 planned cases (86 train, 22
  test_in, 18 test_out) would now be rejected by R2.** The reserve list cannot replace that
  many. The flap range, or the wing's layout at the centre, needs a decision before B3. B3 is
  on hold, so nothing runs on it now.

### Step 2C, run fa_e00s: the baseline again, with the swept wing as designed (D-99). Written before the run (2026-12-08)

- **The change from fa_e00 (one):** the front wing is built as designed (D-13, A1-21.10, D-99):
  main-plane leading edge at XF −1340 on the centreline, −998 at the tip, flap behind it in the
  15 mm-overlap slot. Same floor (`donor_t17`), same tyre, the wing on its own patch, revision C
  dimensions, 3,000 iterations with the last 1,000 averaged. The case files were written and
  compared with fa_e00's: every dictionary and every other surface is byte-identical; only
  `front_wing.stl` differs (its bounds now start at x = −1.342 m, inside the fwing4 box, which
  starts at −1.5 m).
- **Legality:** R2 with the surface-point test passes at flap 22° (0 points outside).
- **This is not a candidate run, so there is no keep rule.** fa_e00's wing is outside
  RV-FW-PROFILES, so fa_e00s becomes the baseline if it passes the run's own checks: the mesh
  gate passes, all 3,000 iterations finish, and the floor total's SE of the mean stays under
  15 N. The difference from fa_e00 is reported as the size of the fault (measured).
- **What I expect (inference, low confidence).** fa_w02 moved only the inboard main plane
  98 mm forward and gained 320 N on the wing. Here the main plane moves up to 346 mm forward,
  the flap is fully uncovered, and more of the load sits inboard and ahead.

| Quantity | fa_e00 | Expect fa_e00s |
|---|---|---|
| Front-wing downforce | 1170 N | 1500–2100 N |
| Floor underside | 1335 N | 1200–1400 N |
| Floor total | 1020 N | 850–1050 N |
| Wake's inner edge, x = 0.45 / 0.60 m (z 0–4 cm) | 0.395 / 0.385 m | 0 to 5 cm further inboard |
| Wing drag | 129 N | 150–250 N |

- **What it changes afterwards:** every later wing candidate is measured against fa_e00s. The
  candidate ranking above is checked against fa_e00s's sideways measure before the top
  candidate's pre-run is written. The in-car floor figure (1226 N) and the whole-car runs still
  carry the old wing. They are not re-run here; that is a stated limit on them.
- **Cost and memory:** about 1.96 M cells (fa_e00: 1.96 M, 4.1 min mesh; fa_w02: 128.8 min
  solve), so about 2.2 h. Memory 3.0–3.6 GB; it fits on the mini. $0.

### fa_e00s stopped while meshing; the endplate is also outside its volume (measured, 2026-12-08)

- **Why it was stopped:** before the top candidate (the endplate) was designed, the endplate
  itself was checked against Art. 3.9.2 and App. 1 §21.13–21.15. The box every run so far has
  used (Y 900–912, XF −1000 to −520, Z 110–420) is not legal. About 20 % of points spread
  through its volume lie outside RV-FW-EP / RV-FW-TIP:
  - the forward top corner lies ahead of the §21.14 plane;
  - the inner 10 mm between Z 170 and 200 lies in the §21.15 trim;
  - the bottom lies below Z 100 and the §21.3 plane.

  Its top (Z 420) also leaves RS-FWEP-BODY (up to Z 470) visible from the side, against
  Art. 3.9.2 c.
  A baseline with an illegal endplate would confound the endplate candidate, which would then
  change both its legality and its toe. fa_e00s was stopped during meshing (about 5 min lost,
  nothing solved) so that the baseline carries both fixes.
- **The fix (D-100):** a plate at Y 910–922 (12 mm thick), XF −995 to −520, from Z 100 and the
  §21.3 plane up to Z 472. Above Z 200 its front is trimmed by the §21.14 plane, and below Z 200
  by the A1-21.10 plan line. A fill of the main plane's tip section joins the wing to the plate
  between Y 900 and 910, below Z 170, which is the part of RV-FW-TIP that §21.15 leaves. Above
  Z 170 the main plane's tip now ends 10 mm short of the plate (a small leak, stated). Preflight
  has a new check, R2b, which tests the same surface points against RV-FW-EP / RV-FW-TIP.
  Measured: 0 points outside, RS-FWEP-BODY fully covered from the side; the old box fails R2b
  (test added). The nominal car passes stage 1 with no reject and no warning. 85 tests pass.

### fa_e00s, revised pre-run: the baseline with the swept wing (D-99) and the legal endplate (D-100). Written before the run (2026-12-08)

- **The change from fa_e00:** the front wing as designed and legal, D-99 and D-100 together.
  This is two fault fixes in one baseline, so their effects cannot be separated. That is
  accepted because the old wing is illegal either way. The case files were written again and
  compared with fa_e00's: only `front_wing.stl` differs. Its bounds are x −1.342 to −0.522 m,
  y up to 0.922 m, z 0.125 to 0.504 m. The endplate's top (above 0.45 m) lies above the fwing4
  refinement box, as the old top (about 0.46 m) did; the boxes are unchanged.
- **Legality:** R2 0 points outside RV-FW-PROFILES; R2b 0 points outside RV-FW-EP / RV-FW-TIP.
- **Acceptance, no keep rule (unchanged):** the mesh gate passes, all 3,000 iterations
  finish, and the floor total's SE of the mean stays under 15 N.
- **What I expect (inference, low confidence):** as in the first version above (wing
  1500–2100 N, floor underside 1200–1400 N, floor total 850–1050 N, wake edge 0 to 5 cm further
  inboard, wing drag 150–250 N). The endplate moves 10 mm outboard and grows 52 mm taller,
  which should add a little: wing +0 to +60 N, edge 0 to +1 cm.
- **Cost and memory:** unchanged, about 2.2 h and 3.0–3.6 GB. $0.

### fa_e00s result: the baseline with the wing as designed (D-99 + D-100) (measured, 2026-12-08)

| Quantity | fa_e00 (old wing) | fa_e00s | Change | Expected | In band |
|---|---|---|---|---|---|
| Front wing downforce (N) | 1169.5 | 2071.5 | +902.0 | 1500–2100 | yes (top) |
| Front wing drag (N) | 129.4 | 193.7 | +64.3 | 150–250 | yes |
| Floor underside (N) | 1334.6 | 1306.5 | −28.1 | 1200–1400 | yes |
| Floor top and sides (N) | −314.3 | −383.3 | −68.9 | – | – |
| Floor total (N) | 1020.3 | 923.2 | −97.0 | 850–1050 | yes |
| Floor total, SE of the mean (N) | 6.7 | 5.5 | – | < 15 | yes |
| Sum, floor underside + wing (N) | 2504.1 | 3378.0 | +873.9 | – | – |
| Front tyre downforce (N) | −321.5 | −263.3 | +58.3 | – | – |
| Total drag (N) | 727.7 | 801.4 | +73.6 | – | – |
| Wake edge, x = 0.45 m (Y, m; z 0–4 / 4–8 / 8–12 cm) | 0.395 / 0.395 / 0.405 | 0.315 / 0.305 / 0.305 | 8–10 cm inboard | 0–5 cm inboard (+0–1 cm outboard from the endplate) | **no** |
| Wake edge, x = 0.60 m | 0.385 / 0.385 / 0.385 | 0.305 / 0.295 / 0.295 | 8–9 cm inboard | as above | **no** |
| Inwash Y 0.60–0.80 (Uy/U, x = 0.45 / 0.60) | −0.106 / −0.135 | −0.036 / +0.025 | much weaker; outward at x = 0.60 | – | – |
| Inwash Y 0.40–0.60 (x = 0.45 / 0.60) | −0.075 / −0.057 | −0.078 / −0.072 | a little stronger at x = 0.60 | – | – |
| Cells / mesh min / solve min | 1,963,721 / 4.1 / 130.6 | 1,965,599 / 4.2 / 129.8 | – | about 2.2 h | yes |

Wing load by span strip (pressure, from the surface at iteration 3000):

| Y (m) | 0–0.20 | 0.20–0.40 | 0.40–0.55 | 0.55–0.65 | 0.65–0.75 | 0.75–0.85 | 0.85–0.90 | 0.90–1.00 |
|---|---|---|---|---|---|---|---|---|
| fa_e00 (N) | 342 | 314 | 207 | 125 | 85 | 70 | 27 | 1 |
| fa_e00s (N) | 603 | 580 | 371 | 209 | 146 | 110 | 39 | 14 |

Floor underside by x (N), fa_e00 → fa_e00s: 0.37–1.0 m −28 → −6; 1.0–1.5 m −16 → −68 (−51, all
of it inboard of Y 0.45); 1.5–2.0 m 136 → 129; 2.0–2.5 m 228 → 241; 2.5–3.15 m 618 → 611;
3.15–4.05 m 396 → 399.

- **Acceptance: met.** The mesh gate passes with a warning: 2 highly skewed faces (max
  skewness 4.60, S3 rejects above 100 faces) at the main plane's trailing edge near the tip
  (x ≈ −0.68 m, Y 0.85–0.90 m, z 0.218 m). They lie on the wing, away from the floor and the
  sideways planes, and the wing force is as steady as fa_e00's (SD 4.4 N against 4.8 N). All
  3,000 iterations ran. The floor total's batch means are 930, 929, 927, 907 N (SE 5.5 N).
  F1–F5 read as fa_e00's (F3 and F4 pass; F1, F2 and F5 fail, as in every front-assembly run).
- **fa_e00s is the baseline for every later wing run.** The old wing, which was illegal
  (D-99, D-100), carried 902 N less.
- **The wing:** load rose in every span strip, most at the centre (×1.76 at Y 0–0.20 m,
  ×1.57 at 0.75–0.85 m). At the centre the main plane now sits 346 mm further forward, with the
  flap in its slot. The wing's drag rose 64 N.
- **The floor:** it lost 97 N. 69 N of that is on the top and sides; 51 N is on the underside at
  x 1.0–1.5 m, inboard of Y 0.45 m (the tunnel mouths). Behind x 1.5 m the underside is within
  ±13 N of fa_e00.
- **The wake edge missed its band:** it moved 8–10 cm inboard, against the expected 0–5 cm. The
  miss is in my expectation, not the run. At fa_w02's rate (1 cm per 90 N of wing load) the
  expected wing gain of 330–930 N implied 4–10 cm. The measured rate here is 1 cm per 100–113 N,
  which agrees with fa_w02. Two runs now tie the edge to wing load ahead of the tyre.
- **But the inwash at Y 0.60–0.80 has nearly gone** (−0.106 → −0.036 at x = 0.45; −0.135 →
  +0.025, outward, at x = 0.60). Inboard of the tyre (Y 0.40–0.60) it is unchanged or a little
  stronger. Inference, low confidence: the edge moved because the wake is wider or lower, not
  because the air at Y 0.60–0.80 is pushed inboard harder.
- **Stated limit, unchanged:** the in-car floor (1226 N), the whole-car runs and the reviewer
  package still stand on the old wing. Their numbers are not re-measured.

### Candidate ranking checked against fa_e00s (2026-12-08)

| Rank (was) | Candidate | Article | Change after fa_e00s |
|---|---|---|---|
| 1 (1) | Endplate toed out | Art. 3.9.2 | unchanged. Its target, the edge, is now 8–9 cm further inboard, so there is more to recover |
| 2 (3) | Main plane unloaded outboard of Y 650 (D-87 on the fixed wing) | Art. 3.9.1 | up. Two runs now tie the edge to wing load near the tyre; outboard of Y 0.65 m the wing carries 309 N (183 N before) |
| 3 (4) | Diveplane on the endplate | Art. 3.9.4 | up one, as the vanes drop |
| 4 (2) | Outwash vanes in the wing tip | Art. 3.9.3 | down. Their target, the inwash at Y 0.60–0.80, has nearly gone (outward at x = 0.60) |
| 5–7, –, last | as before | – | unchanged; fa_g01 stays last |

### fa_w03 pre-run: the endplate toed out 6° (D-101), against fa_e00s. Written before the run (2026-12-08)

- **The one change:** the endplate (D-100) turned 6° in plan about its inboard leading corner,
  trailing edge outboard (`--wing w03`, `fw_endplate_toe_deg` 6.0). Its outer face reaches
  Y 971.6 mm, inside RV-FW-EP (Y 975). The case files were written and compared with
  fa_e00s's: only `front_wing.stl` (and the label in `floor_alone.json`) differ. The wing's
  bounds change only in Y (0.922 → 0.972 m) and in the rear x (−0.522 → −0.524 m). The fwing4
  refinement box reaches Y 1.0 m, so it still covers the plate.
- **Legality:** R2 0 points outside RV-FW-PROFILES; R2b 0 points outside RV-FW-EP / RV-FW-TIP
  (test); RS-FWEP-BODY still hidden from the side.
- **Keep rule (the wing rule, unchanged):** (1) the sum (floor underside + wing) rises by more
  than max(100 N, 2√(se_b² + se_r²)); (2) the floor total does not fall; (3) the wing stays
  legal.
- **What I expect against fa_e00s (inference, low confidence):**

| Quantity | fa_e00s | Expected change |
|---|---|---|
| Front wing downforce (N) | 2071.5 | −60 to +20 |
| Floor underside (N) | 1306.5 | −20 to +100 |
| Floor total (N) | 923.2 | −20 to +80 |
| Sum (N) | 3378.0 | −60 to +120 |
| Wake edge (cm, + = outboard) | 0.30–0.315 m | 0 to +3 |
| Wing drag (N) | 193.7 | 0 to +15 |

- **Odds:** the keep threshold (100 N) sits near the top of the expected range, so I expect it
  not to be kept (about 1 chance in 6). The run is still worth its cost: it measures whether
  turning the plate moves the edge at all. That settles whether ranks 3 and 4, which act in
  the same place, are worth a run.
- **Acceptance:** the mesh gate passes, all 3,000 iterations finish, and the floor total's SE
  stays under 15 N.
- **Cost and memory:** about 2.2 h, 3.0–3.6 GB. $0.

### Whole car, revision D, with the wing as designed (D-99, D-100): run h05d_wfix. Written before the run (2026-12-08)

> **Interim (Vishnu, 2026-12-08).** h05d_wfix's front wing fails Art. 3.9.1 h, i, j, k and l (audit
> below). Its result is graded and kept on record, but it is interim: the whole-car reference becomes
> the run with the D-103 wing, which follows fa_e00l.

Vishnu (2026-12-08): "After fa_w03 finishes, run the whole car with the fixed wing and legal
endplate (D-99, D-100) on revision D, nothing else changed … This goes ahead of further wing
candidates."

- **The change from h05d:** the front wing only (D-99 sweep, D-100 endplate). This is two fault
  fixes, accepted together as in fa_e00s. `python -m cfd.run_case h05d_wfix --revision D --avg 1000
  --keep-scratch`: nominal parameters (flap 22°), coarse mesh (h0 0.32 m), 2500 iterations
  (D-45), fields and forces averaged over the last 1000, SE from 4 batch means of 250. These are
  h05d's settings.
- **Checked that nothing else changes (measured):** with `fw_sweep_exact` False and
  `fw_endplate_legal` None, the revision D car written today is byte-identical to h05d's
  (`body.stl`, `wheel_front.stl`, `wheel_rear.stl`). With the wing fixes, every vertex that
  differs lies in the wing's box (x −1.342 to −0.522 m, Y ≤ 0.922 m, z 0.125 to 0.504 m).
  The one exception is a single vertex on the half-car cut face at Y −0.05 m, outside the
  domain. The wheels are unchanged.
- **Known mesh difference, accepted:** the new endplate reaches about 0.51 m above the ground,
  above the fwing4 box's top (0.45 m), so its top 60 mm is meshed one level coarser. The old
  endplate's top (about 0.46 m) was already above it. The boxes stay as they are ("nothing
  else changed"), as in fa_e00s.
- **Legality:** stage 1 on the nominal car (R2, R2b, M2) is run with the flap-range check below.
- **No keep rule.** This is a measurement and becomes the reference car for later work. The band
  (D-30) stays as written.
- **Acceptance:** the mesh gate passes (S1–S6), all 2500 iterations finish, and the whole-car
  downforce's SE stays under 30 N (h05d: 16 N).
- **The air reaching the floor and the rear wing, measured the same way on h05d and on this run:**
  - Floor: `cfd/car_inflow.py` (new) samples the floor runs' inflow planes (x = 0.45–1.5 m)
    on the kept solution with no solve. It writes the flow rate, Ux/U and Cp0 inside the
    tunnel's band, plus the sideways measure behind the front tyre. h05d's solution is kept,
    so it is measured the same way before this run starts (about 5 min).
  - Rear wing: `cfd/flow_probe.py` (Cp0 on the plane 50 mm ahead of the main plane, over the
    wing's frontal window), as for h05d.

**What I expect (inference, low confidence).** Region boxes as in every whole-car run. The scaling
comes from two measured pairs: fa_e00 → fa_e00s (the wing ×1.77 in the front assembly), and
h05d → h05d_nofw (in the car, the wing's 965 N cost the underfloor 174 N and the rear wing 89 N,
about 18 N and 9 N per 100 N of wing).

| Quantity | h05d | Expect h05d_wfix | Why |
|---|---|---|---|
| Front wing (region) | +986 N | **+1600 to +1850 N** | ×1.6–1.9, as in fa_e00s |
| Underfloor (region) | +1283 N | +1080 to +1200 N | 11–26 N lost per 100 N of added wing; fa_e00s lost 97 N of floor for 902 N |
| Rear wing (region) | +678 N | +580 to +640 N | 5–13 N lost per 100 N of added wing (h05d_nofw) |
| Upper body (region) | −1299 N | −1330 to −1450 N | more upwash at the front arms and nose (h05d_nofw: the wing's wash costs the body about 150 N by part) |
| Wheels (region) | −704 N | −700 to −640 N | fa_e00s: front tyre +58 N |
| **Whole-car downforce** | **+943 N** (SE 16) | **+1100 to +1700 N** | the sum |
| CLA (band 1.0–6.0 m²) | 0.63 m² | 0.74–1.14 m²: **a pass needs 1500 N; about 1 chance in 3** | q = 1500 Pa |
| CDA (band 0.5–2.0 m²) | 1.15 m² | 1.18–1.22 m²: pass | wing drag +40 to +100 N |
| CLA/CDA (band 1–5) | 0.55 | 0.6–0.95: **most likely a fail** | a pass needs about 1800 N |
| Front share of downforce | 51 % (492 / 464 N) | **80–97 %** | the wing sits 0.9 m ahead of the front axle, so each added 100 N puts about 125 N on the front axle and takes 25 N off the rear; the floor and rear-wing losses also come off the rear |
| Tunnel flow rate at x = 0.45 / 0.60 m | to be measured on h05d first | 2–8 % lower | the wake edge moved 8–10 cm inboard in fa_e00s |
| Wake edge behind the front tyre | to be measured on h05d first | 4–10 cm further inboard | fa_e00s |
| Rear-wing inflow, Cp0 over its window | 0.573 | 0.52–0.60 | |
| Cells / mesh / solve / memory | 2.17 M / 5.2 / 120.5 min / 3.5 GB | +0–2 % / 5–6 / 115–130 min / under 4 GB | |

- **Balance:** at 80–97 % front the car is far from the design target of about 40 % (claimed,
  lessons A10). Balance is reported, not graded. If the run confirms it, the rear of the car
  (floor and rear wing) becomes the larger lever before more front-wing load is worth having.
  That would be put to Vishnu with the result, not acted on.
- **Stated limit:** one ride height and flap angle, coarse mesh, steady RANS. The tyre model and
  the 18 % iteration-to-iteration scatter are as in h05d.
- **Cost:** about 2.2 h, under 4 GB, $0. **Queue:** fa_w03 (solving, ends about 18:35) → h05d
  measured by `car_inflow` (about 5 min) → h05d_wfix. Further wing candidates wait for it.

### Front flap range narrowed for B3 (D-102, Vishnu's decision, 2026-12-08)

| Cars, stage 1, shape revision D, h0 0.32 m | Pass | Rejected | R2 points outside | With a warning |
|---|---|---|---|---|
| 280 planned (192 train, 48 test_in, 40 test_out) | 280 | 0 | 0 | M1 only (floor gap 1–3 cells), as before |
| Nominal, 32 corners, 32 reserve | 65 | 0 | 0 | |
| **All: 345** | **345** | **0** | **0** | **25** (all M1) |

Measured 2026-12-08, 15.2 min on 2 workers ([`preflight-stage1.csv`](preflight-stage1.csv),
written again; the earlier file was revision B under the old range).

- **Decision (Vishnu):** "narrow the front flap range so every case is legal. Do not redesign the
  wing centre."
- **New range: 12.0–22.0°** (was 12–32°). **Margin: 1.0° under the 23.0° limit,** which is 3.1 mm in Z
  at the centreline. The flap's top reaches Z 276.9 mm at Y 0 at 22.0°, against A1-21.1's
  Z 280 line, and the gap closes at about 3.2 mm per degree. At 23.0° the flap is already
  0.17 mm over the line and passes only through R2's 0.5 mm tolerance, so the true limit is about
  22.95°. The margin covers that tolerance and small later changes to the flap's section or slot.
- **The binding line, corrected:** it is A1-21.1's upper outline at the centreline (Z 280 at Y 0),
  not the A1-21.10 plan line named in the D-99 section, which keeps 40 mm to spare.
- **The plan:** `design.py` was run again with the same seeds. Every column except the flap is
  unchanged, case by case (design.csv and reserve.csv). The flap column is the old one mapped
  onto the new range, 12 + (old − 12)/2, to within 0.005°. The splits and run order are
  unchanged. No batch case had run, so redrawing the plan follows design.py's rule.
- **A test** checks that every planned and reserve flap angle lies in 12–22°, that R2 passes at
  12° and 22°, and that it fails at 23.5°.
- **Nominal: I recommend it stays at 22.0°.** Every run so far (h0 to h05f, all fa_* runs) is at
  22°, and the whole-car run h05d_wfix must change nothing but the wing. The cost: the nominal
  car now sits on the top edge of the training range, where a surrogate is least certain. It is
  inside the range, not an extrapolation, and in the plan about 24 of the 240 in-range cases
  lie within 1° of it. Moving it to the centre (17°) would need its own baseline run. That is
  Vishnu's call.
- **Open point found while doing this:** `dims.SHAPE_REVISION` still defaults to "C". Revision D is
  the reference car (E and F were not kept), and stage 1 here was run on D. The revision the batch
  builds should be set before B3 starts. B3 stays on hold.

**h05d measured by `cfd/car_inflow.py` before h05d_wfix started (2026-12-08; the expectations above
are not changed).** In the tunnel's band, under its roof, full car:

| Plane x (m) | 0.45 | 0.60 | 0.80 | 1.00 | 1.20 | 1.50 |
|---|---|---|---|---|---|---|
| Flow (m³/s) | 7.933 | 7.413 | 6.281 | 5.652 | 4.989 | 3.899 |
| Cp0 | 0.551 | 0.552 | 0.651 | 0.731 | 0.796 | 0.830 |
| Ux/U | 0.607 | 0.613 | 0.637 | 0.739 | 0.846 | 0.960 |

Sideways measure, h05d: wake edge Y 0.435–0.445 m at x = 0.45 and 0.435 m at x = 0.60; inwash at
Y 0.60–0.80 +0.004 / +0.089, at Y 0.40–0.60 −0.055 / −0.016. In the car, the wake's inner edge sits
4–5 cm further outboard than in fa_e00 (0.385–0.405 m). Fixed while doing it: `cfd/sideways.py`
looked up `pTotal` even when `pTotalMean` was present, and failed on whole-car cases, which
write only the mean. The result for the floor runs does not change.

### fa_w03 result: the endplate toed out 6° (D-101). **Not kept** (measured, 2026-12-08)

| Quantity | fa_e00s | fa_w03 | Change | Expected | In band |
|---|---|---|---|---|---|
| Front wing downforce (N) | 2071.5 | 2083.2 | +11.6 | −60 to +20 | yes |
| Floor underside (N) | 1306.5 | 1302.4 | −4.1 | −20 to +100 | yes (low end) |
| Floor total (N) | 923.2 | 917.0 | −6.2 | −20 to +80 | yes (low end) |
| **Sum, underside + wing (N)** | 3378.0 | 3385.6 | **+7.5** | −60 to +120; **keep needs > +100** | **fails rule (1)** |
| Floor total SE (N) | 5.5 | 2.7 | – | < 15 | yes |
| Wing drag (N) | 193.7 | 198.7 | +5.0 | 0 to +15 | yes |
| Wake edge, x = 0.45 (Y, m; z 0–4 / 4–8 / 8–12 cm) | 0.315 / 0.305 / 0.305 | 0.315 / 0.315 / 0.315 | 0 to +1 cm (outboard) | 0 to +3 cm | yes (low end) |
| Wake edge, x = 0.60 | 0.305 / 0.295 / 0.295 | 0.305 / 0.305 / 0.305 | 0 to +1 cm | 0 to +3 cm | yes (low end) |
| Inwash Y 0.60–0.80 (x = 0.45 / 0.60) | −0.036 / +0.025 | −0.003 / −0.002 | toward zero at both | – | – |
| Inwash Y 0.40–0.60 (x = 0.45 / 0.60) | −0.078 / −0.072 | −0.061 / −0.071 | weaker at x = 0.45 | – | – |
| Cells / mesh / solve (min) | 1,965,599 / 4.2 / 129.8 | 1,969,772 / 4.0 / 134.2 | – | about 2.2 h | yes |

Floor underside by x (N), fa_e00s → fa_w03: 0.37–1.0 m −6 → −36 (−30); 1.0–1.5 m −68 → −69;
1.5–2.0 m 129 → 135; 2.0–2.5 m 241 → 244; 2.5–3.15 m 611 → 622; 3.15–4.05 m 399 → 406. Wing by span
strip: within ±6 N of fa_e00s inboard of Y 0.85 m; the tip strip (0.90–1.00 m) 14 → 22 N.

- **Keep rule:** (1) fails (+7.5 N against 100 N); (2) the floor total fell 6.2 N, inside its noise
  (2√(5.5² + 2.7²) = 12 N) but a fall all the same; (3) holds (R2, R2b pass). **Not kept;
  fa_e00s stays the baseline.**
- **Acceptance:** met. The mesh gate passes with 1 highly skewed face (max 4.50, warning only).
  All 3,000 iterations ran.
- **What it shows:** turning the plate cancels the inwash outboard (Y 0.60–0.80) at both planes,
  and weakens it inboard at x = 0.45. But the wake edge moved by at most one 1 cm bin, and the
  floor did not gain. So the flow beside the tyre can be turned without moving the edge.
  Together with fa_w02 and fa_e00s (edge 1 cm per 90–113 N of wing load), the edge looks set by
  the wing's load ahead of the tyre, not by the sideways flow at Y 0.6–0.8 (inference, three
  runs). Candidates 3 (diveplane) and 4 (tip vanes) act in the same place as the toe, so I now
  expect little from them. Candidate 2 (unloading the outboard main plane) acts on the load,
  and costs wing downforce.
- **Next:** wing candidates wait for h05d_wfix, as Vishnu set. The ranking is to be redone with
  that run's balance in view.

### Literature check: does the wing move the tyre's wake through its separation on top? (2026-12-08)

Vishnu asked me to check Martins, Correia and Silva 2021 (L-07) against the edge finding (the
wake's inner edge moves inboard by about 1 cm per 100 N of wing load: fa_w02, fa_e00s). L-07 ties
the wheel wake to the flap setting: upwash ahead of the tyre moves the separation point on top of
the tyre rearwards, which lowers the wake and spreads it. Our tyre is known to separate too late
(wheel-layer.md: Cp −0.98 at θ 270° against −0.44 measured; the experiment separates near 280°).

**Measured on our runs (`cfd/tyre_top.py`, new): Cp over the top of the front tyre at its mid-plane,
averaged fields.** θ: 0 front, 270 top; the flow passes over the top with θ falling.

| Run | Wing (N) | θ 300 | 290 | 280 | 270 | 260 | 250 | 240 | 230 | 220 | Cp min (θ) | Recovered to −0.45 at θ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fa_e00 (old wing) | 1170 | −0.65 | −0.90 | −1.13 | −1.07 | −1.11 | −0.90 | −0.60 | −0.27 | −0.01 | −1.21 (263°) | 235° |
| fa_w02 | 1490 | −0.64 | −0.89 | −1.13 | −1.08 | −1.12 | −0.92 | −0.63 | −0.30 | −0.03 | −1.22 (263°) | 235° |
| fa_e00s (wing as designed) | 2072 | −0.64 | −0.89 | −1.13 | −1.08 | −1.12 | −0.92 | −0.63 | −0.30 | −0.04 | −1.22 (263°) | 235° |
| fa_w03 (toe 6°) | 2083 | −0.62 | −0.88 | −1.13 | −1.08 | −1.13 | −0.94 | −0.66 | −0.32 | −0.05 | −1.23 (263°) | 232° |
| h05d_nofw (car, no wing) | – | −0.62 | −0.85 | −1.06 | −0.97 | −0.96 | −0.71 | −0.45 | −0.26 | −0.22 | −1.12 (279°) | 243° |
| h05d (car, old wing) | 986 (region) | −0.65 | −0.85 | −1.03 | −0.91 | −0.85 | −0.58 | −0.39 | −0.31 | −0.30 | −1.09 (279°) | 243° |

- **In our model the separation over the top does not move with wing load.** From fa_e00 to fa_e00s
  the wing gained 902 N. Behind the top, Cp changed by 0.01–0.03 and the recovery angle did not
  move; the toe moved it 3°. The edge moved 8–10 cm over the same pair. So the route L-07
  describes is not what moves our edge; something else does. My inference, not tested: the
  wing's own wake, its lower-edge vortex and the blockage it adds at the tyre's inner lower
  shoulder, where the jets leave.
- **Our tyre's boundary layer stays attached far past where it should.** The suction peaks at
  θ 263° and recovers only by about 235°, 35° past the top. The experiment separates near 280°,
  10° before the top (wheel-layer.md). A layer that is already held on that long has little room
  to be "delayed" further, which fits the null result above (inference).
- **Even with the wing removed (h05d_nofw), the car's tyre top changes by at most 0.13 in Cp,** and
  the change goes the other way to L-07's: with the wing, Cp behind the top is less negative. That
  comparison also changes blockage and the stagnation point, so it is not a clean test.

**What this implies for the 1 cm per 100 N finding:**

1. **The sign agrees with L-07.** In L-07, the highest flap incidence put the wake at their "underbody
   intake" plane closer to the car's centre, wider and shorter. That is the same direction as our
   edge. L-07 is qualitative, from one 2° step, non-linear (30° and 32° are alike), and modelled
   no underbody. It gives no rate to compare with ours.
2. **The size of our rate is not assessed for the real flow.** The mechanism L-07 names is the very
   feature our tyre model gets wrong, and in our model that route is shut (table). The real flow
   has a route ours lacks, so its sensitivity could be larger than 1 cm per 100 N. Our route
   could also be over- or under-predicted. Label: **measured in our model; not assessed for
   the real flow.**
3. **The baseline wake is probably biased too.** By L-07's logic, a separation that is too late gives
   a lower, wider wake. So our edge probably sits further inboard than the real one (inference),
   and the floor's loss at the tunnel mouths is probably overstated. In h05d the car's edge sits
   4–5 cm further outboard than in the front-assembly runs (0.435 against 0.385–0.405 m).
4. **For decisions:** any trade of wing load against floor load that rests on the edge rate carries
   this as a stated limit. Fixing it is the wheel layer's open item. Steady wall functions (W2a),
   a resolved wall (W2d) and URANS (W2e) all leave the top attached (W2e: Cp −1.01 at 270°).
   L-07 used DDES, and that is the step not yet taken. It is held: an unsteady campaign needs
   Vishnu's go-ahead.

**Cravero and Marsano 2022 (L-W8) against W2a:** see wheel-layer.md, "Literature check: L-W8".
In short, their rotating wheel gives CD ≈ 0.48, CL ≈ 0.22 with a resolved wall. W2a gives 0.70 / 0.40
with wall functions. W2d (a resolved wall, not kept) gives 0.50 / 0.26, close to theirs. Their
paper reports none of the checks W2a fails (the contact peak and the wake width).

**The paper Vishnu attached (L-14, Granados-Ortiz et al. 2023)** is neither of the two named above.
It builds its car on the PERRINN CAD, so under the cleanroom rule only its text findings are
recorded (sources.md) and nothing of its geometry is used. It has no tyre-separation or
flap-sweep result.

### Plausibility check: our front wing against L-14 (Granados-Ortiz et al. 2023) (2026-12-08)

| | Full wing downforce | Full wing drag | L/D | Conditions | Label |
|---|---|---|---|---|---|
| Ours, fa_e00s (wing as designed, with floor and tyre) | 2072 N | 194 N | 10.7 | half model, forces doubled (`floor_alone`), 50 m/s, ρ 1.2 | measured |
| L-14 parametric | 1545 N | 262 N | 5.9 | half model (Table 6 halves 772.5 / 131.0 N), 50 m/s, ρ 1.225 | claimed |
| L-14 adjoint | 1595 N | 288 N | 5.5 | as above (797.5 / 144.1 N) | claimed |

- **Ours is the full wing.** `floor_alone` doubles the half model's patch forces, and the span-strip sum
  over the half wing, doubled, gives the same 2072 N. **L-14's 1545–1594 N is also the full wing.** I had
  recorded it as the half wing in sources.md; that is corrected. At equal coefficients our ρ (1.2)
  would make our force 2 % lower, so the gap is slightly larger than it looks.
- **The rules do not explain the gap.** Both wings sit in the same RV-FW family. L-14 used the 2021
  issue; ours is the 2022 Issue 13, with the same App. 1 §21 outline. Art. 3.9.1 a allows up to four
  closed sections per Y plane. L-14 uses more elements and we use two (main plane 330 mm at 4°,
  flap 200 mm at 22°). More elements usually allow more lift, not less.
- **Geometry may explain part of the load (inference).** Our wing runs full chord to Y 900. At the
  centre its lowest point is about 0.125 m above the ground, h/c ≈ 0.24 on the 530 mm total chord.
  Its 6 % camber is high, and the sections are not optimised for L/D. The centre strip carries
  1508 N per metre of span, a sectional CL of about 1.9 on the total chord. That is high, but a
  two-element wing in strong ground effect can plausibly reach it (no figure from our sources).
  L-14's elements were optimised in 2D for Cz/Cx and run behind a body we may not look at
  (PERRINN), so its geometry cannot be compared.
- **What it does not explain: half the drag at 30 % more load.** A rough check: with e = 1 in free air,
  the induced drag of 2072 N on a 1.84 m span is about 270 N. Ground effect cuts that substantially,
  so 194 N in total is possible, but at the optimistic end. Both studies use steady RANS with wall
  functions on the wing. On our coarser mesh a 22° flap that stays attached would give too much
  load and too little drag. That is the same direction as our tyre's known error (inference, not
  tested). **Reading: our wing's L/D is probably optimistic. No correction is applied; the measured
  numbers stand.**
- **Legality finding while checking (measured): our wing breaks Art. 3.9.1 i.** "Inboard of Y=300, the
  forward-most two closed sections, must have a maximum thickness of at least 25mm when measured
  in the Z direction." Sections of the built wing (flap 22° and 12°, Y 50–290 mm): main plane 33.0 mm,
  flap 16.2–16.9 mm. The flap is the second of the two forward-most sections, so it is 8–9 mm too thin.
  Two other clauses pass. 3.9.1 a: 2 sections. 3.9.1 c: the gap between sections is 7.5–10.3 mm
  inboard and 5.0–8.1 mm outboard of Y 400, against 5–15 mm; at flap 12° outboard it sits exactly
  on the 5.0 mm limit.
  The other clauses of 3.9.1 (b, d–h, j, k) are not checked by the preflight. ~~Clause l needs the FIA
  surface RS-FW-PROFILES, which is excluded (D-59), so it cannot be checked.~~ [Corrected the same day:
  RS-FW-PROFILES is defined in the text, App. 1 §24.1, so clause l can be checked; see "Art. 3.9.1 audit"
  below.] Preflight R2 tests the volume only. **This changes the wing and the baseline again, so it waits for Vishnu.** A thicker
  inboard flap would change the load a little; I expect only a small effect (inference). It is a
  stated limit on fa_e00s, fa_w03 and h05d_wfix.

### Tyre bias, method written before h05d_wfix is graded (inference, 2026-12-08)

The measured whole-car numbers and the band stay as they are. Beside them I report a **stated bias**
from the tyre model, worked out as follows, before the result is seen:

- **The tyre's own lift.** W2a (our tyre model on the benchmark wheel) gives CL 0.40. The sources
  give 0.22–0.28 for a rotating wheel: Cravero and Marsano and Mears (L-W8), and our own
  resolved-wall W2d, 0.26. So 0.12–0.18 of W2a's 0.40, **30–45 % of the tyre's lift, is likely
  model error.** On the car this is applied to the tyres' net lift by part (h05d: 705 N). It
  assumes the isolated wheel's error carries over to the car's tyres. They are a different size
  and sit in the wing's wake, so this is an inference with low confidence.
- **Which way it moves the floor (L-07's reasoning).** Our tyre separates too late over the top. By
  L-07, a later separation gives a lower, wider wake, so more of the front tyre's wake reaches the
  tunnel mouths. **The floor number is therefore probably understated.** The size is not assessed:
  our model shows no separation response to compare with (tyre-top table above), and the
  wake-width checks (P5) say our isolated wake is too narrow, not too wide. Those two pull in
  opposite directions, so only the direction is stated, with low confidence.
- **Drag, for completeness.** W2a's CD is 0.70 against 0.48–0.51, so about 30 % of the tyres' drag
  is likely model error. Tyre drag was 984 N of 1725 N in h05d.
- **Reported as:** the measured whole-car downforce; the tyre-lift bias as a range in newtons (30–45 %
  of the measured tyre lift, sign: the true downforce is higher); and the floor bias as a direction
  only. The adjusted totals are not used for any gate or band.

### Art. 3.9.1 audit of the built front wing (measured, 2026-12-08)

A scratch checker (sections every 10 mm of Y, flap 22° and 12°, wing as built for fa_e00s / h05d_wfix)
tests each clause of Art. 3.9.1 against the text. The two flap angles give the same verdicts.

| Clause | Requirement (short) | Ours | Verdict |
|---|---|---|---|
| a | ≤ 4 closed sections per Y plane | 2 | pass |
| b | no concave radius < 50 mm | smallest 189 mm | pass |
| c | gap between sections 5–15 mm | 5.0–10.3 mm (5.0 at 12°, outboard) | pass, on the limit |
| d, e | trailing edges seen / hidden as required | as required | pass |
| f | no concave part visible from below | none | pass |
| g | lower surface slope positive within 40 mm of TE | yes | pass |
| h | within 40 mm of TE, upper-to-lower ≤ 8 mm outboard of Y 500, ≤ 15 mm inboard | main plane 8.5 mm at Y 505–895; step at the flap split, Y 395 | **fail** (main plane by 0.5 mm) |
| i | first two sections ≥ 25 mm thick in Z inboard of Y 300 | flap 16.2–16.9 mm | **fail** |
| j | surface normal within 25° (first two elements) of the plane normal to RS-FW-SECTION (App. 1 §26) | flat end caps (flap tip at Y 650, the steps at the Y 400 flap split, main plane end at Y 900), up to 69°; 25,300 mm² in all | **fail** (the Y 900 cap is joined to the endplate fill; whether it counts is a reading) |
| k | trailing edges in plan: one tangent-continuous curve, radius ≥ 200 mm | V-kink at Y 0 on both elements (the sweep meets the mirror); step at the flap split, Y 400 | **fail** |
| l | RS-FW-PROFILES (App. 1 §24.1, plan at Z 400) hidden from below by the profiles | uncovered outboard of the flap tip, Y 655–895: from the main-plane TE back to the §24.1 line, up to about 180 mm of chord at Y 800 | **fail** |

- **What this means.** The wing breaks five clauses, not one. i, h and k are local fixes: a thicker
  inboard flap, a thinner main-plane trailing edge outboard, and a rounded trailing edge at the centre.
  j needs the flap's ends and its Y 400 split blended instead of stepped. **l needs a redesign of the
  outboard wing:** the profiles must reach back to the §24.1 line (XF −525 at Y 800–900), so the flap or
  a third element has to run out to Y 900, below the A1-21.1 line d roof. That is where the front
  tyre's wake starts, the largest lever in the study, so the fix is not a small change to the car.
- **Rounding the centre (k) moves the flap TE rearward there**, by at least s·y0/2 ≈ 15 mm for a 200 mm
  radius (s = 375/975). At 22° the flap TE at Y 0 is XF −821; the A1-21.10 e rear line is at −800, so
  about 6 mm would remain (geometry, measured on the current wing; the rounded wing is not built).
- **Trials for clause i alone (geometry only, not run in CFD):** a flap t/c 0.13 inboard gives 26.3–27.4 mm.
  Raising the slot to keep the gap pushes the 22° nominal over the A1-21.1 Z 280 line (R2 first fails at
  21.5–22.0°). Cutting the plan overlap from 15 to 3 mm keeps the gap at 6.6–9.3 mm and R2 passes to
  23.0°. A t/c 0.13 flap outboard of Y 500 would break h (about 11 mm at 40 mm from TE, limit 8), so the
  thickening must taper out between Y 300 and 500.
- **Status.** All front-assembly and whole-car runs to date used this wing, so each carries these
  failures as a stated limit. The preflight did not catch them because R2 tests the volume, not the
  sections; a 3.9.1 section check will join the preflight with the fix. **The fix waits for Vishnu's
  scope decision (i alone, or all five in one wing revision).**

### D-103: the front wing rebuilt to Art. 3.9.1 (geometry measured, 2026-12-08)

Vishnu's decision: "All five, one revision". The new wing is behind the dimension `fw391`, which stays
False until h05d_wfix is graded, because the grade rebuilds that car's wing from code.

| Clause | Old wing (fa_e00s … h05d_wfix) | D-103 wing, flap 12° / 22° | Limit |
|---|---|---|---|
| c gap between sections | 5.0–10.3 mm | 7.9–9.3 / 9.2–10.6 mm | 5–15 mm |
| h TE upper-to-lower, outboard of Y 500 | 8.5 mm (main plane) | 7.2 mm | ≤ 8 mm |
| i flap Z-thickness, inboard of Y 300 | 16.2–16.9 mm | 26.2 / 27.4 mm | ≥ 25 mm |
| j worst normal angle (exposed surface) | 69° (end caps, flap split) | 20.4° | ≤ 25° |
| k smallest TE radius in plan | V-kink at Y 0 (0 mm), step at Y 400 | 234 mm | ≥ 200 mm |
| l RS-FW-PROFILES cover, worst margin | up to 180 mm uncovered at Y 800 | +9.0 / +9.5 mm (Y 805) | ≥ 0 |
| a, b, d–g | pass | pass | – |
| R2 / R2b | pass / pass | pass / pass; R2 first fails at 23.25° | – |

| Span station | Old wing at 22°: x (XF), z (mm) | D-103 at 22°: x, z |
|---|---|---|
| Y 5 | −1338…−838, 137…277 | −1328…−816, 137…277 |
| Y 450 | −1167…−659, 137…250 | −1172…−652, 138…252 |
| Y 600 | −1109…−601, 137…250 | −1114…−594, 138…246 |
| Y 750 | −1052…−722, 137…188 (main plane only) | −1057…−536, 119…195 (two elements) |
| Y 895 | −996…−667, 137…188 (main plane only) | −1001…−482, 106…160 (two elements) |

- **The change:** both elements are lofted through span stations and run to Y 900. Inboard, the wing
  is the old one, except for a thicker flap (t/c 0.13 inboard of Y 300), a slot overlap of 3 mm
  instead of 15, and the centre rounded in plan. Outboard of Y 550 it blends down and flatter.
  At Y 900 the main plane's LE is at Z 144 and 2° nose-up, and the flap is at 4° with a 192 mm
  chord, so both fit under Z 170 and run into the tip fill. The flap now covers Y 650–900, where
  there was only main plane before. Every number is a design choice: the smallest change I found
  that passes, not optimised (D-103).
- **Preflight R2c** (`carscript/art391.py`) checks clauses a, c, e, g–l on every car with
  `fw391` on (about 6 s per car). b, d and f were checked once by hand; they pass. The old wing
  fails R2c, which a test covers. 87 tests pass.
- **The flap range (D-102) stands:** R2 first fails at 23.25°, as before.

### fa_e00l pre-run: the baseline with the D-103 wing. Written before the run (2026-12-08)

- **What it is:** fa_e00s's case with `fw391` on, nothing else changed:
  `python -m cfd.floor_alone run fa_e00l --floor donor_t17 --front --front-sep --avg 1000`.
  It runs after h05d_wfix is graded, with `fw391` set True by then. The case files are written and
  compared with fa_e00s's before the solve; only `front_wing.stl` may differ.
- **No keep rule:** this is a legality fix, so fa_e00l becomes the baseline if it passes acceptance.
  Acceptance: the mesh gate passes, all 3,000 iterations run, and the floor total's SE of the mean
  stays under 15 N.
- **What I expect against fa_e00s (inference, low confidence):**
  - Wing downforce 1850–2300 N (fa_e00s 2072 N). Inboard is about the same. Outboard of Y 0.55 m
    (504 N in fa_e00s) the flap adds area and the wing sits nearer the ground, but both elements
    run at lower angles. I cannot tell which wins.
  - Wing drag 160–260 N (194 N).
  - Floor underside 1200–1400 N; floor total 850–1050 N.
  - Wake edge at x 0.45 m: within ±4 cm of fa_e00s's 0.30–0.32 m. The load rule (1 cm per
    100 N) gives ±2 cm; the outboard geometry ahead of the tyre is new, hence the wider band.
  - Inwash Y 0.60–0.80 m: not predicted. The outboard flap at 4° turns air differently in front
    of the tyre.
- **Afterwards:** every later wing candidate is measured against fa_e00l. The whole-car runs
  (h05d, h05d_wfix) stay on the old wing and carry it as a stated limit, until Vishnu decides on a
  whole-car rerun.
- **Cost and memory:** about 2.2 h and 3.0–3.6 GB, $0. The lofted wing has more surface
  triangles, and the mesh is not expected to grow by more than 5 %.

### Disk housekeeping (2026-12-08)

- **Done (Vishnu's instruction):** wh_w2c_cfmesh's meshes (`*/constant/polyMesh`) and cell-volume
  fields (`*/constant/cellVolume`) were deleted, 2.0 GB. Its logs, `*.out`, `trials.jsonl`, `wheel.json`,
  settings (`system`, `0.orig`) and input surfaces were kept, so the gate outcome stands and the trials
  can be re-meshed. Free disk went from 14.8 to 17 GB.
- **Large and safe to remove, not done (each needs Vishnu's yes).** Each front-assembly or whole-car
  folder keeps its decomposed mesh and final fields in `processor*`. The result, the logs, `postProcessing`
  (sampled planes and surfaces) and the grade files are separate and would stay. Removing `processor*`
  loses only the ability to sample a new field from that run.
  - Superseded, result recorded, no re-measure planned (about 9.3 GB): fa00_revC, fa_d00_donor, fa_d01_front,
    fa_d01_t17, fa_d01_tyre, fa_d01_wing, fa_e00f, fa_e01, fa_e02, fa_g01f, fa_w01 (front assembly, 0.46–0.67 GB
    each); h05a/b/c_nominal_coarse, h05e, h05f (whole car, 0.50–0.74 GB each).
  - Safe after fa_e00l is graded (about 2.0 GB): fa_e00, fa_w02, fa_w03 (old-wing baseline and candidates).
  - Keep: fa_e00s, h05d_nominal_coarse, h05d_nofw, h05d_wfix (current references), the wheel and
    tutorial cases (small), reviewer-package.

### Whole-car legality audit (2026-12-08, no geometry, no solver time)

| Status | Article 3 | Arts 10, 12, 13, 14 | Total |
|---|---|---|---|
| Checked by code, all conditions | 0 | 0 | **0** |
| Checked by code, some conditions (hand checks inside these rows) | 9 | 3 | **12** |
| Checked by hand only | 0 | 0 | **0** |
| **Not checked** (part modelled) | 35 | 11 | **46** |
| Part not modelled (13 of them mandatory parts) | 22 | 7 | **29** |
| Not applicable to a rigid CFD shape (flexibility, construction, adjustability, tappings, datums) | 25 | 0 | **25** |
| Rows | 91 | 21 | **112** |

Full table, one row per clause: [legality-audit.md](legality-audit.md).

- **58 of the 87 clauses that apply to the modelled parts are unchecked or only partly checked**
  (46 not checked, 12 partly). None is fully checked.
- **Failures confirmed by reading code and text:**
  - 3.14.1 g: the fairing aspect ratio is 3.64–3.75 on 9 of 12 fairings, against 3.5. sources.md D-81
    said otherwise; that is now corrected.
  - 3.6.4 a: the mirror body is 260 × 190 × 110 mm, against a box of 75 × 160 × 80.
  - 3.10.2 b: the pylon is 30 mm thick, against 25.
  - 10.10.1: the front wheel origin is at least 5 mm outboard of Y 635 (about 17 mm if the rim is
    centred in the tyre).
  - Preflight R3 tests the floor of revision C and earlier, not the donor floor that is in the car.
- **Likely failures (inference from dims against the text):**
  - the rear-wing endplate box (3.10.4, 3.10.5, 3.10.7) and the beam wing seen from the side (3.10.9);
  - the engine cover in side view (3.7.3 b);
  - the roll structure at XC 35, about 966.5 mm against 968 (12.4.1);
  - the chassis below RV-CH-FRONT (3.6.2);
  - the bib (3.5.4), the tail (3.8.1) and the sidepod's clearance to RV-FLOOR-EDGE (3.7.2).
- **Already known and recorded:** 3.5.1 e–h, 3.9.2 d, 3.9.5 c and 3.9.6.
- **Mandatory parts not modelled:** the plank, floor fences, tailpipe, rear-wing separators, wheel
  bodywork, rims, rear impact structure, mirror glass and rear lights.
- **What it means for the results:** every whole-car number so far comes from a car that breaks several
  shape rules beyond the front wing. Each break is local, but the rear-wing, mirror and fairing sizes
  touch forces we report. No result changes. The audit is a stated limit on every car, and which fixes
  to make is Vishnu's call.

### D-104: whole-car fixes from the legality audit (geometry measured, 2026-12-08)

Vishnu: "Fix them first" (before the whole-car run with the D-103 wing). Behind `d104` and `d104_track`,
both off until h05d_wfix is graded. On the nominal car with D-103 and D-104, revision D:

| Clause | Was | D-104 | Limit |
|---|---|---|---|
| 3.14.1 g fairing aspect ratio | 3.64–3.75 on 9 of 12 | ≤ 3.33 (90×27, 80×24 mm) | ≤ 3.5 |
| 3.6.4 a mirror body | 260 × 190 × 110 mm ellipsoid | 0 of 578 vertices outside the 80 × 160 × 75 mm box (face at 65°) | inside the box |
| 3.6.4 b mirror inner stay | Z 528 at its lowest | Z 563–644.5, X 1100–1124, inboard of Y 445 | Z 550 to box floor + 25 (645) |
| 3.10.2 b pylon thickness | 30 mm | 24 mm | ≤ 25 mm |
| A1-33.1 pylon | lower rear corner 85 mm behind line e | trailing edge 5 mm inside line e | inside |
| 10.10.1 wheel origin, front / rear | Y ≈ 652 / 558 (rim centred) | Y 629.9 / 542.9 | ≤ 635 / 548 |
| R3 (A1-5) | tested the revision C floor | donor floor outside RV-FLOOR-BODY, bib aside: 2e-13 L | < 1 cm³ |
| H0.3 | – | pass: one piece per part; drum–body 32.5 mm, member–member 23.0 mm, body–wheel 140 / 44.7 mm | – |

- **Also fixed while building the whole car:** the D-103 wing's separate tip fill met the loft's ends in
  vertices that coincide at STL precision, so the whole car could not be written. The loft now runs on
  past Y 900 into the plate, and the wing is one surface. R2, R2b and R2c still pass at 12° and 22°.
- **What it changes on the car (inference):**
  - The wheels move inboard by 22.5 mm at the front and 15 mm at the rear. The front tyre's wake moves
    inboard with it, towards the tunnel mouths, which is the study's largest lever, so the floor
    number may move.
  - The mirror is much smaller.
  - The fairings are 3 mm thicker.
  - The pylon is thinner and shorter at the bottom.
- **`d104_track` also changes the front-assembly runs:** the front tyre moves. fa_e00l, as its pre-run
  says, runs with it off. Whether the wing-candidate baseline should carry the new track is open.
- **Not yet done:** the 345-car stage 1 with D-104, and the legality audit rows updated to the new
  status. Both come before the whole-car run.

### Whole-car result: run h05d_wfix (interim), revision D with the wing of D-99/D-100. **Fails the band: CLA 0.78 m²** (measured, 2026-12-08)

| Check | Band | h05d | **h05d_wfix (measured)** | Expected | Result |
|---|---|---|---|---|---|
| Whole-car downforce | | +943 N (SE 16) | **+1165 N** (SE 28; batch means 1082, 1191, 1182, 1205) | +1100 to +1700 N | as expected (low end) |
| CLA | 1.0–6.0 m² | 0.63 | **0.78 m²** | 0.74–1.14 | **fails the band**, as expected |
| CDA | 0.5–2.0 m² | 1.15 | **1.14 m²** (1711 N) | 1.18–1.22 | passes; under the expectation |
| CLA/CDA | 1–5 | 0.55 | **0.68** | 0.6–0.95 | **fails the band**, as expected |
| Front share of downforce | | 53 % (497 / 446 N) | **103 % (1194 N front, −29 N rear)** | 80–97 % | over the expectation: the rear axle carries net lift |
| Tunnel flow, x = 0.45 / 0.60 m | | 7.933 / 7.413 m³/s | 7.371 / 7.025 m³/s (−7.1 % / −5.2 %) | 2–8 % lower | as expected |
| Wake edge behind the front tyre (x = 0.45 m; z 0–4 / 4–8 / 8–12 cm) | | 0.435–0.445 m | 0.425 / 0.415 / 0.415 m (1–3 cm inboard) | 4–10 cm inboard | **under the expectation** |
| Rear-wing inflow, Cp0 over its window | | 0.573 | **0.453** | 0.52–0.60 | **under the expectation** |
| Cells / mesh / solve / memory | | 2.17 M / 5.2 / 120.5 min / 3.5 GB | 2.18 M / 5.6 / 129 min / 3.46 GB | +0–2 % / 5–6 / 115–130 / < 4 GB | as expected |

Forces are the mean over the last 1000 of 2500 iterations (h05d recomputed the same way; its front share reads 53 %
here against 51 % in its own report, from a different averaging window). SE is from 4 batch means of 250.
**Tyre bias, stated beside the measured number (inference, method written before this result):**
- The tyres carry −739 N by part (h05d: −705 N). If 30–45 % of that lift is tyre-model error (W2a's CL
  0.40 against 0.22–0.28), the car's true downforce is higher by **about 220–330 N**, i.e. about 1390–1500 N,
  CLA 0.93–1.00. That is still at or under the band's floor.
- The tyres' 965 N of drag is about 30 % model error by the same reasoning, about 290 N, so the true CDA
  is lower.
- **Floor:** by L-07's reasoning, our late separation biases the floor number low. Only the direction is
  given (low confidence).
- These adjusted figures are not used for any gate or band. The measured numbers above stand.

**Acceptance: met.** The mesh gate passes: 13 highly skewed faces (S3 rejects above 100), max
non-orthogonality 65. All 2500 iterations ran. SE 28 N is under 30 N. The first batch mean (1082 N) is low,
so the last 750 iterations average 1193 N. The run is interim (D-103 / D-104): its wing fails Art. 3.9.1 h–l.

**By part** (`cfd/parts_breakdown.py`, averaged fields, full car, N; the parts sum to the solver's 1165 N and 1711 N):

| Part | h05d | h05d_wfix | Change | Up-facing / down-facing (wfix) |
|---|---|---|---|---|
| Front wing | +880 | **+1473** | +593 | +552 / +922 |
| Floor (donor floor) | +1047 | +1124 | +77 | +539 / +586 (h05d +402 / +646) |
| Tunnel walls and roof (cut) | +179 | +161 | −18 | |
| Rear wing, endplates, pylon | +689 | **+553** | −136 | +107 / +446 |
| Beam wing | +60 | +62 | +2 | |
| Front suspension | −9 | −75 | −66 | |
| Rear suspension | −115 | −147 | −32 | |
| Sidepods | −623 | −683 | −60 | |
| Nose and survival cell | −382 | **−453** | −71 | |
| Airbox and engine cover | −113 | −108 | +5 | |
| Mirrors, helmet, halo, drums, cuts | +33 | −3 | −36 | |
| Tyres | −705 | −739 | −34 | drag 965 |
| **Total** | **+943** | **+1165** | **+222** | drag 1711 |

By region (`cfd/breakdown.py` on the averaged fields): front wing +1590 N (expected +1600 to +1850),
underfloor +1020 N (+1080 to +1200), rear wing +543 N (+580 to +640), upper body −1248 N (−1330 to −1450),
wheels −740 N (−700 to −640). The region "underfloor" is every downward-facing face outside the wing and
wheel boxes, not the floor part.

What it shows (measured unless marked):
- **The wing gained 593 N by part, but the car kept only 222 N of it.** The rest was lost from the rear wing
  (−136 N), the nose and front arms (−137 N), the sidepods (−60 N) and the tyres (−34 N). The floor part
  gained 77 N, but only because more pressure lands on its upper surfaces (+137 N up-facing). Its underside
  lost 60 N.
- **The rear wing is the clearest loss.** Its inflow Cp0 fell from 0.573 to 0.453, most of it inboard of
  Y 0.30 m (0.32–0.39 → 0.22–0.26 at Y 0–0.2 m), behind the bigger wing's centre load. Reading
  (inference): the front wing's wake, now stronger at the centre, reaches the rear wing at its pylon end.
- **Balance:** all of the downforce sits on the front axle, and the rear axle carries 29 N of lift. The car
  is far from the target of about 40 % front (claimed, lessons A10). As the pre-run said, the rear of the
  car (floor and rear wing) is the larger lever before more front-wing load is worth having. That
  includes the 22° nominal question Vishnu set aside for this result.
- **The wake edge moved 1–3 cm inboard, not 4–10.** In the car the edge responds to wing load at about
  1 cm per 200–600 N, against 1 cm per 100 N in the front-assembly runs. The tyre-top separation is
  unchanged (suction minimum −1.13 at θ 279°, recovery 243°; h05d −1.09, 243°). So, as in fa_e00s,
  our tyre does not move its separation with wing load; the Martins mechanism is absent here too.
- **Stated limits:**
  - the wing fails Art. 3.9.1 h–l;
  - the car fails the other clauses in legality-audit.md;
  - one ride height and one flap angle;
  - coarse mesh and steady RANS;
  - tyre model W2a, with the bias above.

### D-103 switched on; stage 1 on all 345 cars (measured, 2026-12-08)

| Cars, revision D, h0 0.32 m, `fw391` on (D-104 off) | Pass | Rejected | R2 / R2b points outside | R2c failures | With a warning |
|---|---|---|---|---|---|
| 280 planned, 32 corners, 32 reserve, nominal | **345** | **0** | 0 / 0 | 0 | 25 (all M1, floor gap 1–3 cells), as before |

11.4 min on 4 workers ([`preflight-stage1.csv`](preflight-stage1.csv), written again; it now also records R2b, R2c
and the R3 value). 88 tests pass. Three tests of D-99 and D-100 now pin the old wing explicitly, because
the default wing is D-103.

- **Open point:** the step 2C wing candidates (`floor_alone.WING_VARIANTS`, w01–w03) change dimensions of
  the old wing. On the D-103 wing, `fw_main_outer` (w02) is not built, and the flap blend replaces the
  outboard flap step. A later wing candidate has to be written for D-103, against fa_e00l.

### Whole-car pre-run: run h05l, the legal baseline (revision D + D-103 + D-104). Written before the run (2026-12-08)

Vishnu (2026-12-08): "run the whole car first, with both revisions on, pre-run written first. That is the
legal baseline. fa_e00l comes after it, and only if front-end candidates resume. Hold further front-wing
candidates: at 103% front share the rear is the lever." And for fa_e00l, when it runs: "yes, include the
D-104 tyre position".

- **The change from h05d_wfix:** the front wing rebuilt to Art. 3.9.1 (D-103), and the whole-car fixes
  (D-104): fairings 3.33:1, the mirror inside its 3.6.4 box, the pylon at 24 mm and inside A1-33.1, and
  the wheels moved inboard by 22.5 mm (front) and 15 mm (rear) for 10.10.1. These are several legality
  fixes in one run, accepted as such: the effects cannot be separated.
- **Command:** `python -m cfd.run_case h05l --revision D --avg 1000 --keep-scratch`. As for h05d and
  h05d_wfix: nominal parameters (flap 22°), coarse mesh (h0 0.32 m), 2500 iterations, fields and forces
  averaged over the last 1000, SE from 4 batch means of 250. `summary.json` now records the geometry
  flags (`fw391`, `d104`, `d104_track`).
- **Legality before the run:** stage 1 on all 345 cars with both revisions on (result below); the
  legality audit rows are updated for D-104 (legality-audit.md: 43 clauses not checked, 14 partly,
  1 fully).
- **No keep rule:** this becomes the reference car. The band (D-30) stays as written.
- **Acceptance:** the mesh gate passes (S1–S6), all 2500 iterations run, and SE stays under 30 N.
- **Measures, as for h05d_wfix:**
  - parts and regions (averaged fields; the region tyre boxes now follow the case's track);
  - front share;
  - `car_inflow` for the floor (tunnel flow and the sideways measure, with the same fixed Y bins as
    before);
  - `flow_probe` for the rear-wing window;
  - `tyre_top`, now on the tyre's own mid-plane, Y 0.7975 m.
  - For the rear list Vishnu asked for, extra planes are sampled on the kept solution, with no solver
    time: x behind the airbox and engine cover, and ahead of the rear wing.

**What I expect against h05d_wfix (inference, low confidence):**

| Quantity | h05d_wfix | Expect h05l | Why |
|---|---|---|---|
| Front wing (region) | +1590 N | +1350 to +1750 N | inboard about the same; outboard lower and flatter, with the flap added Y 650–900 |
| Underfloor (region) | +1020 N | +920 to +1100 N | the front tyre's wake moves 2 cm closer to the tunnel mouths |
| Rear wing (region) | +543 N | +500 to +600 N | pylon slimmer; wing wake much as before |
| Upper body (region) | −1248 N | −1150 to −1300 N | smaller mirrors (−11 N by part), thicker fairings |
| Wheels (region) | −740 N | −700 to −800 N | |
| **Whole-car downforce** | **+1165 N** | **+1000 to +1400 N** | the sum; CLA 0.67–0.93, **fails the band** |
| CDA | 1.14 m² | 1.10–1.18 m² | passes |
| CLA/CDA | 0.68 | 0.6–0.85 | fails |
| Front share | 103 % | 90–105 % | the wing still sits 0.9–1.3 m ahead of the axle |
| Tunnel flow at x = 0.45 m | 7.371 m³/s | 7.0–7.6 m³/s | |
| Wake edge at x = 0.45 m | 0.415–0.425 m | 0.39–0.43 m | the tyre is 2.25 cm further inboard |
| Rear-wing inflow, Cp0 | 0.453 | 0.42–0.50 | |
| Cells / mesh / solve / memory | 2.18 M / 5.6 / 129 min / 3.46 GB | +0–3 % / 5–7 / 120–135 min / < 4 GB | the lofted wing has more surface |

- **Tyre bias:** stated beside the result, by the method written before h05d_wfix.
- **Cost:** about 2.3 h, under 4 GB, $0. **Afterwards:** the ranked rear list (Vishnu, item 3), from this
  result.

**Stage 1 with D-103 and D-104 on (measured, 2026-12-08), before h05l:**

| Cars, revision D, h0 0.32 m, `fw391`, `d104`, `d104_track` on | Pass | Rejected | R2 / R2b outside | R2c failures | R3 floor outside RV-FLOOR-BODY | Warnings |
|---|---|---|---|---|---|---|
| First pass | 344 | 1 (o020: H0.3 body not watertight) | 0 / 0 | 0 | ≤ 2.5e-13 L | 25 (M1) |
| **After the pinch-test fix** | **345** | **0** | 0 / 0 | 0 | ≤ 2.5e-13 L | 25 (M1), as before |

- **o020, found and fixed:** the thicker rear fairing (D-104) met the body at two vertices 7.5e-9 m apart.
  They are distinct at float32, so `_pinches_at_float32` passed them, but trimesh merges them on read-back
  on its 1e-8 m grid, so the H0.3 check found a non-manifold edge.
  - The pinch test now also checks on that grid, so the existing D-60 nudge clears it: o020 builds at
    0.7 mm and passes.
  - The nominal car still builds with no nudge, so h05l's geometry is unchanged by the fix.
- 11.6 min on 4 workers each pass. 88 tests pass.

### Whole-car result: run h05l, the legal baseline (revision D + D-103 + D-104). **Fails the band: CLA 0.86 m²** (measured, 2026-12-09)

| Check | Band | h05d_wfix (interim) | **h05l (measured)** | Expected (pre-run) | Result |
|---|---|---|---|---|---|
| Whole-car downforce | | +1165 N (SE 28) | **+1291 N** (SE 21; batch means 1327, 1252, 1256, 1327) | +1000 to +1400 N | as expected |
| CLA | 1.0–6.0 m² | 0.78 | **0.86 m²** | 0.67–0.93 | **fails the band**, as expected |
| CDA | 0.5–2.0 m² | 1.14 | **1.15 m²** (1720 N) | 1.10–1.18 | passes |
| CLA/CDA | 1–5 | 0.68 | **0.75** | 0.6–0.85 | **fails the band**, as expected |
| Front share of downforce | | 103 % | **105 % (1351 N front, −61 N rear)** | 90–105 % | as expected; the rear axle carries lift |
| Front wing (region) | | +1590 N | **+1667 N** | +1350 to +1750 N | as expected |
| Underfloor (region) | | +1020 N | **+1039 N** | +920 to +1100 N | as expected |
| Rear wing (region) | | +543 N | **+605 N** | +500 to +600 N | just over |
| Upper body (region) | | −1248 N | **−1224 N** | −1150 to −1300 N | as expected |
| Wheels (region) | | −740 N | **−797 N** | −700 to −800 N | as expected |
| Tunnel flow, x = 0.45 m | | 7.371 m³/s | **6.944 m³/s** (h05d 7.933) | 7.0–7.6 m³/s | just under |
| Wake edge behind the front tyre, x = 0.45 m | | 0.415–0.425 m | **0.395 m** at all three heights | 0.39–0.43 m | as expected (same fixed Y bins; the tyre is 22.5 mm further inboard) |
| Rear-wing inflow, Cp0 | | 0.453 | **0.496** (h05d 0.573) | 0.42–0.50 | as expected |
| Cells / mesh / solve / memory | | 2.18 M / 5.6 / 129 min / 3.46 GB | 2.18 M / 5.5 / 124 min (2.98 s per iteration) / 3.17 GB | +0–3 % / 5–7 / 120–135 / < 4 GB | as expected |

**Tyre bias, stated beside the measured number (inference, method written before h05d_wfix):**
- The tyres carry −795 N by part. If 30–45 % of that lift is model error, the true downforce is higher by
  about 240–360 N: about 1530–1650 N, CLA 1.02–1.10. That would sit just inside the band's floor.
- About 290 N of the tyres' 971 N of drag is likely model error, so the true CDA would be about 0.96.
- The floor number is probably understated (L-07; direction only).
- **None of this is used for a gate or the band.** The measured car fails the band.

**Acceptance: met.** The mesh gate passes: 10 highly skewed faces, max non-orthogonality 65.0. All 2500
iterations ran, and SE 21 N is under 30 N. This is the reference car from here on.

**By part** (`cfd/parts_breakdown.py`, averaged fields; each case rebuilt with its own geometry flags):

| Part | h05d | h05d_wfix | **h05l** | h05l up-facing / down-facing |
|---|---|---|---|---|
| Front wing | +880 | +1473 | **+1548** (main plane +1276, flap +271) | +636 / +913 |
| Floor (donor floor) | +1047 | +1124 | **+1152** | +552 / +602 |
| Tunnel walls and roof (cut) | +179 | +161 | +166 | |
| Rear wing, endplates, pylon | +689 | +553 | **+616** | +114 / +501 |
| Beam wing | +60 | +62 | +56 | |
| Front / rear suspension | −9 / −115 | −75 / −147 | −75 / −144 | |
| Sidepods | −623 | −683 | −707 | |
| Nose and survival cell | −382 | −453 | −430 | |
| Airbox and engine cover | −113 | −108 | −110 | |
| Mirrors, helmet, halo, drums, cuts | +33 | −3 | +12 | |
| Tyres | −705 | −739 | **−795** | drag 971 |
| **Total** | **+943** | **+1165** | **+1291** | drag 1720 |

- **Against h05d_wfix (+126 N):**
  - the legal wing makes 75 N more by part;
  - the rear wing gains 63 N (inflow Cp0 0.453 → 0.496 and a slimmer pylon);
  - the floor gains 28 N;
  - the tyres lose 56 N (moved inboard);
  - the sidepods lose 24 N.
- The wing split, main plane against flap, is found by the nearest of the two lofted elements to each face.
  The by-part total is unchanged.

Floor by X (`parts_breakdown --by-x`, the floor part's faces, N; the rear axle is at x = 3.6 m):

| x (m) | 0.5–1.0 | 1.0–1.5 | 1.5–2.0 | 2.0–2.5 | 2.5–3.0 | 3.0–3.5 | 3.5–4.0 | Front half (x < 1.8) | Rear half |
|---|---|---|---|---|---|---|---|---|---|
| h05d | 32 | 197 | 230 | 194 | 193 | 216 | −2 | 366 | 679 |
| h05d_wfix | 16 | 223 | 256 | 228 | 219 | 204 | −8 | 390 | 734 |
| **h05l** | 61 | 286 | 266 | 213 | 187 | 170 | **−18** | **508** | **644** |

Rear planes (`cfd/rear_planes.py`, new): total-pressure deficit, ∫(1 − Cp0) dA over cells with Cp0 < 0.98,
half car, in m². The picture is [figures/body/h05l_rear_planes.png](figures/body/h05l_rear_planes.png).

| Plane | h05d | h05d_wfix | h05l | Where the deficit sits in the rear wing's band (Z 0.80–0.95 m), by Y 0–0.1 / 0.1–0.2 / 0.2–0.3 / 0.3–0.48 (h05l) |
|---|---|---|---|---|
| x = 2.2 m (behind the airbox inlet, cockpit, halo) | 0.113 | 0.136 | 0.136 | 0 / 0.0047 / 0.0095 / 0.0093 |
| x = 2.8 m (engine cover) | 0.157 | 0.191 | 0.186 | 0.0107 / 0.0126 / 0.0093 / 0.0095 |
| x = 3.3 m (engine cover tail) | 0.160 | 0.192 | 0.189 | 0.0117 / 0.0139 / 0.0067 / 0.0093 |
| x = 3.69 m (50 mm ahead of the rear wing) | 0.195 | 0.232 | 0.231 | 0.0119 / 0.0117 / 0.0077 / 0.0085 |

- **The centre of the wing's window, Y 0–0.2 m, is fed by the airbox and engine cover (measured).** At
  x = 2.2 m the band has no deficit inboard of Y 0.1, where the body still fills it. By x = 2.8 m, behind the
  airbox top and down the engine cover, it holds 0.023 m², which is most of what reaches the wing there.
  Cp0 in the window's centre is 0.28–0.33, against 0.55–0.69 at Y 0.2–0.48.
- **The outer part of the window, Y 0.2–0.48 m, already carries its deficit at x = 2.2 m.** That comes from
  the cockpit, halo, helmet, mirrors and sidepod shoulders.
- **The front wing's load adds to the deficit upstream of the engine cover** (+21 % at x = 2.2 m from h05d
  to h05l, at Y 0.2–0.75). The window's Cp0 fell from 0.573 to 0.496 as the wing went from 880 to 1548 N.
- Coarse mesh, 25 mm cells away from the body: the deficits are good to their first figure.

### Ranked list for the rear (Vishnu, 2026-12-08), from h05l

Ranked by how much each is expected to move the balance towards the rear without losing total downforce.
Effects are inference unless marked. The rear axle now carries −61 N. The target of about 40 % front is
claimed (lessons A10).

| Rank | Item | Regulation | Measured now (h05l) | Expected effect (inference) | Confidence | To measure |
|---|---|---|---|---|---|---|
| 1 | **The floor's rear half: the diffuser and its exit** | Art. 3.5.1 (Floor Body in RV-FLOOR-BODY; e–h section and curvature rules), 3.5.2 fences and 3.5.3 floor edge wing (none on the donor floor), with 3.10.3 the beam wing above the exit | Rear half 644 N, down 35 N on h05d while the front half rose 142 N. **The last 0.5 m before the exit (x 3.5–4.0) carries −18 N.** The beam wing makes 56 N. Tunnel flow at x = 0.45 m is 12 % under h05d's. | If the last 0.5 m carried what x 3.0–3.5 does (170 N), **+150 to +250 N, nearly all on the rear axle**, with little drag. Total and balance both improve. | low to medium: why the exit carries nothing is not yet measured (separation or too little expansion) | a centreline and an exit plane on h05l's kept solution (no solver), then one whole-car run per change (about 2.2 h, $0) |
| 2 | **A lower nominal front flap** | Art. 3.9.1 and RV-FW-PROFILES (A1-24.1); range 12–22° (D-102) | Wing 1548 N: main plane 1276 N, flap 271 N. Measured slopes per N of wing load: h05d → h05d_wfix, front axle +1.18 N, rear axle −0.80 N, car +0.37 N; h05d_nofw → h05d, +1.16, −0.37, +0.79. | At 12°, the wing loses an estimated 300–700 N by part. Total about **1000–1180 N (−110 to −290 N)**, **front share about 50–85 %**, rear axle +240 to +560 N. At 17°, about half that. **The surest balance fix, but it costs total downforce.** | medium on direction; low on size (no run anywhere at a flap other than 22°) | one whole-car run at the chosen flap (about 2.2 h, $0) |
| 3 | **The air reaching the rear wing** (airbox and engine cover wake) | Art. 3.7.3 (Engine Cover in RV-RBW-EC), 3.7.4 (shape: tangent continuity; convex ≥ 75 mm, concave ≥ 50 mm outboard of Y 25), the roll structure and airbox inlet (part of RV-RBW-EC); on the wing itself, 3.10.1 (RV-RW-PROFILES; 3.10.1 d allows a Gurney up to 20 mm, not modelled) | Window Cp0 0.496; **the centre (Y 0–0.2) 0.28–0.33**, fed by the airbox and engine cover. Rear wing 616 N, 73 N under h05d's at Cp0 0.573. | If the centre third rose to about 0.55, the window mean would gain about 0.1 and **the rear wing about +100 to +130 N** (scaling with dynamic pressure), on the rear axle. The engine-cover rules allow only gradual shapes, and the halo and helmet are fixed. | low: no shape has been tried; the gain scales with how far the wake can be thinned | a reshaped engine cover needs new geometry and one run. A rear-wing Gurney (Art. 3.10.1 d) or a higher rear flap (dataset range 20–50°, D-23) acts on the wing directly. |

- **Why the floor comes first:** it is the only item expected to raise total downforce and move the balance
  rearward at once, and it sits at the rear axle. The flap is the surest balance fix but subtracts.
- **Combined (inference):** a lower flap plus a working diffuser exit would put the car near 1100–1400 N at
  50–70 % front. The two act through each other: less wing wash means more tunnel flow (h05d against
  h05d_wfix and h05l).
- **For Vishnu's flap decision:**
  - the slope numbers above are measured;
  - the wing's loss at a lower flap is not;
  - one run at the chosen flap would measure it.

### The car the batch builds, and the base car accepted as it is (2026-12-22, no CFD run)

- **Every default path now builds revision D.** `dims.SHAPE_REVISION` was still "C", so the batch and the mesh
  study would both have built the revision C car. It is now "D", with `fw391`, `d104` and `d104_track` on,
  as run h05l had them. This closes the open point of the D-102 section (2026-12-08). Finished cases are
  still read as the car they were built as. A mesh-study file made for another car is set aside, not reused.
- **The base car is accepted although it misses the band (labeled default, Vishnu can change it).** h05l measured
  CLA 0.86 m² (band 1.0–6.0) and CLA/CDA 0.75 (band 1–5). Reason: this case tests the method against this
  car's own CFD, not against a real car.
  - The band (D-30) stays as written, and every case still records its true result.
  - The acceptance is in [`base-car-exception.json`](base-car-exception.json). With it, the batch's first-case
    pause ignores those two checks and no others, for this car only.
  - To switch it off, for example to fix the rear first, set `"active"` to `false` in that file.
- **The first-case pause may still trip, on convergence (inference).** The solver's own convergence checks (D-45)
  failed on h05d, whose downforce moved 18 % from one iteration to the next. h05l's result for them is not
  recorded here. The exception does not cover them.

### A second free-stream speed (2026-12-22, no CFD run)

`run_case --speed` sets the free stream for one case (default 50 m/s, D-41). The inlet, the ground, the
wheels' rotation, the inlet turbulence and the dynamic pressure behind CLA and CDA all follow it; the mesh
does not. Every case records its speed, and the reading scripts use it. The batch refuses to mix speeds.

- **The hidden-variable region runs at 25 m/s (labeled default, Vishnu can change it).** Half the training speed, a
  slow corner. Body y+ was 188–219 on average at 50 m/s, so about 100–120 at 25 m/s (inference), inside the
  wall functions' 30–300.
- **Expected effect on downforce area: small, about 0.01–0.05 m² (inference, low confidence).** In a steady
  incompressible run at the same shape, the coefficients depend on speed only through the Reynolds number,
  here halved. Skin friction coefficients rise by about 11–15 % (flat-plate scaling, Re to the −0.15 to −0.2).
  Downforce is mostly pressure, which moves less. That is under the 0.10 m² limit, and near what one pair of
  runs can resolve (about 0.02 m², from h05l's standard error of 21 N per run).

### Convergence: h05l run to 5000 iterations, and the average rule D-105 (2026-12-25)

**h05l failed D-45's convergence checks.** The h05l section above did not say so. Over its last 500 iterations its
downforce scatter was 9.3 %, its drift 5.5 % and its final p residual 0.0113. So did every other whole-car run.

**A longer run does not fix it (measured).** h05l was continued from iteration 2500 to 5000 in a copy, nothing else
changed. Over the last 500: scatter 13.3 %, drift 9.4 %, p residual 0.0122. The scatter of successive
500-iteration windows from 1001 on was 10, 8, 9, 9, 11, 10, 8 and 13 %, with no downward trend.

**The average does hold (measured).** SE from block means of 250 iterations:

| Window | Downforce | SE | Drag |
|---|---|---|---|
| 1001–2500 | 1271 N, 0.847 m² | 0.012 m² | 1720 N |
| 2501–5000 | 1306 N, 0.871 m² | 0.016 m² | 1717 N |
| 1001–5000 | 1293 N, 0.862 m² | 0.011 m² | 1718 N |

The first two differ by 35 N; the 95 % error bar of that difference is 63 N.

**Rule D-105 replaces the force part of D-45.** It was fixed before the long run was read, apart from the cap and the
exact form of the trend test, which came after. On the finished whole-car runs at 2500 iterations:

| Run | Downforce SE, m² | Halves differ by / allowed, N | D-105 |
|---|---|---|---|
| h05a | 0.016 | −45 / 139 | pass |
| h05b | 0.013 | +29 / 111 | pass |
| h05c | 0.015 | −2 / 139 | pass |
| h05d | 0.011 | +5 / 105 | pass |
| h05d_nofw | 0.024 | +27 / 222 | runs on (SE) |
| h05d_wfix | 0.014 | +59 / 102 | pass |
| h05e | 0.013 | −10 / 118 | pass |
| h05f | 0.014 | +82 / 52 | runs on (trend) |
| h05l | 0.012 | +15 / 111 | pass |

Drag passes on all nine (SE at most 0.004 m²).

- **Cost (estimate, from simulated histories):** with h05l's block scatter about a third of the cases run on, to 2750
  iterations on average over all cases. With the scatter of h05d_nofw, the noisiest, about two thirds do, to 3350.
  A case that goes all the way to 9000 adds about 5.8 h. Cases at the edges of the plan may swing more: not assessed.
- **Another published car behaves alike (measured from L-15's logs).** Its downforce swings by 16–18 % and its p
  residual stays level from iteration 1000 to 9000, at 0.008.
- **The p residual check is unchanged** (final value below 0.01). Every whole-car run so far misses it, so the
  batch's first case will most likely still pause there.
- **The saved surface and plane fields are still the last iteration's snapshot,** not an average.
