# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Write one OpenFOAM case for the scripted car: for the openfoam.com line (v2606, the line every
result so far ran on) or, behind the switch `line`, for the openfoam.org line (D-106).

Setup (decided in H0.4, recorded in ../sources.md as D-40..D-49):
  steady RANS, simpleFoam, k-omega SST, wall functions (no prism layers), half car with a
  symmetry plane at y=0, moving ground (wall moving at the free-stream speed), rotating wheels
  (rotatingWallVelocity on the tyre surfaces, contact speed equal to the ground speed).

The mesh level is set by one number, the background cell size h0. Every refinement level is
relative to it, so changing h0 refines the whole mesh by the same ratio (the H0.6 study).

The two lines (D-106). "opencfd" writes the v2606 case exactly as before. "foundation" writes the same
setup in the openfoam.org line's words. No version of either line is fixed here: which versions the
case runs on is found by running it (cfd/line_check.py), and every run records the version it used.
The foundation case was written against version 12 and its words were read in the sources of 12, 13
and 14 (openfoam-lines.md). Only what that line reads differently changes:
  - the solver is `foamRun -solver incompressibleFluid` (simpleFoam is only a wrapper script there);
  - constant/physicalProperties and constant/momentumTransport replace transportProperties and
    turbulenceProperties;
  - feature edges come from `surfaceFeatures` (system/surfaceFeaturesDict);
  - the mesh quality defaults are read from caseDicts/mesh/generation/meshQualityDict;
  - a refinement box is given as `level N` (version 14 no longer reads `levels ((1e15 N))` for one);
  - a surface is given as `name { file "name.stl"; }` (version 12's mesher stops without `file`);
  - after the mesher, `splitMeshRegions` drops the few cells it left joined to nothing (measured);
  - potentialFoam's flag is -writePhi;
  - the function objects: `residuals` for `solverInfo`, `pressure` with calcTotal, cut planes with
    planeType and no bounds (cfd/run_case.py crops them to PLANE_BOUNDS), `forces` writing one
    forces.dat with the pressure and viscous parts (run_case adds them), and `startTime` where the other
    line says `timeStart`.
The mesh, schemes, solver settings and boundary conditions are word for word the same. The two lines'
codes differ underneath (mesher, wall functions), so equal words do not promise equal numbers.
"""

import math
import shutil
from pathlib import Path

from carscript.geometry import build_car, wheel_centres
from cfd.speed import U_INF   # m/s, D-41; write_case(speed=...) overrides it for one case

NU = 1.5e-5           # m^2/s, air at about 15 C, D-41
RHO = 1.2             # kg/m^3, used only to turn kinematic pressure into newtons, D-41
TURB_I = 0.005        # inlet turbulence intensity, D-42
TURB_L = 0.1          # inlet turbulence length scale (m), D-42
DOMAIN = {"x": (-18.0, 34.0), "y": (0.0, 9.0), "z": (0.0, 8.0)}  # D-43 (enlarged in revision B)
N_PROCS = 6           # D-47
MESH_LEVELS = {"coarse": 0.32, "medium": 0.25, "fine": 0.20}       # h0 in metres, D-44
END_ITER = 2500       # D-45
AVG_ITERS = 500       # the scatter window, and the averaging window of runs too short for D-105 (cfd/average.py)
FIELD_AVG_START = None  # if set, fieldAverage of p, U, pTotal and wallShearStress from this iteration on
                        # (floor-alone front-end runs, 2026-12-07); None writes the case as before

# refinement boxes: (name, level, (xmin, ymin, zmin), (xmax, ymax, zmax)), D-44
BOXES = [
    ("wake1", 1, (-3.0, 0.0, 0.0), (14.0, 2.5, 2.5)),
    ("wake2", 2, (-2.0, 0.0, 0.0), (9.0, 1.7, 1.7)),
    ("near3", 3, (-1.6, 0.0, 0.0), (6.0, 1.3, 1.3)),
    ("floor4", 4, (0.3, 0.0, 0.0), (4.4, 0.85, 0.25)),
    ("fwing4", 4, (-1.5, 0.0, 0.0), (-0.3, 1.0, 0.45)),
    ("rwing4", 4, (3.6, 0.0, 0.55), (4.45, 0.55, 1.05)),
    # revision A (H0.5 rerun): the gap between floor and ground, up to 0.15 m, which is above the
    # floor's lowest point for every planned car (0.05-0.14 m). Level 5 = h0/32 (10 mm at coarse).
    ("gap5", 5, (0.3, 0.0, 0.0), (4.4, 0.85, 0.15)),
    # revision B: the tyre contact patches and the flow they send under the floor (lessons B6)
    ("contactF5", 5, (-0.30, 0.60, 0.0), (0.45, 1.03, 0.08)),
    ("contactR5", 5, (3.30, 0.50, 0.0), (3.95, 1.03, 0.08)),
]
FINE_LEVEL = 7          # cells within FINE_DIST of the thin parts (fences, floor-edge wing), D-44
FINE_DIST = 0.004
# Ground prism layers (lessons B4): tried on the revision B nominal car and dropped (D-44).
# Relative sizes (a 52 mm stack) inverted 868 cells under the front wing and floor; absolute sizes
# (2 mm x 1.25) still left an inverted face and 100 illegal faces and doubled the mesh time. Both
# meshes were rejected by the mesh gate. Without layers the same mesh has no errors. Layer success
# would also depend on ride height, which would make rejections depend on the parameters.
GROUND_LAYERS = 0
# kept for a later try: absolute layer sizes (m)
GROUND_FIRST_LAYER = 0.002
GROUND_EXPANSION = 1.25
# Resolved-wall prism layers on named patches (wheel layer W2c, D-95): patch -> number of layers,
# with their own first-layer thickness (m) and expansion ratio. Empty for the car (wall functions).
WALL_LAYERS = {}
WALL_FIRST_LAYER = None
WALL_EXPANSION = None
# Patches given low-Re wall conditions (k fixed near zero, nut nutLowReWallFunction; omega keeps
# omegaWallFunction, which blends to the viscous-sublayer value at y+ < 1). Empty for the car.
LOW_RE_PATCHES = ()
SURF_LEVELS = {"body": (5, 6), "wheel_front": (4, 5), "wheel_rear": (4, 5)}
FEATURE_LEVEL = 6
LOCATION_IN_MESH = (-5.0123, 3.0123, 2.0123)   # a point in the fluid, for snappyHexMesh

# Which OpenFOAM line a case is written for and run with (D-106). The default is the line every
# result so far was run on; write_case(line=...) and run_case --line override it for one case.
# The version is not part of the name: a run records the one it used (run_case.openfoam_version).
LINES = {"opencfd": "OpenFOAM, openfoam.com line", "foundation": "OpenFOAM, openfoam.org line"}
LINE = "opencfd"
SOLVER = {"opencfd": "simpleFoam", "foundation": "foamRun"}   # the solver's program; its log is log.<name>
# The kept planes: name -> (point, normal, (min corner, max corner)). The v2606 case hands the box
# to the cutting plane itself; version 12's cut plane takes none, so run_case crops to the same box.
PLANES = {
    "wake_x45": ((4.5, 0, 0), (1, 0, 0), ((4.4, 0, 0), (4.6, 1.6, 1.6))),
    "sym_y0": ((0, 0.001, 0), (0, 1, 0), ((-2, -0.1, 0), (8, 0.1, 2))),
    "floor_z": ((0, 0, 0.02), (0, 0, 1), ((-1, 0, 0), (6, 1.6, 0.1))),
}
PLANE_BOUNDS = {n: b for n, (_, _, b) in PLANES.items()}

HEADER = """FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    object      {obj};
}}
"""


def _w(path, cls, obj, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HEADER.format(cls=cls, obj=obj) + body)


def turb_inlet(speed):
    k = 1.5 * (speed * TURB_I) ** 2
    omega = math.sqrt(k) / (0.09 ** 0.25 * TURB_L)
    return k, omega


def write_geometry(case, params, parts=None):
    tri = case / "constant" / "triSurface"
    tri.mkdir(parents=True, exist_ok=True)
    import numpy as np
    import trimesh

    out = {}
    parts = build_car(params, half=True, fine=True) if parts is None else parts
    for name, solid in parts.items():
        name = name.lstrip("_")
        mesh = solid.to_mesh()
        tm = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)
        p = tri / f"{name}.stl"
        tm.export(p, file_type="stl_ascii")
        # trimesh writes "solid " with no name; snappy names the patch after the file region
        out[name] = p
    return out


def write_case(case, params, h0, end_iter=END_ITER, n_procs=N_PROCS, parts=None, speed=None, line=None,
               field_avg_start=None):
    """parts: solids to mesh instead of the car (cfd/known_answer.py); the settings are the same.
    speed: free-stream speed (m/s; default U_INF). The inlet, the ground, the wheels' rotation and the
    inlet turbulence follow it; the mesh does not.
    line: the OpenFOAM line to write for, a key of LINES (default LINE), D-106.
    field_avg_start: first iteration of the field averages (default FIELD_AVG_START; None there: no averages)."""
    line = LINE if line is None else line
    if line not in LINES:
        raise ValueError(f"line must be one of {sorted(LINES)}, not {line!r}")
    foundation = line == "foundation"
    case = Path(case)
    avg_start = FIELD_AVG_START if field_avg_start is None else field_avg_start
    u = float(U_INF if speed is None else speed)
    if case.exists():
        shutil.rmtree(case)
    (case / "system").mkdir(parents=True)
    stls = write_geometry(case, params, parts)
    has_fine = "fine" in stls
    k_in, om_in = turb_inlet(u)
    (x0, x1), (y0, y1), (z0, z1) = DOMAIN["x"], DOMAIN["y"], DOMAIN["z"]
    nx, ny, nz = (max(1, round((b - a) / h0)) for a, b in (DOMAIN["x"], DOMAIN["y"], DOMAIN["z"]))

    _w(case / "system/blockMeshDict", "dictionary", "blockMeshDict", f"""
scale 1;
vertices
(
    ({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0}) ({x0} {y1} {z0})
    ({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y1} {z1}) ({x0} {y1} {z1})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
boundary
(
    inlet    {{ type patch;         faces ((0 4 7 3)); }}
    outlet   {{ type patch;         faces ((1 2 6 5)); }}
    ground   {{ type wall;          faces ((0 3 2 1)); }}
    top      {{ type patch;         faces ((4 5 6 7)); }}
    side     {{ type patch;         faces ((3 7 6 2)); }}
    symmetryY {{ type symmetryPlane; faces ((0 1 5 4)); }}
);
""")

    if foundation:   # that line's mesher wants the surface's name as the key and its file in `file`
        geom = "\n".join(f'    {n} {{ type triSurfaceMesh; file "{n}.stl"; }}' for n in SURF_LEVELS)
        if has_fine:
            geom += '\n    fine { type triSurfaceMesh; file "fine.stl"; }'
    else:
        geom = "\n".join(f'    {n}.stl {{ type triSurfaceMesh; name {n}; }}' for n in SURF_LEVELS)
        if has_fine:
            geom += "\n    fine.stl { type triSurfaceMesh; name fine; }"
    boxes = "\n".join(f"    {n} {{ type searchableBox; min ({a[0]} {a[1]} {a[2]}); max ({b[0]} {b[1]} {b[2]}); }}"
                      for n, _, a, b in BOXES)
    feats = "\n".join(f'        {{ file "{n}.eMesh"; level {FEATURE_LEVEL if n in ("body", "front_wing") else SURF_LEVELS[n][1]}; }}'
                      for n in SURF_LEVELS)
    surfs = "\n".join(f"        {n} {{ level ({a} {b}); patchInfo {{ type wall; }} }}" for n, (a, b) in SURF_LEVELS.items())
    if foundation:   # `level` is read by versions 12, 13 and 14; 14 dropped `levels` for mode inside
        regions = "\n".join(f"        {n} {{ mode inside; level {lv}; }}" for n, lv, _, _ in BOXES)
    else:
        regions = "\n".join(f"        {n} {{ mode inside; levels ((1e15 {lv})); }}" for n, lv, _, _ in BOXES)
    if has_fine:
        regions += f"\n        fine {{ mode distance; levels (({FINE_DIST} {FINE_LEVEL})); }}"
    layers = f"ground {{ nSurfaceLayers {GROUND_LAYERS}; }}" if GROUND_LAYERS else ""
    layers += "".join(f" {n} {{ nSurfaceLayers {k}; }}" for n, k in WALL_LAYERS.items())
    first = WALL_FIRST_LAYER if WALL_LAYERS else GROUND_FIRST_LAYER
    expansion = WALL_EXPANSION if WALL_LAYERS else GROUND_EXPANSION
    _w(case / "system/snappyHexMeshDict", "dictionary", "snappyHexMeshDict", f"""
castellatedMesh true;
snap            true;
addLayers       {"true" if GROUND_LAYERS or WALL_LAYERS else "false"};
geometry
{{
{geom}
{boxes}
}}
castellatedMeshControls
{{
    maxLocalCells 2000000;
    maxGlobalCells 12000000;
    minRefinementCells 10;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels 3;
    features
    (
{feats}
    );
    refinementSurfaces
    {{
{surfs}
    }}
    resolveFeatureAngle 30;
    refinementRegions
    {{
{regions}
    }}
    locationInMesh ({LOCATION_IN_MESH[0]} {LOCATION_IN_MESH[1]} {LOCATION_IN_MESH[2]});
    allowFreeStandingZoneFaces true;
}}
snapControls
{{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 50;
    nRelaxIter 5;
    nFeatureSnapIter 10;
    implicitFeatureSnap false;
    explicitFeatureSnap true;
    multiRegionFeatureSnap false;
}}
addLayersControls
{{
    relativeSizes false;
    layers {{ {layers} }}
    firstLayerThickness {first};
    expansionRatio {expansion};
    minThickness {first / 4};
    nGrow 0;
    featureAngle 60;
    nRelaxIter 3;
    nSmoothSurfaceNormals 1;
    nSmoothNormals 3;
    nSmoothThickness 10;
    maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3;
    minMedialAxisAngle 90;
    nBufferCellsNoExtrude 0;
    nLayerIter 50;
}}
meshQualityControls
{{
    #includeEtc "{'caseDicts/mesh/generation/meshQualityDict' if foundation else 'caseDicts/meshQualityDict'}"
    nSmoothScale 4;
    errorReduction 0.75;
}}
mergeTolerance 1e-6;
""")

    if foundation:
        _w(case / "system/surfaceFeaturesDict", "dictionary", "surfaceFeaturesDict", f"""
surfaces ({" ".join(f'"{n}.stl"' for n in SURF_LEVELS)});
includedAngle 150;
subsetFeatures {{ nonManifoldEdges no; openEdges yes; }}
writeObj no;
""")
    else:
        _w(case / "system/surfaceFeatureExtractDict", "dictionary", "surfaceFeatureExtractDict",
           "\n".join(f"""
{n}.stl
{{
    extractionMethod extractFromSurface;
    includedAngle 150;
    subsetFeatures {{ nonManifoldEdges no; openEdges yes; }}
    writeObj no;
}}""" for n in SURF_LEVELS))

    _w(case / "system/decomposeParDict", "dictionary", "decomposeParDict", f"""
numberOfSubdomains {n_procs};
method scotch;
""")

    _w(case / "system/fvSchemes", "dictionary", "fvSchemes", """
ddtSchemes { default steadyState; }
gradSchemes
{
    default         Gauss linear;
    grad(U)         cellLimited Gauss linear 1;
    grad(k)         cellLimited Gauss linear 1;
    grad(omega)     cellLimited Gauss linear 1;
}
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwindV grad(U);
    div(phi,k)      bounded Gauss upwind;
    div(phi,omega)  bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""")

    _w(case / "system/fvSolution", "dictionary", "fvSolution", """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
    Phi { $p; }
    "(U|k|omega)" { solver smoothSolver; smoother GaussSeidel; tolerance 1e-8; relTol 0.1; nSweeps 1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    consistent yes;
}
potentialFlow { nNonOrthogonalCorrectors 5; }
relaxationFactors
{
    fields { p 0.9; }
    equations { U 0.7; k 0.6; omega 0.6; }
}
cache { grad(U); }
""")

    wc = wheel_centres()
    patches = "(" + " ".join(SURF_LEVELS) + ")"
    wheel_patches = [n for n in SURF_LEVELS if n.startswith("wheel")]
    if foundation:
        _w(case / "system/controlDict", "dictionary", "controlDict",
           _control_dict_foundation(end_iter, patches, wheel_patches, avg_start))
    else:
        _w(case / "system/controlDict", "dictionary", "controlDict", f"""
application     simpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_iter};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_iter};
purgeWrite      1;
writeFormat     binary;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable false;
functions
{{
    forcesAll
    {{
        type forces; libs (forces); writeControl timeStep; writeInterval 1;
        patches {patches}; rho rhoInf; rhoInf {RHO}; CofR (1.8 0 0);
    }}
    forcesBody
    {{
        type forces; libs (forces); writeControl timeStep; writeInterval 1;
        patches (body); rho rhoInf; rhoInf {RHO}; CofR (1.8 0 0);
    }}
{"" if "front_wing" not in SURF_LEVELS else f"""    forcesWing
    {{
        type forces; libs (forces); writeControl timeStep; writeInterval 1;
        patches (front_wing); rho rhoInf; rhoInf {RHO}; CofR (1.8 0 0);
    }}
"""}{"" if not wheel_patches else f"""    forcesWheels
    {{
        type forces; libs (forces); writeControl timeStep; writeInterval 1;
        patches ({" ".join(wheel_patches)}); rho rhoInf; rhoInf {RHO}; CofR (1.8 0 0);
    }}
"""}    residuals
    {{
        type solverInfo; libs (utilityFunctionObjects); fields (U p k omega); writeResidualFields no;
    }}
    wallShearStress1
    {{
        type wallShearStress; libs (fieldFunctionObjects); patches {patches};
        writeControl writeTime;
    }}
    yPlus1
    {{
        type yPlus; libs (fieldFunctionObjects); writeControl writeTime;
    }}
    totalPressure1
    {{
        type pressure; libs (fieldFunctionObjects); mode total; pRef 0; rho rhoInf; rhoInf 1; result pTotal;
        writeControl writeTime;
    }}
{"" if avg_start is None else f'''    fieldAverage1
    {{
        type fieldAverage; libs (fieldFunctionObjects); timeStart {avg_start}; writeControl writeTime;
        restartOnRestart false;
        fields
        (
            p {{ mean on; prime2Mean off; base iteration; }}
            U {{ mean on; prime2Mean off; base iteration; }}
            pTotal {{ mean on; prime2Mean off; base iteration; }}
            wallShearStress {{ mean on; prime2Mean off; base iteration; }}
        );
    }}
'''}    surfacesOut
    {{
        type surfaces; libs (sampling); writeControl writeTime;
        surfaceFormat vtk;
        formatOptions {{ vtk {{ format binary; legacy true; }} }}
        fields (p wallShearStress yPlus pTotal U{'' if avg_start is None else ' pMean wallShearStressMean pTotalMean UMean'});
        interpolationScheme cellPoint;
        surfaces
        {{
            car {{ type patch; patches {patches}; interpolate false; }}
            wake_x45 {{ type cuttingPlane; point (4.5 0 0); normal (1 0 0); interpolate true;
                       bounds (4.4 0 0) (4.6 1.6 1.6); }}
            sym_y0 {{ type cuttingPlane; point (0 0.001 0); normal (0 1 0); interpolate true;
                     bounds (-2 -0.1 0) (8 0.1 2); }}
            floor_z {{ type cuttingPlane; point (0 0 0.02); normal (0 0 1); interpolate true;
                      bounds (-1 0 0) (6 1.6 0.1); }}
        }}
    }}
}}
""")

    if foundation:
        _w(case / "constant/physicalProperties", "dictionary", "physicalProperties", f"""
viscosityModel constant;
nu [0 2 -1 0 0 0 0] {NU};
""")
        _w(case / "constant/momentumTransport", "dictionary", "momentumTransport", """
simulationType RAS;
RAS { model kOmegaSST; turbulence on; printCoeffs on; }
""")
    else:
        _w(case / "constant/transportProperties", "dictionary", "transportProperties", f"""
transportModel Newtonian;
nu {NU};
""")
        _w(case / "constant/turbulenceProperties", "dictionary", "turbulenceProperties", """
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }
""")

    def field(name, cls, dims, internal, bc):
        _w(case / "0.orig" / name, cls, name, f"""
dimensions {dims};
internalField uniform {internal};
boundaryField
{{
    #includeEtc "caseDicts/setConstraintTypes"
{bc}
}}
""")

    wheel_bc = "\n".join(f"""    {n} {{ type rotatingWallVelocity; origin ({x} 0 {z}); axis (0 -1 0); omega {u / z:.6f}; value uniform (0 0 0); }}"""
                         for n, (x, z) in wc.items())
    field("U", "volVectorField", "[0 1 -1 0 0 0 0]", f"({u} 0 0)", f"""
    inlet  {{ type fixedValue; value uniform ({u} 0 0); }}
    outlet {{ type inletOutlet; inletValue uniform (0 0 0); value uniform ({u} 0 0); }}
    "(top|side)" {{ type slip; }}
    ground {{ type fixedValue; value uniform ({u} 0 0); }}
    "(body|front_wing)" {{ type noSlip; }}
{wheel_bc}
""")
    field("p", "volScalarField", "[0 2 -2 0 0 0 0]", "0", """
    inlet  { type zeroGradient; }
    outlet { type fixedValue; value uniform 0; }
    "(top|side)" { type slip; }
    "(ground|body|front_wing|wheel_front|wheel_rear)" { type zeroGradient; }
""")
    field("k", "volScalarField", "[0 2 -2 0 0 0 0]", f"{k_in:.6g}", f"""
    inlet  {{ type fixedValue; value uniform {k_in:.6g}; }}
    outlet {{ type inletOutlet; inletValue uniform {k_in:.6g}; value uniform {k_in:.6g}; }}
    "(top|side)" {{ type slip; }}
    "(ground|body|front_wing|wheel_front|wheel_rear)" {{ type kqRWallFunction; value uniform {k_in:.6g}; }}
""" + "".join(f"    {n} {{ type fixedValue; value uniform 1e-10; }}\n" for n in LOW_RE_PATCHES))
    field("omega", "volScalarField", "[0 0 -1 0 0 0 0]", f"{om_in:.6g}", f"""
    inlet  {{ type fixedValue; value uniform {om_in:.6g}; }}
    outlet {{ type inletOutlet; inletValue uniform {om_in:.6g}; value uniform {om_in:.6g}; }}
    "(top|side)" {{ type slip; }}
    "(ground|body|front_wing|wheel_front|wheel_rear)" {{ type omegaWallFunction; value uniform {om_in:.6g}; }}
""")
    field("nut", "volScalarField", "[0 2 -1 0 0 0 0]", "0", """
    inlet  { type calculated; value uniform 0; }
    outlet { type calculated; value uniform 0; }
    "(top|side)" { type calculated; value uniform 0; }
    "(ground|body|front_wing|wheel_front|wheel_rear)" { type nutkWallFunction; value uniform 0; }
""" + "".join(f"    {n} {{ type nutLowReWallFunction; value uniform 0; }}\n" for n in LOW_RE_PATCHES))

    if foundation:
        (case / "Allrun").write_text(_allrun_foundation(n_procs))
        (case / "Allrun").chmod(0o755)
        return {"cells_background": nx * ny * nz, "h0": h0, "openfoam_line": line}
    (case / "Allrun").write_text(f"""#!/bin/sh
# Runs inside the OpenFOAM environment: openfoam -c "./Allrun [mesh|solve|all|continue N]"
# "mesh" stops after checkMesh so the mesh gate (carscript/preflight.py, stage 2) can look at the
# mesh before any solver time is spent; "solve" carries on from there; "all" (default) does both.
# "continue N" runs the solver on from its last written iteration to endTime = N (run_case.py sets it);
# the start fields are left alone.
# Each stage appends "<unix time> <stage>" to stages.txt so wall times are measured, not guessed.
cd "${{0%/*}}" || exit 1
set -e
phase="${{1:-all}}"
mark() {{ echo "$(date +%s) $1" >> stages.txt; }}
if [ "$phase" = continue ]; then
mark solve_start
mpirun -np {n_procs} simpleFoam -parallel > "log.simpleFoam.$2" 2>&1
mark solve_end
exit 0
fi
if [ "$phase" != solve ]; then
mark start
blockMesh > log.blockMesh 2>&1
surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
decomposePar -force > log.decomposePar 2>&1
mark mesh_start
mpirun -np {n_procs} snappyHexMesh -overwrite -parallel > log.snappyHexMesh 2>&1
mark mesh_end
mpirun -np {n_procs} checkMesh -parallel -constant > log.checkMesh 2>&1 || true
fi
if [ "$phase" != mesh ]; then
for d in processor*; do rm -rf "$d/0"; cp -r 0.orig "$d/0"; done
mpirun -np {n_procs} potentialFoam -parallel -writephi > log.potentialFoam 2>&1
mark solve_start
mpirun -np {n_procs} simpleFoam -parallel > log.simpleFoam 2>&1
mark solve_end
fi
""")
    (case / "Allrun").chmod(0o755)
    return {"cells_background": nx * ny * nz, "h0": h0, "openfoam_line": line}


def _control_dict_foundation(end_iter, patches, wheel_patches, avg_start=None):
    """The controlDict for the openfoam.org line: the v2606 one, object for object, in that line's
    words (D-106). The names of the objects and of their output folders are the same."""
    def forces(name, on):
        return f"""    {name}
    {{
        type forces; libs ("libforces.so"); writeControl timeStep; writeInterval 1;
        patches ({on}); rho rhoInf; rhoInf {RHO}; CofR (1.8 0 0);
    }}
"""
    groups = [("forcesAll", patches.strip("()")), ("forcesBody", "body")]
    if "front_wing" in SURF_LEVELS:
        groups.append(("forcesWing", "front_wing"))
    if wheel_patches:
        groups.append(("forcesWheels", " ".join(wheel_patches)))
    averaged = "" if avg_start is None else f"""    fieldAverage1
    {{
        type fieldAverage; libs ("libfieldFunctionObjects.so"); startTime {avg_start}; writeControl writeTime;
        restartOnRestart false; base iteration; mean yes; prime2Mean no;
        fields (p U pTotal wallShearStress);
    }}
"""
    planes = "\n".join(f"""            {n} {{ type cutPlane; planeType pointAndNormal; point ({pt[0]} {pt[1]} {pt[2]}); """
                       f"""normal ({nm[0]} {nm[1]} {nm[2]}); interpolate true; }}"""
                       for n, (pt, nm, _) in PLANES.items())
    return f"""
application     foamRun;
solver          incompressibleFluid;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_iter};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_iter};
purgeWrite      1;
writeFormat     binary;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable false;
functions
{{
{"".join(forces(n, on) for n, on in groups)}    residuals
    {{
        type residuals; libs ("libutilityFunctionObjects.so"); writeControl timeStep; fields (U p k omega);
    }}
    wallShearStress1
    {{
        type wallShearStress; libs ("libfieldFunctionObjects.so"); patches {patches};
        writeControl writeTime;
    }}
    yPlus1
    {{
        type yPlus; libs ("libfieldFunctionObjects.so"); writeControl writeTime;
    }}
    totalPressure1
    {{
        type pressure; libs ("libfieldFunctionObjects.so"); calcTotal yes; calcCoeff no; pRef 0; rho rhoInf; rhoInf 1;
        result pTotal; writeControl writeTime;
    }}
{averaged}    surfacesOut
    {{
        type surfaces; libs ("libsampling.so"); writeControl writeTime;
        surfaceFormat vtk; writeFormat binary;
        fields (p wallShearStress yPlus pTotal U{'' if avg_start is None else ' pMean wallShearStressMean pTotalMean UMean'});
        interpolationScheme cellPoint;
        surfaces
        (
            car {{ type patch; patches {patches}; interpolate false; }}
{planes}
        );
    }}
}}
"""


def _allrun_foundation(n_procs):
    """Allrun for the openfoam.org line: the same stages and the same stage marks as the v2606 script.
    What differs: surfaceFeatures, a step that drops cells the mesher left unjoined, potentialFoam's
    -writePhi, and foamRun as the solver. Versions 13 and 14 overwrite the mesh by default and still
    take -overwrite (they print a notice)."""
    return f"""#!/bin/sh
# Runs inside the openfoam.org line's environment (its etc/bashrc sourced): ./Allrun [mesh|solve|all|continue N]
# "mesh" stops after checkMesh so the mesh gate (carscript/preflight.py, stage 2) can look at the
# mesh before any solver time is spent; "solve" carries on from there; "all" (default) does both.
# "continue N" runs the solver on from its last written iteration to endTime = N (run_case.py sets it);
# the start fields are left alone.
# Each stage appends "<unix time> <stage>" to stages.txt so wall times are measured, not guessed.
cd "${{0%/*}}" || exit 1
set -e
phase="${{1:-all}}"
mark() {{ echo "$(date +%s) $1" >> stages.txt; }}
if [ "$phase" = continue ]; then
mark solve_start
mpirun -np {n_procs} foamRun -parallel > "log.foamRun.$2" 2>&1
mark solve_end
exit 0
fi
if [ "$phase" != solve ]; then
mark start
blockMesh > log.blockMesh 2>&1
surfaceFeatures > log.surfaceFeatures 2>&1
decomposePar -noFields -force > log.decomposePar 2>&1
mark mesh_start
mpirun -np {n_procs} snappyHexMesh -overwrite -parallel > log.snappyHexMesh 2>&1
# Keep only the cells joined to the rest by a face. Measured on version 12 at the coarse mesh: its
# mesher left four single cells apart from the other 2,178,386, and the mesh gate rejects a mesh in
# more than one region (v2606's mesher leaves none). Versions 11 to 13 take the first pair of flags and
# version 14 renamed them; the short case ran on all four (cfd/line_check.py, 2026-12-26).
case "$WM_PROJECT_VERSION" in
11*|12*|13*) keep="-largestOnly -overwrite" ;;
*) keep="-disconnected -largest" ;;
esac
mpirun -np {n_procs} splitMeshRegions -parallel $keep > log.splitMeshRegions 2>&1
mark mesh_end
mpirun -np {n_procs} checkMesh -parallel -constant > log.checkMesh 2>&1 || true
fi
if [ "$phase" != mesh ]; then
for d in processor*; do rm -rf "$d/0"; cp -r 0.orig "$d/0"; done
mpirun -np {n_procs} potentialFoam -parallel -writePhi > log.potentialFoam 2>&1
mark solve_start
mpirun -np {n_procs} foamRun -parallel > log.foamRun 2>&1
mark solve_end
fi
"""
