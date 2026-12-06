# Work package H: gate report

Answers to gates H0.1 to H0.7 of [the work package H spec](../../docs/work-package-h-race-car.md).
Every number carries one label: **measured** (we ran it and read the result), **claimed**
(someone else says so; we have not checked) or **not assessed**.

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
- **One core is already busy.** `fileproviderd` (the macOS file-provider daemon, used by
  cloud-drive sync) was using about 1.2 cores continuously, and had been for 53 days. We did
  not touch it. The CFD therefore runs on 6 processes, not 8.
- **Disk is tight.** 37 GiB free with a 15 GiB floor leaves about 22 GiB for runs and the
  dataset. The batch runner checks free space before every case and pauses below 15 GiB.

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
