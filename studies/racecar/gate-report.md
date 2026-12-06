# Work package H: gate report

Answers to gates H0.1 to H0.7 of [the work package H spec](../../docs/work-package-h-race-car.md).
Every number carries one label: **measured** (we ran it and read the result), **claimed**
(someone else says so; we have not checked) or **not assessed**.

**Status, 2026-12-06 (updated):** H0.1–H0.3 pass. H0.5 failed on the original shape
(CLA 0.58 m² against a floor of 1.0), on revision A (mesh only, CLA 0.47) and on revision B
(new shape, CLA 0.21). Revision B's flow planes showed why the floor was weak in all three:
the skirt closed each tunnel's mouth, a script error. Revision C opens them and is running.
Shape revisions continue until the nominal car passes the band as written; the shape freezes
before the batch. H0.6, H0.7 and the batch have not run. No variant runs before the nominal
car passes H0.5.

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
| Front wing flap angle (°) | 12 – 32 | – |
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
surface, [`cfd/breakdown.py`](cfd/breakdown.py); its totals, 949 N downforce and 1393 N drag at
the last iteration, agree with the solver's own force output within the swing):

| Region | Downforce (N) | Drag (N) |
|---|---|---|
| Front wing | +1283 | 145 |
| Rear wing | +993 | 200 |
| Underfloor (faces seen from below) | +919 | 151 |
| Upper body (faces seen from above or the side) | **−1450** | 84 |
| Four wheels | −797 | 813 |
| Total | +949 | 1393 |

By eye (pictures below):

- **Working as expected:** downforce points down; the front wing's underside is in strong
  suction; there is a wake behind each wheel; the wheels' lift and drag (CL ≈ 0.46,
  CD ≈ 0.47 on their frontal area) are of the size published for rotating wheels on the
  ground (**claimed**: Fackrell and Harvey, 1975; not checked by us).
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

Where the forces come from (`cfd/breakdown.py`, last iteration, full car, downforce positive):

| Region | H0.4 downforce (N) | Revision A downforce (N) | Revision A drag (N) |
|---|---|---|---|
| Front wing | +1283 | +1273 | 144 |
| Rear wing | +993 | +979 | 201 |
| Underfloor | +919 | **+542** | 201 |
| Upper body | −1450 | −1410 | 31 |
| Four wheels | −797 | −830 | 820 |
| Total | +949 | +556 | 1397 |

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

Where the forces come from (`cfd/breakdown.py`, last iteration, full car):

| Region | Revision A downforce (N) | Revision B downforce (N) | Revision B drag (N) |
|---|---|---|---|
| Front wing | +1273 | +953 | 103 |
| Rear wing | +979 | +611 | 141 |
| Underfloor | +542 | **+1297** | 366 |
| Upper body | −1410 | **−1897** | 88 |
| Four wheels | −830 | −658 | 933 |
| Total | +556 | +305 | 1631 |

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

### Revision C: open the tunnel mouths (running)

One change, so that its effect can be read on its own: the skirt is built along the side edge
only, from XF = 960 mm (the end of the leading-edge sweep), and each tunnel's mouth is open
across the swept leading edge (sources.md D-66). Material is only removed from the floor.
Probes along the tunnels now hit only the fences. The nominal car passes gate H0.3.
Everything else from revision B stays, including the drums and suspension.
