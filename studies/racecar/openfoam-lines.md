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
open. Labels: **read** (read in that line's own source or tutorial files), **claimed** (a
documentation page says so), **not run** (nothing here has run on version 12 yet), **not checked**.

## State

- `cfd/case.py` writes the case for either line: `write_case(..., line="opencfd")` (the default) or
  `line="foundation"`. `python -m cfd.run_case <id> --line foundation` runs it. `FOUNDATION_BASHRC`
  names the `etc/bashrc` of the version to run; unset, the caller's own environment is used.
- The foundation case was written against version 12. Its words were then read in the sources of
  versions 13 and 14 (table below, last section).
- The v2606 case files are byte for byte what `main` (e429415) wrote. Checked for four cases (with
  and without field averaging, at 50 and 25 m/s) by writing each with both versions of the writer.
- **Not run.** No machine that could be reached on 2026-12-25 had version 12 installed: the cloud
  machine this was written on could not reach dl.openfoam.org, and the Mac mini has v2606 only and
  was busy. The tests stand in for every OpenFOAM program.

## What differs, part by part

Version 12 source: github.com/OpenFOAM/OpenFOAM-12, commit 0b487fc. Paths below are in that tree.

| # | Part | v2606 (openfoam.com) | Version 12 (openfoam.org) | What the code does | Where read |
|---|------|----------------------|---------------------------|--------------------|------------|
| 1 | Starting the solver | `simpleFoam`; `application simpleFoam;` | `foamRun`, with `solver incompressibleFluid;` in `controlDict`. `simpleFoam` there is a shell script that prints a notice and calls `foamRun -solver incompressibleFluid` | Writes `application foamRun; solver incompressibleFluid;`. `Allrun` calls `foamRun`; the log is `log.foamRun` | read: `bin/simpleFoam`, `tutorials/incompressibleFluid/drivaerFastback/system/controlDict.orig`. claimed: https://doc.cfd.direct/openfoam/user-guide-v12/solvers-modules |
| 2 | The environment | `openfoam -c "<command>"` (the Mac app's wrapper) | No wrapper. Its `etc/bashrc` is sourced first. On a Mac it runs inside an Ubuntu virtual machine (Multipass), with arm64 packs on Apple silicon | `run_case.launch()` picks the command; `FOUNDATION_BASHRC` names the script | claimed: https://openfoam.org/download/12-macos/ |
| 3 | Fluid properties | `constant/transportProperties`: `transportModel Newtonian; nu ...;` | `constant/physicalProperties`: `viscosityModel constant; nu [0 2 -1 0 0 0 0] ...;` | Writes the file that line reads; same value (D-41) | read: `tutorials/incompressibleFluid/motorBikeSteady/constant/physicalProperties` |
| 4 | Turbulence model file | `constant/turbulenceProperties`: `RAS { RASModel kOmegaSST; }` | `constant/momentumTransport`: `RAS { model kOmegaSST; }` | Writes the file that line reads; same model (D-40) | read: `tutorials/incompressibleFluid/drivaerFastback/constant/momentumTransport` |
| 5 | Feature edges | `surfaceFeatureExtract`, `system/surfaceFeatureExtractDict` (one block per surface) | `surfaceFeatures`, `system/surfaceFeaturesDict` (`surfaces (...)`, then the same `includedAngle` and `subsetFeatures`). It writes `<name>.eMesh` beside the surfaces; `constant/triSurface` is still read when there is no `constant/geometry` | Writes the other dictionary with the same angle (150) and the same edge choices | read: `applications/utilities/surface/surfaceFeatures/surfaceFeatures.C`, `src/meshTools/searchableSurfaces/searchableSurface/searchableSurface.C` (`geometryDir`) |
| 6 | Mesh quality defaults | `#includeEtc "caseDicts/meshQualityDict"` | The file is at `caseDicts/mesh/generation/meshQualityDict`: maxNonOrtho 65, maxBoundarySkewness 20, maxInternalSkewness 4, maxConcave 80, minVol -1e30, minTetQuality 1e-15, minTwist 0.02, minDeterminant 0.001, minFaceWeight 0.05, minVolRatio 0.01 | Includes that line's own file | read: `etc/caseDicts/mesh/generation/meshQualityDict`. v2606's values are **not checked** (its source could not be reached); print its file on the Mac mini and compare |
| 7 | The mesher's code | `snappyHexMesh` | `snappyHexMesh`, developed apart since the split. It reads our dictionary as it is: the older spellings `name`, `levels` and `locationInMesh` are still accepted (its own are `file`, `level`, `insidePoint`) | The dictionary is the same but for row 6 | read: `src/meshTools/searchableSurfaces/triSurfaceMesh/triSurfaceMesh.C`, `src/mesh/snappyHexMesh/refinementRegions/refinementRegions.C`, `.../refinementParameters/refinementParameters.C`. Whether it builds the same mesh is **not run** |
| 8 | Start field | `potentialFoam -writephi` | The flag is `-writePhi`; the lower-case one is not an option | `Allrun` uses `-writePhi` | read: `applications/solvers/potentialFoam/potentialFoam.C` |
| 9 | Decomposition | `decomposePar -force`; `method scotch;` | Same program. `method` is still accepted (new names: `decomposer`, `distributor`) | `Allrun` adds `-noFields` (mesh only, as before; the start fields are copied in afterwards) | read: `applications/utilities/parallelProcessing/decomposePar/decomposePar.C`, `src/parallel/decompose/decompositionMethods/decompositionMethod/decompositionMethod.C`. **Not run** with no time folder present |
| 10 | Wall functions | `kqRWallFunction`, `omegaWallFunction`, `nutkWallFunction`; several blending choices (`stepwise`, `max`, `binomial`) | Same names. `omegaWallFunction` switches between the viscous and the log-law value unless `blended` is on, and its blend is its own formula | Same words in the files; no setting was added | read: `src/MomentumTransportModels/momentumTransportModels/derivedFvPatchFields/wallFunctions/omegaWallFunctions/omegaWallFunction/omegaWallFunctionFvPatchScalarField.C`. claimed: https://doc.openfoam.com/2606/tools/processing/models/turbulence/ras/wall-functions/ (it does not state v2606's default). The effect on the forces is **not run** |
| 11 | Forces | `forces` writes `force.dat` and `moment.dat` (total, pressure, viscous) | `forces` writes one `forces.dat`: iteration, force (pressure, viscous), moment (pressure, viscous). `libs ("libforces.so")` | `run_case.forces()` and `balance()` add the two parts; same units, same sign | read: `src/functionObjects/forces/forcesBase/forcesBase.C` (`writeFileHeader`, `writeForces`). claimed: https://doc.openfoam.com/2606/tools/post-processing/function-objects/forces/forces |
| 12 | Residuals | `solverInfo` writes `solverInfo.dat` (`Ux_initial`, `p_initial`, ...) | No `solverInfo`. `residuals` writes `residuals.dat`: the first solve's initial residual per field, `Ux Uy Uz p k omega` | `run_case.residuals()` reads either into the same keys, so the pressure check (D-45) reads the same quantity | read: `src/functionObjects/utilities/residuals/residuals.H`, `residualsTemplates.C`. claimed: https://doc.openfoam.com/2606/tools/post-processing/function-objects/utilities/solverInfo |
| 13 | Total pressure | `pressure` with `mode total;` | `pressure` with `calcTotal yes; calcCoeff no;` | Same result name (`pTotal`), same reference (0), same density (1) | read: `src/functionObjects/field/pressure/pressure.H`, `pressure.C` |
| 14 | Kept surfaces | `surfaces { ... }` (a dictionary); `cuttingPlane` with `bounds`; `formatOptions` | `surfaces ( ... )` (a list); `cutPlane` with `planeType pointAndNormal`, no `bounds`; `writeFormat binary;`. One VTK file per surface, same file names | The planes come whole, so `run_case` crops each to the same box (`case.PLANES`) by face centre. v2606 cuts by cell, so the edge faces can differ by one row | read: `src/sampling/sampledSurface/sampledSurfaces/sampledSurfaces.C`, `.../sampledCutPlane/sampledCutPlane.C`, `.../writers/vtk/vtkSurfaceWriter.C` |
| 15 | Field averages (floor-alone runs only) | per field: `p { mean on; prime2Mean off; base iteration; }` | for all fields: `base iteration; mean yes; prime2Mean no; fields (...);` | Written in that line's form | read: `src/functionObjects/field/fieldAverage/fieldAverage.H` |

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
| `type triSurfaceMesh`, `type searchableBox`, `locationInMesh` | read | accepted as older names (new: `triSurface`, `box`) | same as 13 |
| refinement box: `mode inside; levels ((1e15 N));` | read | read | **not read**: only `level N;` |
| refinement box: `mode inside; level N;` (what the case now writes) | read | read | read |
| `forces` (one `forces.dat`), `residuals`, `pressure` with `calcTotal`, `yPlus`, `wallShearStress` | read | read | read |
| `surfaces ( ... )`, `cutPlane` with `planeType pointAndNormal` | read | read | read (`planeType` now optional) |
| `caseDicts/mesh/generation/meshQualityDict`, same ten values | read | read | read |

So one word had to change for version 14 (the refinement box level), and it was changed to the form
all three read. Whether each version **runs** the case is what `cfd/line_check.py` answers.

## Still open

1. **Run it.** First a coarse smoke test on version 12 (does every stage start and finish, do the
   readers get their files). Rows 6, 7, 9 and 10 are the ones a run can still change.
2. **The base car on both lines.** Same shape, same mesh size, the average rule as it stands (D-105).
   Two version 12 runs tell two things apart: on its own mesh (what a version 12 user gets), and on
   the v2606 mesh (the solver alone). No pass limit is set here: the result is the difference in
   drag and downforce beside the two error bars.
3. Only `cfd/case.py` and `cfd/run_case.py` know both lines. The batch runner, the mesh study and the
   diagnostic scripts (wheel benchmark, floor alone, known answer, pictures) still call v2606.
4. The openfoam.com line was not looked at beyond v2606, the version the car runs on: its source
   site could not be reached from the machine this was written on.
