<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The reduced field model: the pipeline, built and timed on made-up fields (D-109)

The first release of the tool gives a CAE engineer drag, downforce and the surface fields of a new
shape, on an ordinary machine and with no machine-learning team. This note builds that pipeline
end to end and times it **before any averaged CFD field exists**, so the first real training
session (2027-01-16) is a run and not a build.

Code: [`cfd/field_model.py`](cfd/field_model.py). It stands on the field map
([`field-map.md`](field-map.md), D-108).

**Every field in this note is made up.** Nothing here says how well the model predicts this car's
flow. It says whether the pipeline runs, what it costs, and what it loses on fields whose answer
is known exactly.

**Cleanroom:** this folder's own script and plan, and nothing else. No other party's shape, mesh,
drawing or picture was opened.

## Part 1. How it will be judged (written 2026-12-26, before the pipeline first ran)

### The pipeline

| Step | What it does | Choice, and where it comes from |
|---|---|---|
| Cases | Reads `dataset/<case>/summary.json` and `surface.npz` as the batch keeps them | The averaged fields `pMean` and `wallShearStressMean` (D-107) are required. A case that kept only the last iteration is refused unless a switch says to take it |
| Coefficients | Pressure and wall shear stress over U²/2, U from the case's own record | So a case run at another speed is on the same scale |
| Map | Each case's fields go onto one fixed list of reference faces | The field map, same-side rule (D-108). Reference faces: the grid cut of field-map.md until the reference car has its own averaged run (`--ref`) |
| Covered points | A reference point covered in a case takes the nearest open value on the same piece | The map's own behaviour. Covered points are left out of every score and force sum. The alternative, filling them from the patterns themselves (Everson and Sirovich 1995, "Karhunen-Loève procedure for gappy data"; named from memory, not opened), is not built |
| Patterns | The training fields become their mean plus fixed patterns: proper orthogonal decomposition by the method of snapshots, weighted by face area. Pressure and wall shear stress each get their own patterns | Sirovich 1987 (named from memory, not opened). Separate sets because the two differ in size by a factor of hundreds, and one shared set would follow pressure alone |
| Fit | One Gaussian process per pattern gives its weight from the five parameters | Kernel: a constant times Matern 5/2 with one length per input, plus white noise, the kernel in this repository's model-error receipts (`examples/model-error/*/report.md`). Starting values and bounds: scikit-learn's own. Inputs scaled by the training ranges in `carscript/dims.py` |
| How many patterns | A pattern is used only if leaving each training case out in turn predicts its weight better than the mean of the others does | Closed-form leave-one-out, Rasmussen and Williams 2006, section 5.4.2 (from memory of the book; the formula is tested against refitting in `tests`). **No number of patterns and no energy share is set by hand** |
| Predict | Weights, then the field on the reference faces, then the field carried back to the new shape's own faces, then forces summed there | A new shape needs no CFD mesh: its surface is cut by the grid |

Also fitted, as a cross-check only: two Gaussian processes that give drag and downforce straight
from the parameters, with no field.

### The made-up fields

Each case gets a pressure coefficient and a wall shear stress coefficient on **its own** faces,
written to disk in the batch's own file format, so the map is really used and the real run reads
the same files. The numbers in `made_up_fields` are arbitrary. Its parts are chosen for the ways
a real field changes with the parameters:

1. through the surface turning and moving (the sphere rule of field-map.md; a ground term that
   grows as a downward face nears the ground);
2. by a factor on one piece (a load on the front wing and on the rear flap that grows with the
   flap angle);
3. far from the piece that changed (the front flap angle changes pressure under the floor);
4. **a step that moves along the car** with rear ride height. Fixed patterns handle a moving
   edge badly: it is the known weak point of this kind of model, and real flow has such edges
   (separation lines). It is in on purpose;
5. a product of two parameters times the short waves of field-map.md.

Wall shear stress: a made-up friction of fixed size along the surface, against x, a quarter
larger or smaller behind mid-car with the rear flap angle.

No noise is added. A real averaged field carries the error of its average. No source gives that
error per face, so none is made up.

### The cases

The study's own plan and split, [`design.csv`](design.csv): 192 training cases, 48 held out in
range (`test_in`), 40 held out below the trained front ride height (`test_out`). Faces: each shape
cut by the 6.3 mm grid of field-map.md (about 345,000 faces on the half car, the count of a solved
0.32 m case).

Three runs:

- **A. The planned batch size:** all 280 cases.
- **B. A few dozen:** the first 40 planned cases in run order, the 40 of field-map.md. This is
  what a part-finished batch looks like.
- **C. The finer mesh:** the first 12 planned cases with a 4.9 mm grid, for time and memory only.
  4.9 mm is 6.3 mm times 0.25 / 0.32: the surface faces of a 0.25 m case are *assumed* to shrink
  with the background cell. That face count is not measured on a solved 0.25 m case.

### What is reported

**K1. It runs.** One command from the kept files to a saved model and a score file, at 280 cases.

**K2. What the map alone loses.** Each held-out case's own fields carried to the reference car and
back, forces compared. This is J3 of field-map.md, now also with wall shear stress.

**K3. What the model loses.** For each held-out case: full-car CDA and CLA (m²) from the predicted
fields against the case's own; the area-weighted root-mean-square error of cp and of the wall
shear stress coefficient, on the reference car and on the case's own faces. Beside it, two
yardsticks from the same data: predicting the training mean field, and the two force-only
processes.

**K4. What it costs.** Wall-clock seconds and peak memory of each step: mapping one case, the fit,
one prediction; for runs A, B and C. Measured on a 4-core cloud machine, not on the Mac mini.

### Yardsticks, with their sources

- **Force errors: 0.02 m²**, rule D-105 in [`sources.md`](sources.md): the largest standard error
  a case's own mean force may have. A model error below it cannot be seen in the CFD reference.
- **Force errors: 0.10 m²**, the primary tier in [`../domains/racecar.json`](../domains/racecar.json).
  It is a labeled default there, not yet signed.
- **Field errors: none.** No published pass limit for a per-face error was found for this step
  (field-map.md lists the two papers looked at). Field errors are reported beside the error of the
  training mean field, and not passed or failed.
- **Memory: 8 GB**, the Mac mini's memory. A fact about the machine, not a pass limit: the peak of
  each process is reported against it.

Counts over each force yardstick are reported. Because the fields are made up, **no count is a
pass or a fail of the model's accuracy.**

### What this cannot show

- Accuracy on real CFD. A made-up field is smoother than a solved one except where a step was put
  in on purpose, and it has no noise.
- The time on the Mac mini. Only the time on this machine.
- A solved mesh. Grid-cut faces sit at most 2 mm off the script's surface and are all about one
  size; a solved mesh is finer near edges.
- The out-of-range claim. `test_out` is scored, but on made-up fields the result says nothing
  about extrapolating real flow.
