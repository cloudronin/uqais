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

## Part 2. What the check found (2026-12-26)

Run: `python -m cfd.field_map check field-map-check.json --jobs 3` on a 4-core cloud machine, about
40 minutes. All 65 shapes ran. Numbers per shape: [`field-map-check.json`](field-map-check.json).
The grid was 6.3 mm, which gives the reference car 344,600 faces (target 341,844).

### Three things changed after the first two shapes were seen

Stated here because Part 1 was written first. The first two shapes were c215 and one corner.

1. **The rule for picking a source face.** Part 1 said "the nearest face on the same piece". On a
   thin part the nearest face is often on the other side (a wing near its trailing edge, a
   fairing). The rule is now "the nearest face on the same piece and the same side": distance
   plus the difference of the two unit normals times one face size. Both rules are reported below.
2. **A third made-up field, "two sides":** cp = nz (+1 on faces that look up, −1 on faces that
   look down). Neither Part 1 field can see a mix-up of sides: the sphere rule gives both sides
   the same value, and the waves depend on position only. A real wing has very different
   pressures on its two sides.
3. **A control.** With the same grid, the reference car onto itself gives identical faces and
   shows nothing. It is now cut by a grid moved half a cell. The map is then exact, so whatever
   J3 shows there comes from passing values between two different sets of faces, not from the map.

### J1. There and back

Largest miss over all 65 shapes: 3.6e-15 m. Rounding only.

### J2. Lands on the surface

Points that land on open surface sit within 0.005 mm of the built surface (99.9 % of them, worst
shape). The rest is surface that one shape has open and the other has covered.

| Shapes | Reference area covered in the case, % (median / worst) | Case area with no point on the reference car, % (median / worst) |
|---|---|---|
| 40 planned cases | 0.06 / 0.51 | 0.04 / 0.09 |
| 24 corners | 0.31 / 0.55 | 0.09 / 0.11 |

The "on the surface" setting does not move this: over all 64 shapes the covered share is
0.09 / 0.55 % at 0.01 mm, 0.09 / 0.55 % at 0.1 mm and 0.08 / 0.52 % at 1 mm.

The three pilot cases: c215 0.07 %, c099 0.02 %, c179 0.38 % covered.

**Where the unmatched surface is** (worst planned case, c098, rear ride height 129.7 mm; 0.083 m²
of the half car's 16.2 m²):

- **Rear lower suspension members against the body: 0.071 m² of it.** The lower rear member (the
  driveshaft fairing) and the lower front member run close along the body between X 3.0 and 4.0 m.
  When the rear rides high the body rises over them: 23 % of the driveshaft fairing's surface and
  18 % of the lower front member's is inside the body, and the same strip of body is covered.
  This follows the rear ride height: all 18 shapes above 0.3 % have it at 117 mm or more, and no
  shape below 116 mm is above 0.27 %.
- **Member ends on the brake drums: about 0.01 m²** in every shape.
- **Front flap on the nose, rear flap ends on the endplates, front flap ends on the endplates:
  under 0.004 m² together.** Both flaps themselves stay fully open in all 65 shapes.

No piece appears or vanishes as a whole. Wheels, wings and the body keep their full surface.

### J3. Forces carried through the map

Change in the full-car coefficient after carrying the field to the reference car and back, m².
Yardstick 0.02 m² (D-105); surrogate tier 0.10 m².

| Field | Rule | Control: same car, other cut (CLA / CDA) | 64 shapes, largest \|change\| (CLA / CDA) | Over 0.02 | Over 0.10 |
|---|---|---|---|---|---|
| Sphere rule | same side | −0.003 / +0.019 | 0.003 / 0.016 | 0 of 64 | 0 |
| Waves in space | same side | +0.001 / −0.001 | 0.002 / 0.001 | 0 of 64 | 0 |
| Two sides | same side | −0.009 / +0.001 | 0.002 / 0.002 | 0 of 64 | 0 |
| Sphere rule | distance alone (Part 1's rule) | +0.042 / +0.004 | 0.026 / 0.007 | 20 of 64 | 0 |
| Waves in space | distance alone | +0.002 / −0.001 | 0.002 / 0.001 | 0 of 64 | 0 |
| Two sides | distance alone | −0.322 / +0.061 | 0.150 / 0.037 | 64 of 64 | 54 |

For scale, the fields' own totals on the reference car: sphere rule CLA −0.44, CDA −0.65 m²; waves
−0.13, +0.04; two sides +16.1, −0.76. The largest area-weighted root-mean-square change in cp
with the same-side rule is 0.026 (sphere rule), 0.020 (waves), 0.016 (two sides).

**Reading.** With the same-side rule every shape is inside 0.02 m² for all three fields. With
Part 1's rule the map fails: sides get mixed. The control matters as much: the same car cut two
ways already moves the sphere rule's CDA by 0.019 m², more than any changed shape does. So what
J3 measures here is mostly the cost of handing values from one set of faces to another, and the
map's own unmatched strips add little on top. Averaging over the 3 or 6 nearest faces instead of
taking one was tried on the control and made the force change larger (sphere rule CDA 0.027 and
0.031; two sides CLA −0.023 and −0.075), so one nearest face is kept.

### Not shown by this check

- **Solved fields.** Everything above is made-up pressure. `python -m cfd.field_map check-case
  <dataset_dir>` runs J3 on a solved case; no solved surface was on the machine that ran this.
- **The nudge (D-60).** All 65 shapes built with a nudge of 0, so the code that carries a nudged
  front wing and members was not exercised by a real shape.
- **Wall shear stress.** Vectors are turned with their piece (tested on surface normals). No
  force check was run on a vector field.
- **Faces off the script's surface.** Grid-cut faces sit at most 2 mm off it; a snapped mesh was
  not tried.

### What a reduced field model needs next

1. J3 on solved cases, with averaged fields (`--avg-fields`, D-107). The pilot cases saved the
   last iteration only.
2. One fixed list of reference faces. The reference car's own solved surface is the natural one
   (`npz_faces`); the grid cut is the stand-in.
3. A rule for the points a case has covered (at most 0.55 % of the area here, nearly all on two
   rear members and the body beside them): leave them out of that case's fit, or fill them.
