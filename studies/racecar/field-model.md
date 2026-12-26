<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The reduced field model: the pipeline, built and timed on made-up fields (D-110)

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

## Part 2. What the first runs found (2026-12-26)

### In short

- **The pipeline runs end to end**, from the batch's own files to a saved model, scores, and fields
  and forces for a new shape.
- **The training itself is cheap. Getting the cases onto the reference car is what costs:** about a
  minute a case on one processor, once per case.
- **It says nothing about accuracy on real flow.** Every field was made up.

### What changed after the first look at results

Part 1 was committed before the code first ran. These changes came after, and Part 1's text is
left as it was (only its row number changed, D-109 to D-110, because pull request 83 took D-109).

1. **The rule for keeping a pattern.** Part 1 said leave-one-out in closed form. A test on pure
   noise showed that it flatters: the process's settings were searched with every case in, so it
   seems to predict noise (score 0.38 with 27 cases, where 1 means "no better than the mean").
   The rule is now five-fold cross-validation with the settings searched again in each fold (five
   is scikit-learn's default). On the 40-case run the old rule would have kept 24 of 25 pressure
   patterns; the new one keeps 10. A noise pattern can still pass by chance.
2. **The size of the made-up fields.** The first sizes gave the reference car a downforce area of
   5.0 m². All parts but the sphere rule were cut to a quarter, so that the made-up downforce is
   roughly the size of the solved car's. The sizes stay arbitrary.
3. **Held-out cases stay closed.** The first version scored `test_in` and `test_out` whenever they
   were finished. Those 88 cases are the study's build and bound pool
   ([`docs/shared-split-spec.md`](../../docs/shared-split-spec.md)); on real CFD that command would
   have opened them before the 2027-01-30 freeze. On real cases the run now scores the training
   cases by cross-validation (the whole model is built again without each fold) and leaves the
   held-out cases unread. `--open-held-out` reads them; each such read has to be
   logged with `log_touch` ([`../splits/README.md`](../splits/README.md)). The command does not log it itself.
4. **A faster map.** `cfd/field_map.py` now skips triangles that cannot be the nearest one. The
   mapped rows of two cases (c099, c179) are the same as before bit for bit; peak memory of a map
   process fell from 3.1 to 2.8 GB. The change came part-way through run A, so its first 104 cases
   were mapped by the older code.

### K1. It runs

All 280 planned cases went from files on disk to a saved model and a score file. Of 191 possible
patterns the run kept 50 for pressure and 47 for wall shear stress. With 26 training cases it kept
10 and 3 of 25.

### K2 and K3. Force and field errors on made-up fields

Absolute errors on the held-out made-up cases, median / largest, in m². Counts are cases over
0.02 m² (D-105). **No case was over 0.10 m² with the model.** The training mean field is the
yardstick a model has to beat.

| Run | Split (cases) | From | Drag area error | Over 0.02 | Downforce area error | Over 0.02 | cp error on the case's faces |
|---|---|---|---|---|---|---|---|
| A, 192 training | in range (48) | The map alone | 0.009 / 0.014 | 0 | 0.001 / 0.003 | 0 | 0.023 / 0.026 |
| A | in range (48) | **The model's field** | 0.015 / 0.024 | 3 | 0.002 / 0.009 | 0 | 0.023 / 0.026 |
| A | in range (48) | The force-only fit | 0.001 / 0.002 | 0 | 0.001 / 0.002 | 0 | |
| A | in range (48) | Training mean field | 0.021 / 0.056 | 24 | 0.218 / 0.584 | 47 | 0.045 / 0.065 |
| A | out of range (40) | The map alone | 0.008 / 0.013 | 0 | 0.001 / 0.002 | 0 | 0.023 / 0.026 |
| A | out of range (40) | **The model's field** | 0.010 / 0.019 | 0 | 0.005 / 0.016 | 0 | 0.025 / 0.031 |
| A | out of range (40) | The force-only fit | 0.001 / 0.003 | 0 | 0.001 / 0.003 | 0 | |
| A | out of range (40) | Training mean field | 0.015 / 0.061 | 13 | 0.217 / 0.603 | 40 | 0.046 / 0.075 |
| B, 26 training | in range (11) | The map alone | 0.010 / 0.014 | 0 | 0.001 / 0.002 | 0 | 0.023 / 0.025 |
| B | in range (11) | **The model's field** | 0.015 / 0.022 | 1 | 0.003 / 0.023 | 1 | 0.028 / 0.032 |
| B | in range (11) | The force-only fit | 0.002 / 0.006 | 0 | 0.002 / 0.009 | 0 | |
| B | in range (11) | Training mean field | 0.018 / 0.040 | 4 | 0.233 / 0.552 | 11 | 0.048 / 0.069 |

(Run B also had three out-of-range cases; none was over 0.02 m² with the model.)

**Three things to read from it.**

1. **Drag summed from a carried field comes out low.** The map alone lost drag in all 88 cases of
   run A (0.002 to 0.014 m²), and the model's field in 82 of 88. That loss is up to 0.7 of the
   0.02 m² bar before the model has made any error of its own. It comes from handing values from one
   set of faces to another, as field-map.md found. Downforce shows no such one-sided loss from the map.
2. **So take the forces from the force-only fit, and the picture from the field.** `predict` prints
   both. On made-up fields the force-only fit was the closer one for drag and downforce. Made-up
   forces are smooth in the parameters and carry no noise, so **this has to be checked again on the
   first real cases**; the run prints the comparison.

3. **The map sets the floor for the field.** With 192 cases the model's pressure error on a new car's
   faces (0.023) is the map's own (0.023). More cases would not lower it; a finer list of reference
   faces might, and that was not tried.

### K4. What it costs

On the 4-core cloud machine, one thread per process.

| Step | 26 training cases (run B, one at a time) | 192 training cases (run A, four at a time) |
|---|---|---|
| Put one case on the reference car | 68 s | 71 s |
| Fit, wall clock | 9 s (one processor) | 4 min 15 s (four processors) |
| Fields and forces of one new shape, held-out case | 114 s | 89 s |
| of that, the model itself | 0.02 s | 0.2 s |
| Peak memory of a map process | 3.1 GB (older map code) | 2.8 GB |
| Peak memory of a scoring process | 3.4 GB (older map code) | 3.1 GB |
| Saved model | 30 MB | 257 MB |

- Mapping is once per case and is most of the bill: 192 cases at 71 s is **3.8 hours on one
  processor**.
- Run B and the first 104 cases of run A used the older map code (change 4 above). The run A times
  are the medians of the 88 cases mapped after it.
- `predict` from a fresh start took 2 min 42 s on run B's model (older code): it also rebuilds the
  reference car.
- One process at a time stays inside 8 GB if nothing large runs beside it. A GPU is not needed.

### The finer mesh

Run C: the first 12 planned cases with a 4.9 mm grid, about 563,000 faces on the half car against
344,000. That face count is the assumption of Part 1, not a solved 0.25 m case.

| | 0.32 m size (run A) | 0.25 m size (run C) |
|---|---|---|
| Put one case on the reference car | 71 s | 99 s |
| Fields and forces of one new shape | 89 s | 131 s |
| Peak memory of a map process | 2.8 GB | 2.8 GB |
| Surface file per case | 17 MB | 27 MB |

**Nothing in the pipeline broke at the finer size.** What does change:

- **Fewer cases by January 16.** At the mesh study's 47 to 53 days for 280 cases, a 0.25 m batch started
  on 2026-12-27 has about 110 of the 280 done by then, about 75 of them for training (an estimate). At
  0.32 m, 2.4 hours a case gives about 200, about 135 for training.
- **The two mesh sizes cannot be pooled.** The mesh study moved downforce by 32 % between them, so
  cases already run at the other size do not count.
- With only 10 training cases, run C's downforce error from the field was 0.022 and 0.048 m² on its two
  held-out cases. Two cases say little beyond that ten is thin.

### The real-case path

The first 40 cases were run again with their 14 held-out cases marked as real CFD. The run left all
14 closed, counted them in its report, and scored the 26 training cases by cross-validation instead:
drag area error 0.014 / 0.025 m² from the field and 0.001 / 0.008 from the force-only fit; downforce
0.007 / 0.027 and 0.002 / 0.007 (median / largest). Scoring took 19 minutes, two at a time.

### Tests

The new tests pass. 13 older race car tests did not run here because `matplotlib` is not installed on
this machine, and two geometry tests (`TestFloorFences`: the revision D floor and the side-gap variants)
fail here. All 15 do the same on plain main (299955b) on this machine.

### What the January 16 run needs

One command, from `studies/racecar`:

```bash
python -m cfd.field_model run <root> <out> --jobs 1
```

`<root>` is the batch's root folder. For each case it reads two of the files the batch already keeps:

| File | What it must hold |
|---|---|
| `dataset/<case>/surface.npz` | `points`, `face_sizes`, `face_conn`; **`pMean` and `wallShearStressMean`** per face (kinematic, m²/s², as OpenFOAM writes them). Only a batch started with `--avg-fields` keeps these two |
| `dataset/<case>/summary.json` | `params` (the five parameters), `freestream_speed`, `shape_revision` (D), `h0_m`, `kept_files_verified`, and no `excluded` mark |

- **Cases without the averages are refused.** The three pilot cases at 0.32 m kept the last iteration
  only, so they cannot be used unless they are run again.
- **One mesh size only.** The run stops if the finished cases were meshed at different sizes.
- **Replaced cases are followed:** a reserve case takes the place and the split of the planned case
  it replaced.
- **Map ahead of the session.** Mapped cases are kept in `<out>/rows` and not mapped again. Running
  the same command earlier leaves only the newest cases, the fit and the scores for the session.
- **Not on the mini while the batch runs at 0.25 m.** The solver peaks at 4.8 GB there and 3.6 GB at
  0.32 m (D-109); a map or scoring process needs about 3 GB more, and the mini has 8 GB for everything. Copy
  each case's two files to another machine, or run between cases. At 0.32 m it may fit; not tried.
- **`--no-cv`** skips the cross-validated scores, which cost about two minutes a training case.
- **What it gives is a pilot model.** The experiment design fits the study's own surrogate after the
  freeze.

### Not shown by these runs

- **Accuracy on CFD: not assessed.**
- **The Mac mini.** Times are from a 4-core cloud machine (Intel Xeon, 2.3 GHz). The mini was not
  touched.
- **A solved surface mesh,** and real averaged fields, which carry the error of their average.
- **Other speeds.** Fields are scaled by U², which is a rule of thumb and not tested here. Every
  made-up case is at 50 m/s.
