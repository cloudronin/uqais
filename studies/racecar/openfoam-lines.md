<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The race car case on both OpenFOAM lines (D-106)

Vishnu's instructions of 2026-12-25: "we need to ensure it runs on both then", and "we should
support both lines , the minimum versions of each line we support needs to be determined at
build/test time". The race car case runs on OpenFOAM v2606 (openfoam.com, the OpenCFD line). The
other line is OpenFOAM Foundation (openfoam.org). The two split years ago and no longer read the same
files.

**No version is fixed here.** The code names lines, not versions. Every run records the version it
used (`summary.json`: `openfoam_version`, read from the logs). `python -m cfd.line_check --line <line>`
runs one short case on whatever is installed and writes a yes or no per stage beside that version.
The supported versions of a line are the ones that check has passed on.

This page lists what differs **for this exact case**, what the code does about it, and what is still
open. Labels: **measured** (our run), **read** (read in that line's own source or tutorial files),
**claimed** (a documentation page says so), **not run**, **not checked**.

## State

- `cfd/case.py` writes the case for either line: `write_case(..., line="opencfd")` (the default) or
  `line="foundation"`. `python -m cfd.run_case <id> --line foundation` runs it. `FOUNDATION_BASHRC`
  names the `etc/bashrc` of the version to run; unset, the caller's own environment is used.
- The foundation case was written against version 12. Its words were then read in the sources of
  versions 13 and 14 (table below, last section).
- The v2606 case files are byte for byte what `main` (e429415) wrote. Checked for four cases (with
  and without field averaging, at 50 and 25 m/s) by writing each with both versions of the writer.
  Since D-107 a case with field averaging differs from that by one word (`restartOnRestart false`).
- **Measured, 2026-12-25: the case runs on OpenFOAM 12** (build 12-0b487fc98b88, compiled from the
  Foundation's source on a 4-core Linux cloud machine, system Open MPI and scotch). `cfd.line_check`,
  the nominal car, background cell 0.64 m, 4 processes, 20 iterations: every stage yes. 483,524 cells;
  mesh 96 s; 20 iterations 17 s; peak memory 1.47 GB. The mesher finished "without any errors";
  checkMesh marked 13 highly skew faces (max skewness 5.8) and passed the rest.
- What that first run changed: version 12's mesher **stops** on `body.stl { type triSurfaceMesh; name
  body; }` ("keyword file is undefined"), so the case now writes `body { type triSurfaceMesh; file
  "body.stl"; }`. Reading its source had said the older form was accepted; the run said otherwise.
- **Measured at the real coarse mesh (0.32 m), same machine, version 12:** the mesher built 2,178,390
  cells in 486 s, peak memory 4.1 GB; the v2606 runs on the Mac mini have about 2.18 million. Five
  regions: four **single cells joined to nothing**, so the mesh gate rejected the case (S2), as it
  should. `Allrun` for this line now runs `splitMeshRegions` after the mesher to keep only the
  joined cells; the second mesh (2,178,426 cells, one region, 8 highly skew faces, non-orthogonality
  65.0) passed the gate. The two meshes differ by a few dozen cells: on 4 processes this mesher does
  not repeat itself exactly. Solver pace there: 3.5 s per iteration on 4 processes.
- Seen in that run, to compare with a v2606 log: `surfaceFeatures` found 9320 feature edges on the body
  and **none** on either wheel at the 150 degree angle. Version 12 also writes one row of forces
  before the first iteration; the reader drops it.
- Not run: versions 13 and 14, and v2606 with this branch (its case files are unchanged).

## The base car on both lines (measured, 2026-12-25)

Same car (revision D, the nominal parameters), same mesh size (0.32 m), 2500 iterations, 50 m/s, the
average over iterations 1001 to 2500 with its standard error (D-105). Full car.

| | v2606 (h05l, Mac mini, 6 processes; gate report) | Version 12 (cloud machine, 4 processes) | Difference |
|---|---|---|---|
| Cells | about 2.18 million | 2,178,426 | |
| Drag | 1720 N (SE at most 0.004 m²) | 1722 N, 1.148 m² (SE 0.002 m²) | 2 N, 0.1 %: inside the error bars |
| Downforce | 1271 N, 0.847 m² (SE 0.012 m²) | 1506 N, 1.004 m² (SE 0.013 m²) | 235 N, 0.157 m², 18 %: about nine times the error bar of the difference (0.018 m²) |
| D-105 | passes | drag passes; downforce misses the trend check (halves differ by 77 N, 64 N allowed), so the batch would run it on | |
| Final p residual | 0.0113 | 0.0107 | both above 0.01 |
| Time | 2.0 to 2.25 h (the mini session's figure) | mesh 449 s, solve 9622 s (2.7 h), peak memory 4.7 GB | |

Version 12, by part: body drag 781 N and downforce 2279 N; wheels drag 941 N and lift 773 N; 97 % of
the downforce on the front axle. The run's `summary.json` and force history are kept beside this
branch's patch (not in the repository).

**What this shows.** Drag, the first output of the FlowLearn plan, agrees between the lines on this car.
Downforce does not: the same words give a different number on the two codes. A reference made on one
line cannot stand for the other on downforce; each line needs its own reference runs (Vishnu,
2026-12-25: "reference runs on each line separately and clears separately").

**What it did not show: why.** That is the next section.

## Why downforce differs between the lines (measured, 2026-12-26)

**Most of the gap is the wall model.** The two lines' `omegaWallFunction` set the turbulence production
in the cell next to a wall by different formulas (row 10). Version 12 was run again with v2606's two
formulas in place of its own and nothing else changed: the same mesh files, 4 processes, machine, start
field and 2500 iterations.

| Average over 1001 to 2500 | v2606 (h05l, gate report) | Version 12 as it is | Version 12 with v2606's wall formulas |
|---|---|---|---|
| Downforce | 1271 N (SE 18 N) | 1506 N (SE 20 N) | **1329 N** (SE 14 N) |
| Drag | 1720 N | 1722 N (SE 3 N) | 1706 N (SE 5 N) |
| Downforce, front / rear axle | 1351 / −61 N (last 1000 iterations) | 1464 / +42 N | 1390 / −61 N |
| Body downforce, last 1000 | 2086 N (1291 less the tyres' −795) | 2304 N | 2128 N |
| Tyre lift, last 1000 | 795 N | 774 N | 791 N |
| Final p residual | 0.0113 | 0.0107 | 0.0113 |
| D-105 | passes | downforce misses the trend check | passes |

- **The wall formulas account for 177 N of the 235 N, three quarters of the gap.** They take 74 N off the
  front axle and 103 N off the rear; 157 N of it is on the body and 20 N on the tyres.
- **58 N is left** (4.6 % of v2606's figure). The 95 % error bar of that difference is about 51 N (SE 14 and
  18 N, six blocks each; v2606's SE is the gate report's), so what is left is about the size of its own
  error bar. It is not told apart: the mesher, the number of processes (4 against 6) and the machine all
  still differ.
- **Run length does not explain the gap.** All three figures are the same window. v2606's own later
  window (2501 to 5000) gives 1306 N, 35 N more (gate report).
- **The difference, read in both sources.** With u* = Cmu^0.25 sqrt(k) and y the wall cell's distance:
  - v2606, default `blending binomial; n 2;`: omega = sqrt(omegaVis² + omegaLog²), and
    G = (nut_w + nu_w) |dU/dn|_w u* / (kappa y), on every wall face.
  - Version 12, default `blended no;`: above y-plus 11.5, omega = omegaLog and
    G = (u* |dU/dn|_w y / u+)² / (nu kappa y+); below it, omega = omegaVis and the cell's own G.
  - The two G are equal only where the wall cell's speed follows the log law: their ratio (12 over v2606)
    is U_cell / (u+ u*). Where the air speeds up, slows or separates they differ. The car has no wall
    layers, so every wall face is in this range (y-plus on the body averages about 250).
  - The omega blend changes omega by under 0.1 % at y-plus 250 and 5 % at y-plus 30. The two formulas
    were changed together; their shares are not told apart.
  - No setting on either line gives the other's G: version 12's `blended yes;` is a third blend, and
    v2606's `blending stepwise;` keeps v2606's G.
- **The same in both, read:** the k-omega SST equations (v2606's decay terms are off by default),
  `nutkWallFunction` (same formula; Cmu 0.09, kappa 0.41, E 9.8), and the mesh quality limits but one
  (row 6).
- **How it was run:** a copy of version 12's `omegaWallFunction` with those two formulas changed,
  compiled as a small library and named in `0/omega`. It is a changed copy of OpenFOAM's own code (GPL),
  so it is not in this repository; the patch and the run's `summary.json` are kept beside the results.
- **What it means.** The gap comes from how each code models the wall, not from the case files. Neither
  number is the right one: nothing here is assessed against experiment. Each line keeps its own
  reference runs (Vishnu, 2026-12-25). Field averages of that run are not used: it was written before
  D-107, so its averages began at iteration 1 (row 15).

## What differs, part by part

Version 12 source: github.com/OpenFOAM/OpenFOAM-12, commit 0b487fc. Paths below are in that tree.

| # | Part | v2606 (openfoam.com) | Version 12 (openfoam.org) | What the code does | Where read |
|---|------|----------------------|---------------------------|--------------------|------------|
| 1 | Starting the solver | `simpleFoam`; `application simpleFoam;` | `foamRun`, with `solver incompressibleFluid;` in `controlDict`. `simpleFoam` there is a shell script that prints a notice and calls `foamRun -solver incompressibleFluid` | Writes `application foamRun; solver incompressibleFluid;`. `Allrun` calls `foamRun`; the log is `log.foamRun` | read: `bin/simpleFoam`, `tutorials/incompressibleFluid/drivaerFastback/system/controlDict.orig`. claimed: https://doc.cfd.direct/openfoam/user-guide-v12/solvers-modules |
| 2 | The environment | `openfoam -c "<command>"` (the Mac app's wrapper) | No wrapper. Its `etc/bashrc` is sourced first. On a Mac it runs inside an Ubuntu virtual machine (Multipass), with arm64 packs on Apple silicon | `run_case.launch()` picks the command; `FOUNDATION_BASHRC` names the script | claimed: https://openfoam.org/download/12-macos/ |
| 3 | Fluid properties | `constant/transportProperties`: `transportModel Newtonian; nu ...;` | `constant/physicalProperties`: `viscosityModel constant; nu [0 2 -1 0 0 0 0] ...;` | Writes the file that line reads; same value (D-41) | read: `tutorials/incompressibleFluid/motorBikeSteady/constant/physicalProperties` |
| 4 | Turbulence model file | `constant/turbulenceProperties`: `RAS { RASModel kOmegaSST; }` | `constant/momentumTransport`: `RAS { model kOmegaSST; }` | Writes the file that line reads; same model (D-40) | read: `tutorials/incompressibleFluid/drivaerFastback/constant/momentumTransport` |
| 5 | Feature edges | `surfaceFeatureExtract`, `system/surfaceFeatureExtractDict` (one block per surface) | `surfaceFeatures`, `system/surfaceFeaturesDict` (`surfaces (...)`, then the same `includedAngle` and `subsetFeatures`). It writes `<name>.eMesh` beside the surfaces; `constant/triSurface` is still read when there is no `constant/geometry` | Writes the other dictionary with the same angle (150) and the same edge choices | read: `applications/utilities/surface/surfaceFeatures/surfaceFeatures.C`, `src/meshTools/searchableSurfaces/searchableSurface/searchableSurface.C` (`geometryDir`) |
| 6 | Mesh quality defaults | `#includeEtc "caseDicts/meshQualityDict"` | The file is at `caseDicts/mesh/generation/meshQualityDict`: maxNonOrtho 65, maxBoundarySkewness 20, maxInternalSkewness 4, maxConcave 80, minVol -1e30, minTetQuality 1e-15, minTwist 0.02, minDeterminant 0.001, minFaceWeight 0.05, minVolRatio 0.01 | Includes that line's own file | read: `etc/caseDicts/mesh/generation/meshQualityDict` (12) and `etc/caseDicts/meshQualityDict` (v2606, tag `OpenFOAM-v2606`). v2606 has the same values but `minVol 1e-13`, and adds `minArea -1`, `minTriangleTwist -1`, `minEdgeLength -1` |
| 7 | The mesher's code | `snappyHexMesh`; a surface is `body.stl { type triSurfaceMesh; name body; }`; a refinement box is `mode inside; levels ((1e15 N));` | `snappyHexMesh`, developed apart since the split. A surface must be `body { type triSurfaceMesh; file "body.stl"; }` (**measured**: version 12 stops without `file`). A box is `mode inside; level N;` (the only form version 14 reads). `locationInMesh` is still accepted (its own word: `insidePoint`) | Writes those two forms; the rest of the dictionary is the same but for row 6 | measured: our run on version 12. read: `src/mesh/snappyHexMesh/refinementRegions/refinementRegions.C`, `.../refinementParameters/refinementParameters.C`. Whether it builds a like mesh at the real mesh size is **not run** |
| 7b | Cells the mesher leaves unjoined | none on v2606 (the gate's "one region" check passes there) | **measured** on version 12: four single cells at the coarse mesh | `Allrun` runs `splitMeshRegions -parallel -largestOnly -overwrite` after the mesher (version 14 words: `-disconnected -largest`, read, not run). The gate is unchanged | measured: our runs. read: `applications/utilities/mesh/manipulation/splitMeshRegions/splitMeshRegions.C` in 12, 13, 14 |
| 8 | Start field | `potentialFoam -writephi` | The flag is `-writePhi`; the lower-case one is not an option | `Allrun` uses `-writePhi` | read: `applications/solvers/potentialFoam/potentialFoam.C` |
| 9 | Decomposition | `decomposePar -force`; `method scotch;` | Same program. `method` is still accepted (new names: `decomposer`, `distributor`) | `Allrun` adds `-noFields` (mesh only, as before; the start fields are copied in afterwards) | measured on version 12 (it works with no time folder present). read: `applications/utilities/parallelProcessing/decomposePar/decomposePar.C`, `src/parallel/decompose/decompositionMethods/decompositionMethod/decompositionMethod.C` |
| 10 | Wall functions | `kqRWallFunction`, `omegaWallFunction`, `nutkWallFunction`. `omegaWallFunction` blends by default (`binomial`, n 2) and sets the wall cell's production by its own formula | Same names. `omegaWallFunction` switches between the viscous and the log-law value unless `blended` is on, and sets the production by another formula. `nutkWallFunction` is the same in both | Same words in the files; no setting was added, and none makes the two agree | read: `src/MomentumTransportModels/momentumTransportModels/derivedFvPatchFields/wallFunctions/omegaWallFunctions/omegaWallFunction/omegaWallFunctionFvPatchScalarField.C` (12); `src/TurbulenceModels/turbulenceModels/derivedFvPatchFields/wallFunctions/omegaWallFunctions/omegaWallFunction/omegaWallFunctionFvPatchScalarField.C` and `.../nutWallFunctions/nutkWallFunction/` (v2606). **measured**: three quarters of the downforce gap on the base car (section above) |
| 11 | Forces | `forces` writes `force.dat` and `moment.dat` (total, pressure, viscous) | `forces` writes one `forces.dat`: iteration, force (pressure, viscous), moment (pressure, viscous). `libs ("libforces.so")` | `run_case.forces()` and `balance()` add the two parts; same units, same sign | read: `src/functionObjects/forces/forcesBase/forcesBase.C` (`writeFileHeader`, `writeForces`). claimed: https://doc.openfoam.com/2606/tools/post-processing/function-objects/forces/forces |
| 12 | Residuals | `solverInfo` writes `solverInfo.dat` (`Ux_initial`, `p_initial`, ...) | No `solverInfo`. `residuals` writes `residuals.dat`: the first solve's initial residual per field, `Ux Uy Uz p k omega` | `run_case.residuals()` reads either into the same keys, so the pressure check (D-45) reads the same quantity | read: `src/functionObjects/utilities/residuals/residuals.H`, `residualsTemplates.C`. claimed: https://doc.openfoam.com/2606/tools/post-processing/function-objects/utilities/solverInfo |
| 13 | Total pressure | `pressure` with `mode total;` | `pressure` with `calcTotal yes; calcCoeff no;` | Same result name (`pTotal`), same reference (0), same density (1) | read: `src/functionObjects/field/pressure/pressure.H`, `pressure.C` |
| 14 | Kept surfaces | `surfaces { ... }` (a dictionary); `cuttingPlane` with `bounds`; `formatOptions` | `surfaces ( ... )` (a list); `cutPlane` with `planeType pointAndNormal`, no `bounds`; `writeFormat binary;`. One VTK file per surface, same file names | The planes come whole, so `run_case` crops each to the same box (`case.PLANES`) by face centre. v2606 cuts by cell, so the edge faces can differ by one row | read: `src/sampling/sampledSurface/sampledSurfaces/sampledSurfaces.C`, `.../sampledCutPlane/sampledCutPlane.C`, `.../writers/vtk/vtkSurfaceWriter.C` |
| 15 | Field averages (`--avg-fields`, D-107, and the floor-alone runs) | per field: `p { mean on; prime2Mean off; base iteration; }`; the first iteration is `timeStart`; how many iterations they cover is kept in `uniform/functionObjects/functionObjectProperties` | for all fields: `base iteration; mean yes; prime2Mean no; fields (...);`; the first iteration is `startTime` (`timeStart` is not read, so the averages would begin at iteration 1); the count is kept in `uniform/fieldAverage1Properties` | Written in that line's form (until D-107 it said `timeStart`); `run_case.field_average()` reads either count and fails the case's check if it is wrong | read in 12, 13 and 14, **not run**: `src/functionObjects/field/fieldAverage/fieldAverage.C`, `src/OpenFOAM/db/functionObjects/timeControl/timeControlFunctionObject.C` (12) and `timeControl.C` (13, 14) |

### The same in both, checked

- `blockMeshDict` (`scale` is read), `fvSchemes`, `fvSolution` (`SIMPLE` with `consistent yes` is read
  for a steady case; version 12's own `motorBikeSteady` uses the same words), `decomposeParDict`.
- Every boundary condition: `fixedValue`, `inletOutlet`, `slip`, `noSlip`, `symmetryPlane`,
  `rotatingWallVelocity` (`origin`, `axis`, `omega` in rad/s, same sign: `drivaerFastback/0/U`), and
  `#includeEtc "caseDicts/setConstraintTypes"`.
- `wallShearStress`, `yPlus` (same `yPlus.dat` columns: iteration, patch, min, max, average).
- The lines the mesh gate reads in `log.snappyHexMesh` and `log.checkMesh`.

## The openfoam.org line, version by version (read in source, not run)

Sources: github.com/OpenFOAM/OpenFOAM-12 (0b487fc), OpenFOAM-13 (18870c24), OpenFOAM-14 (9ab74f2c).

| Word the case uses | 12 | 13 | 14 |
|--------------------|----|----|----|
| `foamRun`, `solver incompressibleFluid;`, `SIMPLE { consistent yes; }` | read | read | read |
| `physicalProperties`, `momentumTransport` | read | read | read |
| `surfaceFeatures` and its dictionary | read | read | read |
| `potentialFoam -writePhi`, `decomposePar -noFields -force`, `method scotch;` | read | read | read |
| `snappyHexMesh -overwrite` | read | accepted; overwriting is now the default and the flag prints a notice | same as 13 |
| `type triSurfaceMesh` with `file`, `type searchableBox`, `locationInMesh` | measured | accepted as older names (new: `triSurface`, `box`) | same as 13 |
| refinement box: `mode inside; levels ((1e15 N));` | read | read | **not read**: only `level N;` |
| refinement box: `mode inside; level N;` (what the case now writes) | read | read | read |
| `splitMeshRegions -largestOnly -overwrite` | measured | read | **not there**: `-disconnected -largest`; where it writes the kept mesh is not checked |
| `forces` (one `forces.dat`), `residuals`, `pressure` with `calcTotal`, `yPlus`, `wallShearStress` | read | read | read |
| `surfaces ( ... )`, `cutPlane` with `planeType pointAndNormal` | read | read | read (`planeType` now optional) |
| `caseDicts/mesh/generation/meshQualityDict`, same ten values | read | read | read |

So one word had to change for version 14 (the refinement box level), and it was changed to the form
all three read. Reading source is not proof: the one run so far (version 12) overturned a reading
(row 7 above). Whether each version **runs** the case is what `cfd/line_check.py` answers; version
12 is the only "yes" so far.

## Still open

1. **Run the line check on the other versions**: 13 and 14 on the openfoam.org line, and the installed
   version on the openfoam.com line.
2. **The 58 N of the downforce gap that the wall model does not explain**: the mesher, the process count
   and the machine are not told apart. Each line's mesher with each line's solver on one machine would
   do it; that needs v2606 built beside version 12.
3. Only `cfd/case.py` and `cfd/run_case.py` know both lines. The batch runner, the mesh study and the
   diagnostic scripts (wheel benchmark, floor alone, known answer, pictures) still call v2606.
4. The openfoam.com line was not looked at beyond v2606, the version the car runs on. Its source was
   read for rows 6 and 10 only (official repository, tag `OpenFOAM-v2606`, commit 481094f); nothing of
   it was built or run here.
