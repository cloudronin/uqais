<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The CFD setup against published work (setup check, 2026-12-26)

Written before the batch, in place of an outside expert's read of the base car case (Vishnu,
2026-12-26: no time for an outside read before the batch; look at what other people use instead).
Each setup choice in [`cfd/case.py`](cfd/case.py) is set beside what published open-wheel and race
car CFD does. A comparison only: no setting, code or case file was changed for it.

**How far to trust it.** The papers were read through an automatic summary tool, not in full (see
"How this was read"). Every paper line below is **claimed**: check the paper before quoting a number.

## The answer

**Recommendation: change nothing before the batch.** No published source gives a change that fits the Mac mini and is backed by more than split evidence. This is the check's recommendation; the batch's settings stay Vishnu's decision.

Two choices are far from what published open-wheel work does, and both can move car-to-car differences, not only levels: the mesh size and the missing wall layers. Neither can be fixed inside the mini's memory. They are limits to state with the results, not settings to flip.

One choice has split evidence: the turbulence model. Most published work uses the same model as this setup. One strong source on a full F1 car found it 20 % low on downforce.

Everything else matches published practice or differs only in ways that move levels.

## How this was read

- **This repository:** read directly at main `34e9bee`: [`cfd/case.py`](cfd/case.py), [`cfd/run_case.py`](cfd/run_case.py), [`batch.py`](batch.py), [`sources.md`](sources.md), [`lessons-checklist.md`](lessons-checklist.md), [`gate-report.md`](gate-report.md), [`openfoam-lines.md`](openfoam-lines.md). Line numbers are those of that commit; in the table `case.py`, `run_case.py` and `speed.py` are the files in `cfd/`.
- **The papers:** every paper was read through a fetch tool that reads the page and answers questions with short quotes. No page was seen in full. Pages longer than 100,000 characters were read only up to there. Treat each paper line as "the source says, as summarised". The sources are rows L-S1 to L-S12 of [`sources.md`](sources.md); no copy is kept here.
- **Cleanroom:** text and stated numbers only. No geometry, mesh or image of anyone's was opened or described. Two sources (L-S1, L-S2) ran on the PERRINN car; only their method text and force totals are used, as row L-B3 already does. From the L-15 case only what row L-15 records is used; nothing from its mesh or boundary files.
- **The mesh study and pilot numbers** (rows 1 and 14) were measured on the Mac mini on 2026-12-25 and 26. They are quoted as that session reported them; its run reports are not in this repository yet and were not re-read for this check.

## The table, highest rerun risk first

"Trends" means car-to-car differences, which is what the surrogate's reference needs. "Levels" means the absolute force.

| # | Setup choice | What this setup does | What published work does | Match? | Trends or levels? |
|---|---|---|---|---|---|
| 1 | **Mesh size** | Half car, about 3.8 M cells at the 0.25 m base size. Surface cells 7.8 and 3.9 mm on the body and wings, 15.6 and 7.8 mm on the wheels, 2.0 mm near the thin parts (`case.py` 49, 70-71, 89-90). Wing and floor boxes 15.6 mm, floor gap and contact patches 7.8 mm (`case.py` 56-69) | Formula Student car, mesh study: downforce area 3.81 at 10 M cells, 4.72 at 34 M, 5.10 at 98 M, 5.21 at 124 M, 5.20 at 163 M; "at least" the 124 M level needed [Kirchberger]. Formula Student car at 6.7, 14 and 31 M: change not monotonic, large uncertainty, author says trend conclusions still hold at 14 M [Carreira]. DrivAerNet++: 12 M per half car; its 6 M mesh was 8.2 % off in drag against a reference CFD [DrivAerNet++]. F1 cars: 19.2 M [Guerrero], 90 M [Ravelli], about 38 M (L-15, claimed by its record). Same Formula Student car on two meshes: downforce area 4.84 against 2.17, unexplained [Dell'Anna] | **Differs.** 2 to 40 times fewer cells than the published open-wheel cars read | **Can change trends.** The mesh pairs show it: from 0.32 to 0.25 m the base car gained 410 N, c215 gained 223 N and c099 gained 45 N. So c215 minus base went from +230 N to +42 N, and c099 minus base from +29 N to -336 N. Nothing published or run says the same will not happen again below 0.25 m |
| 2 | **Wall treatment** | Wall functions on every wall, no wall layers on the car (`case.py` 77, 83, 216, 497-509). Measured at 0.32 m: body y+ mean 188 to 219, ground mean 779 to 904, tyre middle 90 % between 62 and 906 (`gate-report.md` 409, 503, 538, 1584). Ground layers were tried and failed the mesh gate (`sources.md` D-44) | With wall functions: first cell 0.6 mm, y+ about 40 [Ravelli]; y+ about 40 [Guerrero]; best results at y+ 30 to 40 on a 2D wing section in ground effect, and the finest wall-function mesh was not the best [Genua]; 5 layers [DrivAerNet++]; 7 layers, first 0.75 mm [DrivAerML]. With the wall resolved, y+ about 1: 16 layers on the flap [Kirchberger]; 20 layers on the wing [Martins]; 9 layers on the car [Dell'Anna]; 16 layers [Misar]; also [Carreira], [Santos], [Cravero]. | **Differs** from every source read. Body y+ at 0.32 m is about 5 times the published wall-function value; no figure for 0.25 m was read | **Can change trends** for the flap angles and the diffuser height, where the answer depends on where the flow separates. No source measures how much. The both-lines result shows the size of the lever: swapping only the wall formula moved base-car downforce from 1506 N to 1329 N (openfoam.org line, 0.32 m; [`openfoam-lines.md`](openfoam-lines.md)). The known-answer body passed with this wall treatment (3 % on downforce, right trend with height), but that body has no wings and no separated flow (`gate-report.md` 683-770) |
| 3 | **Turbulence model** | k-omega SST (`case.py` 463) | Same model: [Guerrero], [DrivAerNet++], L-15 (claimed by its record), [Cravero], [Kirchberger], [Carreira], [Santos], [Borgialli], [Misar]. Against it: on a full F1 car SST "predicted a premature separation" on the wings and diffuser, downforce about 20 % low and drag about 11 % low; Spalart-Allmaras was chosen. On a single wing the two models were "essentially equivalent" in six of eight cases and gave the same trend with ride height [Ravelli]. Spalart-Allmaras also "most accurate and robust" on a wing in ground effect [Genua]. The opposite on the same F1 car: SST gave "better results" than Spalart-Allmaras [Guerrero]. NASCAR: model differences in the wake "did not translate" into force differences [Fu] | **Matches** most. Evidence is split | **Levels, mostly.** Could touch trends at the highest flap angles. Not a source-backed change: two papers on the same car disagree |
| 4 | **Solver type** | Segregated simpleFoam, SIMPLEC (`case.py` 337-341, 359) | Segregated: [DrivAerNet++], [Guerrero], the STAR-CCM+ theses. Coupled: [Ravelli], who found on a diffuser body that the segregated error grew at low ride height (downforce error 14.1 % against 1.0 % at the lowest height) | **Matches** most | **Levels**, possibly worse at the lowest ride heights. The known-answer body, run segregated, was 3 % off and got the height trend right |
| 5 | **Wheels** | Rotating wall on the tyres, speed matched to the ground (`case.py` 477; D-46) | Rotating wall: [DrivAerNet++], [Martins], [Cravero], [Carreira], [Misar], [Borgialli]. Reference-frame zones: [Guerrero]. Not rotating: [DrivAerML] | **Matches** | Levels. The contact patch was settled earlier ([`wheel-layer.md`](wheel-layer.md)) and is not reopened here |
| 6 | **Domain** | About 3 car lengths ahead, 5 behind, 9 m half width, 8 m high (`case.py` 47; D-43). Blockage about 1 % (my arithmetic from D-43) | Ahead and behind, in car lengths: 1.5 and 4.5, blockage at most 1.5 % [Martins]; 5 and 9, under 1 % [Borgialli]; 3 and 13 [Santos]; 3 and 10 [Carreira]; 4 and 10 [Genua]; 10 and 40 [Misar]. Blockage 2.1 % [Kirchberger]. Domain size mattered little on a NASCAR car [Misar] | **Matches** ahead and on blockage. Behind is at the short end | Levels only |
| 7 | **Run length and averaging** | 2500 iterations, mean from 1001, run on to 9000 on a miss (D-105) | 1700 with the last 500 averaged, later 1000 with the last 250 [Carreira]; about 1800, and a 10,000 check moved drag area 3.9 % [Kirchberger]; 7000 with the last 1000 [DrivAerNet++]; 10,000 with the last 4000 [Misar]; 9000 (L-15, its log) | **Matches** (inside the range) | Levels. See D-105 |
| 8 | **Schemes** | Second order for velocity (linearUpwindV), first order for turbulence, limited gradients (`case.py` 307-328) | The same velocity scheme by name [DrivAerNet++]; second order [Ravelli], [Cravero], [Kirchberger]; first order for the first 800 iterations, then second [Guerrero] | **Matches** | Levels |
| 9 | **Inlet turbulence** | 0.5 %, length 0.1 m (`case.py` 45-46; D-42) | 0.15 % [Ravelli]; 0.2 to 0.3 % [Genua]; 0.1 % [Borgialli]; 0.2 % on a wheel, 5 % on a wing [Cravero]; 1.0 % [Misar] | **Matches** (inside 0.1 to 1 %) | Levels |
| 10 | **Half car** | Symmetry plane at the centre (`case.py` 186) | Half car in every open-wheel source read: [Ravelli], [Guerrero], [DrivAerNet++], [Borgialli], [Dell'Anna], [Santos], [Carreira], [Kirchberger], [Cravero] | **Matches** | Neither |
| 11 | **Ground** | Wall moving at the free-stream speed (`case.py` 483; D-46) | Same in every race car source read. Static ground only in [DrivAerML] | **Matches** | Neither |
| 12 | **Speed** | 50 m/s (`speed.py` 14; D-41) | 50 m/s [Ravelli], [Guerrero], [Martins] | **Matches** | Neither |
| 13 | **Plausibility bands** | Downforce area 1.0 to 6.0 m2, drag area 0.5 to 2.0 m2, ratio 1 to 5 (`run_case.py` 41-46; D-30) | F1: drag area 1.16, downforce area 3.35, ratio 2.9 [Ravelli]. Formula Student: 5.2 and 1.7 [Kirchberger]; 4.84 and 1.47 [Dell'Anna]; downforce area 3.3 to 3.4 [Carreira] | **Matches.** Every published car read sits inside the bands. Our cars sit at or under the low end ([`base-car-exception.json`](base-car-exception.json)) | No rerun risk: a band miss is only marked. A case is left out of training only when its average misses its rule (`batch.py` 113-118) |
| 14 | **Solver settings** | Pressure tolerance 0.05, relaxation 0.9, 0.7, 0.6 (`case.py` 330-349) | The stock OpenFOAM motorbike tutorial's settings and the L-15 case's solver settings, set beside ours on 2026-12-25 | Differs a little | Settled by a run: the base car with the L-15 case's solver settings gave the same mean within its error bar (Mac mini, 2026-12-26, as reported) |

## What the check would change before the batch, and why

**Nothing.**

- **Mesh size (row 1):** this is the real rerun risk. Published work cannot clear the 0.25 m mesh, and the mesh pairs show the car-to-car gaps still moved by 190 to 365 N between 0.32 and 0.25 m. But the next level, 0.20 m, is estimated at 7.8 GB against the mesh gate's 6.5 GB, so it does not fit the mini. No change is available there.
- **Wall layers (row 2):** every published wall-function car has layers and y+ near 40. But ground layers already failed the mesh gate twice (D-44), and layers on the whole car have never been tried. A first try the night before a 47-day unattended batch is not a change to recommend.
- **Turbulence model (row 3):** no switch recommended. The one source that favours Spalart-Allmaras is contradicted by another paper on the same car, and nine sources use SST.
- **Under the rule of D-105** (Vishnu, 2026-12-25: the CFD serves as the surrogate's reference, not as a claim about a real car), none of rows 1 to 4 forces a rerun. They become rerun reasons only if the batch later has to stand as mesh-independent or as true to a real car.

What rows 1 to 3 do call for is plain words beside the results: coarse mesh, wall functions without layers, SST.

## What no source was found for

- **Whether car-to-car trends hold at about 4 M cells.** The only statement is Carreira's, at 14 M, and it is the author's claim.
- **A y+ limit for wings run without layers.** The 30 to 300 of [`lessons-checklist.md`](lessons-checklist.md) B3 comes from Lanfrit's guide, which could not be opened. Genua's 30 to 40 window is for a 2D wing.
- **How many cells the gap between floor and ground needs.**
- **The effect of 5 car lengths behind against 9 to 13** on an open-wheel car.
- **The band limits themselves.** D-30 cites Katz 2006, which was not opened.

## Not read

- Granados-Ortiz et al. 2023 (publisher page would not load; row L-14 has it).
- Lanfrit's Fluent guide (no copy found).
- Guerrero and Castilla's tables and domain figure (images).
- DrivAerNet++'s domain size (not stated in the text read).
- The last part of any page over 100,000 characters.
- AhmedML and WindsorML: no wheels and scale-resolving, so not compared here.

## Sources

Full references and what was read of each: [`sources.md`](sources.md), "Literature for the setup check".

| Tag | Row |
|---|---|
| [Ravelli] | L-S1 (thesis; the paper is L-B3) |
| [Guerrero] | L-S2 |
| [DrivAerNet++] | L-S3 |
| [DrivAerML] | L-S4 |
| [Genua] | L-S5 |
| [Kirchberger] | L-S6 |
| [Carreira] | L-S7 |
| [Santos] | L-S8 |
| [Borgialli] | L-S9 |
| [Dell'Anna] | L-S10 |
| [Misar] | L-S11 |
| [Fu] | L-S12 |
| [Martins] | L-07 |
| [Cravero] | L-W8 |
