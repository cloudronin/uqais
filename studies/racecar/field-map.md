<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The field map: every case's surface on the reference car (D-108)

A reduced field model needs the same list of surface points in every case, so that pressure and
wall shear stress can be compared point for point across shapes. The cases have different shapes
and different surface meshes. This map says, for any point on one case's surface, which point of
the reference car it is.

Code: [`cfd/field_map.py`](cfd/field_map.py). Reference car: revision D at the nominal
parameters (`carscript/dims.py`, `NOMINAL`), the car of run h05l.

**Cleanroom:** the map uses this folder's own script and nothing else. No other party's shape,
mesh, drawing or picture was opened.

## Part 1. How the map will be judged (written 2026-12-26, before the map was built)

### What the map is allowed to use

The script moves every part by a rule it states itself (`carscript/geometry.py`, `build_car`).
The map uses those rules and no fitting:

| Piece | How the script moves it between cases | Map |
|---|---|---|
| Wheels, brake drums | They do not move | Same point |
| Sprung body: nose, chassis, sidepods, floor, airbox, halo, helmet, mirrors, beam wing, rear wing main plane, rear endplates, pylon | One rigid motion: pitch about the front axle, then lift (D-20, D-21) | That rigid motion |
| Front wing main plane and endplates | The body's rigid motion, plus the sub-millimetre nudge (D-60) | The same |
| Front flap | Each span station's section turns about its own leading edge as the flap angle changes (D-103) | That turn, station by station |
| Rear flap | The section turns about its leading edge | That turn |
| Each of the 12 suspension members | Runs from a body point to a wheel point, so it turns and changes length | Same fraction along the member, same place on the section |

In revision D the diffuser exit height does not change the shape (`build_car`: the donor floor),
so four of the five parameters move surface.

Vectors (wall shear stress) are turned by the same rotation as the piece they sit on.

### Where it is expected to fail

Where two pieces that move differently meet, the line where they meet slides: flap ends on the
endplates, the front wing on the nose, members entering the body and the drums. A strip of
surface is covered in one shape and open in another. The check measures these strips. It does
not hide them.

### The shapes it is checked on

All from this study's own generator, fixed here before any result:

1. The reference car onto itself.
2. The first 40 cases of [`design.csv`](design.csv) in run order (the first three are the pilot
   cases c215, c099, c179; the list mixes train, test_in and test_out).
3. 24 corner shapes: front ride height 15, 25, 55 mm; rear ride height 60, 130 mm; front flap
   12, 22 deg; rear flap 20, 50 deg (every combination; diffuser exit height 215 mm).

### The checks

**J1. There and back.** A reference point sent to a case and back must return to itself. Report
the largest miss. This is arithmetic: any miss above rounding is a bug.

**J2. Lands on the surface.** Each reference point sent to a case is compared with that case's
surface as the script builds it (`build_car`). Report (a) the largest distance for points that
land on open surface, (b) the share of the reference car's area whose point is covered in the
case, and (c) the share of the case's area with no open point on the reference car, each split
by piece. "On the surface" means within 0.1 mm. That number is a numerical setting, not a pass
limit: the report repeats the shares at 0.01 mm and 1 mm to show they do not depend on it.

**J3. Forces carried through the map.** No solved case is available on the machine that builds
the map, so a made-up pressure is used. Two fields, both pressure coefficients:

- *Sphere rule:* cp = 1 − 2.25 (1 − nx²), with nx the x part of the outward normal. It is the
  pressure on a sphere in ideal flow, applied by surface direction. It changes fast where the
  surface curves.
- *Waves in space:* cp = sin(2π x / 0.30 m) cos(2π z / 0.20 m). It changes with position.

Each case's surface is cut into faces by a grid fixed to the ground, sized so the reference car
gets about as many faces as a solved coarse-mesh case (341,844 on the half car, the count
reported for c215; not checked here). The field is carried to the reference points and back
onto the case's faces, each time from the nearest face on the same piece. Compare the full-car
force coefficients, CLA and CDA in m², summed directly and summed after the round trip. Also
report the area-weighted root-mean-square change in cp.

**Yardstick for J3, with its source.** The change in CLA and in CDA is compared with **0.02 m²**.
Source: rule D-105 in [`sources.md`](sources.md) (Vishnu, 2026-12-25), the largest standard error
a case's own mean force may have. Reason: a loss smaller than the error bar the CFD reference is
allowed cannot be seen in the reference. The 0.10 m² surrogate tier is quoted beside it.

**No other pass limit is set.** For J2's shares no published limit was found. Two papers that put
fields from many shapes on one mesh state none for that step: Casenave, Staber and Roynard
(2023), "MMGP: a Mesh Morphing Gaussian Process-based machine learning method for regression of
physical problems under non-parameterized geometrical variability" (NeurIPS 2023,
arXiv:2305.12871), and Salmoiraghi, Scardigli, Telib and Rozza (2018), "Free Form Deformation,
mesh morphing and reduced order methods: enablers for efficient aerodynamic shape optimization"
(arXiv:1803.04688). Both were read through an automatic summary of the first 100,000 characters,
not in full. J2 is therefore reported, not passed or failed.

### What this check cannot show

- A made-up pressure is smoother than a solved one. The same script runs J3 on a solved case's
  `surface.npz` (`python -m cfd.field_map check-case <dataset_dir>`); that run is still owed.
- A real surface mesh sits slightly off the script's surface (snapping). The grid-cut faces here
  do not reproduce that.
- Whether a reduced model built in this frame predicts well. The map only supplies the frame.
